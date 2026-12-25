"""Run the locked round 4 questions with isolated caches and audit logs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / 'outputs/validation_v3'
D = V / 'kg_round4'
DIGEST = 'ab4466f365f963d97c9d9c0c9f92b80bcf1d44f27e7018aafd4924118076f217'


EXTRA = 'b8324ac9aa3232627fd65eca0f4920c6d77a9e1b424329f9b7464dae3112da22'


def run(name, directory, extra=False):
    raw = (D / ('extra_questions.json' if extra else 'questions.json')).read_bytes()
    digest = EXTRA if extra else DIGEST
    assert hashlib.sha256(raw).hexdigest() == digest
    questions = json.loads(raw)
    load_dotenv(ROOT / '.env')
    old = name == 'previous_local'
    store = 'neo4j' if name == 'live' else 'local'
    os.environ['GRAPH_STORE'] = store
    base = V / 'tmp-pre-rag3' if old else ROOT / 'outputs'
    code = base if old else ROOT / 'src'
    assert (code / 'diabetes_lab/settings.py').is_file()
    sys.path.insert(0, str(code))
    from diabetes_lab import settings
    settings.ROOT, settings.DATA, settings.OUT = ROOT, ROOT / 'data', ROOT / 'outputs'
    settings.MODELS, settings.REPORT = ROOT / 'models', ROOT / 'reports'
    from diabetes_lab.agents import language, components
    from diabetes_lab.agents.workflow import Coordinator
    from diabetes_lab.knowledge import search
    from diabetes_lab.knowledge.neo4j_store import execute_read

    folder = V / (directory + ('-extra' if extra else '')) / name
    if folder.exists() and any(p.name != 'manifest.json' for p in folder.iterdir()):
        raise FileExistsError('Use --directory to isolate each new run')
    folder.mkdir(parents=True, exist_ok=True)
    components.OUT = base
    language.OUT = folder
    search.OUT = base
    if store == 'neo4j':
        print(execute_read('verify', {}), flush=True)
    print(language.check_ollama(), flush=True)
    kg = search.EvidenceGraph(store)
    assert len(kg.evidence) == 1105
    meta = dict(questions=digest, name=name, graph=store,
                evidence=hashlib.sha256((base/'knowledge/evidence.json').read_bytes()).hexdigest(),
                files={str(p.relative_to(code)):hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted((code/'diabetes_lab').rglob('*.py'))})
    settings.save_json(folder/'manifest.json', meta)
    for backend in ('offline','ollama'):
        engine = Coordinator(backend, knowledge=kg, audit_path=folder/(backend+'.sqlite'))
        for q in questions:
            start = time.perf_counter()
            r = engine.run(q['question'], {})
            r['wall_seconds'] = time.perf_counter() - start
            settings.save_json(folder/backend/f"{q['id']:02}.json", r)
            print(name, backend, q['id'], r['status'], r.get('answer_mode'),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('name', choices=['live','current_local','previous_local'])
    parser.add_argument('--directory', default='tmp-rag4')
    parser.add_argument('--extra', action='store_true')
    args = parser.parse_args()
    run(args.name, args.directory, args.extra)
