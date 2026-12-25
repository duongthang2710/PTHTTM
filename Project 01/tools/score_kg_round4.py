"""Verify the original round 4 run. Manual labels are bound to exact answer hashes."""
import csv
import hashlib
import json
import re
import sqlite3
import statistics
from collections import Counter
from pathlib import Path

from draw_kg_round4 import draw
from evaluate_kg_round4 import DIGEST, EXTRA, ROOT, V, D


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def evaluate(config, backend, cases, grades, extra=False):
    folder = V / ('tmp-rag4-extra' if extra else 'tmp-rag4') / config
    manifest = read(folder / 'manifest.json')
    assert manifest['questions'] == (EXTRA if extra else DIGEST)
    base = V / 'tmp-pre-rag3' if config == 'previous_local' else ROOT / 'outputs'
    path = base / 'knowledge/evidence.json'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest['evidence']
    evidence = {x['id']: x for x in read(path)}
    records = []
    db = sqlite3.connect((folder / (backend+'.sqlite')).as_uri()+'?mode=ro', uri=True)
    for q in cases:
        i = q['id']
        r = read(folder / backend / f'{i:02}.json')
        assert r['question'] == q['question'] and r['status'] == 'ok'
        logged = db.execute('SELECT record FROM requests WHERE request_id=?', (r['request_id'],)).fetchone()
        assert logged and json.loads(logged[0])['report']['answer'] == r['answer']
        assert r['audit']['recorded'] and r['report']['answer'] == r['answer']
        ret = r.get('retrieval', {})
        if ret.get('graph_store'):
            assert ret['graph_store'] == manifest['graph']
        docs = {x['id']: x for x in r.get('evidence', [])}
        refs = re.findall(r'\[(EV[a-f0-9]+)\]', r['answer'])
        assert refs == re.findall(r'\[(EV[a-f0-9]+)\]', r.get('draft', ''))
        for ref in refs:
            assert docs[ref]['source_url'] and all(docs[ref][k] == evidence[ref][k] for k in ['text','source_url'])
        target = q['pattern']
        def match(doc):
            return bool(target and re.search(target, doc['text'], re.I))
        if target:
            assert match(evidence[q['reference']])
        retrieved = [x['id'] for x in ret.get('evidence', []) if match(x)]
        hits = [match(docs[k]) for k in refs]
        control = not target and not refs and q['criterion'] == r['answer_mode']
        manual = {}
        if backend == 'ollama':
            g = grades[config][i-1-(24 if extra else 0)]
            assert g['id'] == i and g['sha256'] == hashlib.sha256(r['answer'].encode()).hexdigest()
            manual = dict(grade=g['grade'], reason=g['reason'])
        records.append(dict(id=i, request_id=r['request_id'], question=q['question'], answer=r['answer'],
                            draft=r.get('draft'), mode=r['answer_mode'], retrieval=bool(retrieved),
                            retrieved_hits=retrieved, candidates=any(match(x) for x in docs.values()),
                            first=any(hits[:1]), any=any(hits), citations=refs,
                            sources=[{k: docs[ref][k] for k in ['id','text','source_url','head_name','relation','tail_name']} for ref in refs],
                            control=control, elapsed=r['wall_seconds'], calls=r['usage']['calls'],
                            cache=r['usage']['cache_hits'], errors=r['usage']['errors'], rounds=r.get('rounds',0),
                            report_errors=r['report'].get('errors', []), **manual))
    db.close()
    metrics = {k: sum(r[k] for r in records) for k in ['retrieval','candidates','first','any','control','calls','cache','errors']}
    metrics.update(audit=len(records), median=round(statistics.median(r['elapsed'] for r in records),3),
                   modes=Counter(r['mode'] for r in records), report_errors=sum(bool(r['report_errors']) for r in records))
    if backend == 'ollama':
        metrics['manual'] = Counter(r['grade'] for r in records[:20])
    print(config, backend, metrics)
    return dict(metrics=metrics, results=records)


def main():
    ids = draw()
    assert hashlib.sha256((D/'questions.json').read_bytes()).hexdigest() == DIGEST
    cases, grades = read(D/'questions.json'), read(D/'grades.json')
    with (ROOT/'reports/kg_precision_review_ai_round4.csv').open(encoding='utf-8-sig', newline='') as f:
        kg = list(csv.DictReader(f))
    assert ids == [r['id'] for r in kg]
    prior = read(V/'kg_round3/comparison.json')
    old = [x for g in ('live','anchor') for be in ('offline','ollama') for x in prior[g][be]['results']]
    prior_questions = {x['question'] for x in old}
    mas = read(V/'kg_round3/mas_comparison.json')
    prior_questions.update(x['query'] for group in ('cases','extras') for x in mas['ollama']['after'][group].values())
    assert len({x['question'] for x in cases} - prior_questions) == 24
    assert not {x['reference'] for x in cases}.intersection(ref for row in old for ref in row['citations'])
    data = {}
    configurations = ('live','current_local','previous_local')
    for config in configurations:
        data[config] = {b: evaluate(config, b, cases, grades) for b in ('offline','ollama')}
    data['kg'] = dict(correct=sum(int(x['correct']) for x in kg), flagged=[x['id'] for x in kg if x['correct']=='0'])
    data['prior_live'] = {k: val['metrics'] for k,val in prior['live'].items()}
    data['model'] = 'qwen2.5:3b'
    (D/'comparison.json').write_text(json.dumps(data, ensure_ascii=False, indent=2),encoding='utf8')
    table = []
    for n,q in enumerate(cases):
        row = dict(q)
        for config in configurations:
            x = data[config]['ollama']['results'][n]
            for field in ['grade','reason','answer','retrieval','first','any','control','citations']:
                row[config+'_'+field] = x[field]
            row[config+'_offline_answer'] = data[config]['offline']['results'][n]['answer']
        table.append(row)
    with (ROOT/'reports/rag_llm_round4.csv').open('w', encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)


if __name__ == '__main__':
    main()
