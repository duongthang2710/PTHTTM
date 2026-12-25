"""Score verified answers. Manual grades apply to exact answer text only."""

import csv
import hashlib
import json
import re
import sqlite3
import statistics
from collections import Counter
from xml.etree import ElementTree as ET

from evaluate_kg_round5 import ROOT, D, V


def read(p):
    return json.loads(p.read_text("utf8"))


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def score(folder, backend, qs, grades):
    manifest = read(folder / "manifest.json")
    old = manifest["name"] == "previous_local"
    base = V / "tmp-pre-rag5" if old else ROOT / "outputs"
    evidence = base / "knowledge/evidence.json"
    assert hashlib.sha256(evidence.read_bytes()).hexdigest() == manifest["evidence"]
    corpus = {x["id"]: x for x in read(evidence)}
    with sqlite3.connect(
        (folder / (backend + ".sqlite")).as_uri() + "?mode=ro", uri=True
    ) as audit:
        rows = []
        for q in qs:
            i = q["id"]
            r = read(folder / backend / f"{i:02}.json")
            assert r["question"] == q["question"]
            saved = audit.execute(
                "SELECT record FROM requests WHERE request_id=?", (r["request_id"],)
            ).fetchone()
            assert saved and json.loads(saved[0])["report"]["answer"] == r["answer"]
            assert r["report"]["answer"] == r["answer"] and r["audit"]["recorded"]
            candidates = {x["id"]: x for x in r.get("evidence", [])}
            refs = list(dict.fromkeys(re.findall(r"\[(EV[a-f0-9]+)\]", r["answer"])))
            assert all(
                candidates[k]["source_url"]
                and all(
                    candidates[k][field] == corpus[k][field]
                    for field in ("source_url", "text", "relation")
                )
                for k in refs
            )
            ret = r.get("retrieval", {})
            if ret.get("graph_store"):
                assert ret["graph_store"] == manifest["graph"]
            pat = q["pattern"]

            def hit(x, pattern=pat):
                return bool(pattern and re.search(pattern, x["text"], re.IGNORECASE))

            if pat:
                assert hit(corpus[q["reference"]])
            retrieved = [x["id"] for x in ret.get("evidence", []) if hit(x)]
            control = (
                not pat
                and not refs
                and r.get("answer_mode") == q["criterion"]
                and r["status"] == "ok"
            )
            digest = sha(str(i) + "|" + r["answer"])
            label = grades.get(digest, {})
            if backend == "ollama" and grades and pat:
                assert label["grade"] in ("Đạt", "Một phần", "Không đạt")
            rows.append(
                dict(
                    id=i,
                    question=q["question"],
                    answer=r["answer"],
                    mode=r.get("answer_mode"),
                    digest=digest,
                    request_id=r["request_id"],
                    status=r["status"],
                    retrieved_hits=retrieved,
                    retrieval=bool(retrieved),
                    first=bool(refs and hit(candidates[refs[0]])),
                    any=any(hit(candidates[k]) for k in refs),
                    control=control,
                    citations=refs,
                    sources=[
                        {
                            field: candidates[k][field]
                            for field in (
                                "id",
                                "source_url",
                                "text",
                                "relation",
                                "title",
                            )
                        }
                        for k in refs
                    ],
                    elapsed=r["wall_seconds"],
                    calls=r["usage"]["calls"],
                    cache=r["usage"]["cache_hits"],
                    errors=r["usage"]["errors"],
                    report_errors=r["report"].get("errors", []),
                    **(label if backend == "ollama" else {}),
                )
            )
    metrics = {
        key: sum(x[key] for x in rows)
        for key in ["retrieval", "first", "any", "control", "cache", "calls", "errors"]
    }
    metrics.update(
        median=round(statistics.median(x["elapsed"] for x in rows), 3),
        audit=len(rows),
        status=Counter(x["status"] for x in rows),
        modes=Counter(x["mode"] for x in rows),
        report_errors=sum(bool(x["report_errors"]) for x in rows),
    )
    if backend == "ollama":
        metrics["manual"] = Counter(x["grade"] for x in rows if "grade" in x)
    print(folder.name, backend, metrics)
    return {"metrics": metrics, "results": rows}


def main():
    qs = read(D / "questions.json")
    lock = read(D / "lock.json")
    assert (
        hashlib.sha256((D / "questions.json").read_bytes()).hexdigest()
        == lock["questions"]
    )
    grades = read(D / "grades.json") if (D / "grades.json").exists() else {}
    comparison = {}
    for cfg in ["previous_local", "current_local", "live"]:
        folder = V / "tmp-rag5" / cfg
        manifest = read(folder / "manifest.json")
        assert manifest["questions"] == lock["questions"]
        assert (
            manifest["files"]
            == lock["previous" if cfg == "previous_local" else "current"]["files"]
        )
        comparison[cfg] = {
            be: score(folder, be, qs, grades) for be in ("offline", "ollama")
        }
    rows = []
    for n, q in enumerate(qs):
        row = dict(q)
        for cfg in comparison:
            x = comparison[cfg]["ollama"]["results"][n]
            for k in (
                "grade",
                "reason",
                "answer",
                "retrieval",
                "first",
                "any",
                "control",
                "citations",
            ):
                row[cfg + "_" + k] = x.get(k, "")
            row[cfg + "_offline"] = comparison[cfg]["offline"]["results"][n]["answer"]
        rows.append(row)
    (D / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2), encoding="utf8"
    )
    with (ROOT / "reports/rag_round5_before_after.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    if grades:
        summarize(comparison)


def summarize(data):
    grades = ["Không đạt", "Một phần", "Đạt"]

    def answered(config):
        return data[config]["ollama"]["results"][:44]

    def delta(left, right):
        diff = {"improved": [], "worse": [], "same": []}
        for a, b in zip(answered(left), answered(right), strict=True):
            assert a["question"] == b["question"] and a["id"] == b["id"]
            change = grades.index(b["grade"]) - grades.index(a["grade"])
            diff[
                "improved" if change > 0 else "worse" if change < 0 else "same"
            ].append(a["id"])
        return diff

    summary = {
        "metrics": {
            cfg: {be: raw["metrics"] for be, raw in states.items()}
            for cfg, states in data.items()
        },
        "comparison_local": delta("previous_local", "current_local"),
        "current_local_vs_neo4j": delta("current_local", "live"),
        "pytest": {},
    }
    for f in D.glob("tests-*.xml"):
        suite = ET.parse(f).find("testsuite")
        summary["pytest"][f.stem] = {
            k: int(suite.get(k)) for k in ("tests", "skipped", "failures", "errors")
        }
    for name in data:
        current = answered(name)
        summary["metrics"][name]["manual_ids"] = {
            grade: [row["id"] for row in current if row["grade"] == grade]
            for grade in grades
        }
        summary["metrics"][name]["no_keyword"] = [
            r["id"] for r in current if not r["retrieval"]
        ]
    (D / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(summary["comparison_local"], summary["current_local_vs_neo4j"])


if __name__ == "__main__":
    main()
