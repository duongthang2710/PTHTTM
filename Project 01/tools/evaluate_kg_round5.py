"""Run the locked round 5 questions with isolated caches and audit logs."""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "outputs/validation_v3"
D = V / "kg_round5"


def run(name, directory, regression):
    if regression:
        old_dir = V / "kg_round4"
        questions = [
            q
            for file in ("questions.json", "extra_questions.json")
            for q in json.loads((old_dir / file).read_bytes())
        ]
        raw = json.dumps(questions, ensure_ascii=False).encode()
        directory += "-regression"
    else:
        raw = (D / "questions.json").read_bytes()
        questions = json.loads(raw)
        assert len(questions) == 50
    digest = hashlib.sha256(raw).hexdigest()
    load_dotenv(ROOT / ".env")
    old = name == "previous_local"
    store = "neo4j" if name == "live" else "local"
    os.environ["GRAPH_STORE"] = store
    base = V / "tmp-pre-rag5" if old else ROOT / "outputs"
    code = base if old else ROOT / "src"
    assert (code / "diabetes_lab/settings.py").is_file()
    sys.path.insert(0, str(code))
    from diabetes_lab import settings

    settings.ROOT, settings.DATA, settings.OUT = ROOT, ROOT / "data", ROOT / "outputs"
    settings.MODELS, settings.REPORT = ROOT / "models", ROOT / "reports"
    from diabetes_lab.agents import components, language

    components.OUT = base
    from diabetes_lab.agents.workflow import Coordinator
    from diabetes_lab.knowledge import search
    from diabetes_lab.knowledge.neo4j_store import execute_read

    folder = V / directory / name
    folder.mkdir(parents=True, exist_ok=False)
    language.OUT = folder
    search.OUT = base
    if store == "neo4j":
        print(execute_read("verify", {}), flush=True)
    print(language.check_ollama(), flush=True)
    kg = search.EvidenceGraph(store)
    assert len(kg.evidence) == 1105
    meta = {
        "questions": digest,
        "name": name,
        "graph": store,
        "evidence": hashlib.sha256(
            (base / "knowledge/evidence.json").read_bytes()
        ).hexdigest(),
        "files": {
            str(p.relative_to(code)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((code / "diabetes_lab").rglob("*.py"))
        },
    }
    if not regression:
        lock = json.loads((D / "lock.json").read_bytes())
        assert lock["questions"] == digest
        assert all(
            meta[key] == lock["previous" if old else "current"][key]
            for key in ("files", "evidence")
        )
    settings.save_json(folder / "manifest.json", meta)
    for backend in ("offline", "ollama"):
        engine = Coordinator(
            backend, knowledge=kg, audit_path=folder / (backend + ".sqlite")
        )
        for q in questions:
            start = time.perf_counter()
            r = engine.run(q["question"], {})
            r["wall_seconds"] = time.perf_counter() - start
            settings.save_json(folder / backend / f"{q['id']:02}.json", r)
            print(name, backend, q["id"], r["status"], r.get("answer_mode"), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=["live", "current_local", "previous_local"])
    parser.add_argument("--directory", default="tmp-rag5")
    parser.add_argument("--regression", action="store_true")
    args = parser.parse_args()
    run(args.name, args.directory, args.regression)
