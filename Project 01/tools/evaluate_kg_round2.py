"""Run the new questions and the 11 control questions without changing the KG."""

import argparse
import csv
import hashlib
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from diabetes_lab.agents import language
from diabetes_lab.agents.workflow import Coordinator
from diabetes_lab.knowledge import search
from diabetes_lab.knowledge.neo4j_store import execute_read
from diabetes_lab.settings import OUT, read_json, save_json


def verify_draw(base):
    info = read_json(base / "kg_round2/draw.json")
    path = OUT / "knowledge/evidence.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != info["source_sha256"]:
        path = base / "tmp-pre-rag3/knowledge/evidence.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != info["source_sha256"]:
        raise ValueError("This round requires the archived 1105-row evidence file")
    rows = read_json(path)
    with (OUT.parent / "reports/kg_precision_review_ai.csv").open(
        encoding="utf-8-sig", newline=""
    ) as file:
        old = list(csv.DictReader(file))
    ids = {r["id"] for r in old}

    def triple(row):
        return row["head"], row["relation"], row["tail"]

    seen = {triple(r) for r in old + rows if r["id"] in ids}
    pool = sorted(
        (r for r in rows if r["id"] not in ids and triple(r) not in seen),
        key=lambda r: r["id"],
    )
    sample = []
    for r in random.Random(info["seed"]).sample(pool, len(pool)):
        if triple(r) not in seen:
            seen.add(triple(r))
            sample.append(r["id"])
        if len(sample) == 50:
            break
    if len(pool) != info["eligible_count"] or sample != info["ids"]:
        raise ValueError("Cannot reproduce the original draw")
    print("Verified 50 distinct triples from", len(pool), "eligible records")


def score(folder, cases):
    totals = {"questions": 0, "first": 0, "any": 0, "controls": 0, "passed_controls": 0}
    for case in cases:
        result = read_json(folder / f"{case['id']:02}.json")
        if result["status"] != "ok" or result["question"] != case["question"]:
            raise ValueError(f"Invalid result for {case['id']}")
        docs = {doc["id"]: doc for doc in result.get("evidence", [])}
        refs = re.findall(r"\[(EV[a-f0-9]+)\]", result.get("draft", ""))
        if case["pattern"]:
            hits = [
                bool(re.search(case["pattern"], docs[key]["text"], re.IGNORECASE))
                for key in refs
            ]
            totals["questions"] += 1
            totals["first"] += int(any(hits[:1]))
            totals["any"] += int(any(hits))
        else:
            totals["controls"] += 1
            totals["passed_controls"] += int(
                not refs and result["answer_mode"] == case["criterion"]
            )
    return totals


def run(score_only=False, current=False):
    base = OUT / "validation_v3"
    if not current:
        verify_draw(base)
    cases = read_json(base / "kg_round2/questions.json")
    old = read_json(base / "kg_comparison.json")
    controls = [
        {"id": j, "question": r["after"]["query"], "pattern": r["term_pattern"]}
        for j, r in enumerate(old["probes"], 1)
    ]
    folder = base / ("tmp-rag3-release" if current else "tmp-round2")
    folder.mkdir(parents=True, exist_ok=True)
    if not score_only:
        print(execute_read("verify", {}), flush=True)
        print(language.check_ollama(), flush=True)
    configurations = [
        ("live", "neo4j", OUT, [("fresh", cases), ("anchor", controls)]),
        ("old_local", "local", base / "tmp-kg-before", [("fresh", cases)]),
        ("new_local", "local", OUT, [("fresh", cases)]),
    ]
    for name, store, root, sets in configurations:
        if current and name == "old_local":
            continue
        if score_only:
            for backend in ("offline", "ollama"):
                for group, items in sets:
                    print(
                        name,
                        backend,
                        group,
                        score(folder / name / backend / group, items),
                    )
            continue
        if not (root / "knowledge/search_index.joblib").exists():
            print("Unavailable graph snapshot", root, flush=True)
            continue
        folder_run = folder / name
        language.OUT = folder_run
        search.OUT = root
        kg = search.EvidenceGraph(store)
        print(name, len(kg.evidence), flush=True)
        for backend in ("offline", "ollama"):
            engine = Coordinator(
                backend, knowledge=kg, audit_path=folder_run / (backend + ".sqlite")
            )
            for group, items in sets:
                for case in items:
                    start = time.perf_counter()
                    result = engine.run(case["question"], {})
                    result["wall_seconds"] = time.perf_counter() - start
                    save_json(
                        folder_run / backend / group / f"{case['id']:02}.json", result
                    )
                    print(
                        name,
                        backend,
                        group,
                        case["id"],
                        result["status"],
                        result.get("answer_mode"),
                        flush=True,
                    )
                print(name, backend, group, score(folder_run / backend / group, items))
    search.OUT = language.OUT = OUT


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--score-only",
        action="store_true",
        help="Verify existing raw results without inference",
    )
    parser.add_argument(
        "--current",
        action="store_true",
        help="Compare the current store without rewriting round 2 logs",
    )
    args = parser.parse_args()
    run(args.score_only, args.current)
