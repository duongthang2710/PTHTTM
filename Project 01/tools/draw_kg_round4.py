"""Draw 50 previously unreviewed unique KG triples. Save the seed before scoring."""
import csv
import hashlib
import json
import random
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'outputs/validation_v3/kg_round4'
SOURCE = ROOT / 'outputs/knowledge/evidence.json'


def draw():
    DEST.mkdir(parents=True, exist_ok=True)
    path = DEST / 'draw.json'
    old = []
    for name in ('kg_precision_review_ai', 'kg_precision_review_ai_round2', 'kg_precision_review'):
        with (ROOT / 'reports' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
            old.extend(r for r in csv.DictReader(f) if r.get('correct') in ('0', '1'))
    rows = json.loads(SOURCE.read_text('utf8'))
    past = json.loads((DEST.parent / 'tmp-pre-rag3/knowledge/evidence.json').read_text('utf8')) if (DEST.parent / 'tmp-pre-rag3/knowledge/evidence.json').exists() else []
    ids = {r['id'] for r in old}
    def key(r):
        return (r['head'], r['relation'], r['tail'])
    seen = {key(r) for r in old + past + rows if r['id'] in ids}
    eligible = [r for r in rows if r['id'] not in ids and key(r) not in seen]
    pool = {}
    for r in sorted(eligible, key=lambda r: r['id']):
        pool.setdefault(key(r), []).append(r['id'])
    seed = json.loads(path.read_text('utf8'))['seed'] if path.exists() else secrets.randbits(52)
    rng = random.Random(seed)
    picked = [rng.choice(pool[k]) for k in rng.sample(sorted(pool), 50)]
    audit = dict(seed=seed, source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                 active=len(rows), reviewed=len(ids), active_reviewed=len(ids.intersection(r['id'] for r in rows)),
                 eligible_records=len(eligible), unique_eligible=len(pool), ids=picked)
    if path.exists():
        assert audit == json.loads(path.read_text('utf8'))
    else:
        path.write_text(json.dumps(audit, indent=2), encoding='utf8')
    print({k: v for k,v in audit.items() if k != 'ids'})
    assert len(set(picked)) == 50 and not ids.intersection(picked)
    return picked


if __name__ == '__main__':
    draw()
