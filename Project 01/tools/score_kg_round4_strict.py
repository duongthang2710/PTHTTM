"""Additional sensitivity check excluding even reused reference passages."""
import csv
import hashlib
import json
import re
from collections import Counter

from evaluate_kg_round4 import ROOT, V, D, EXTRA
from score_kg_round4 import evaluate, read


def report():
    original = read(D / 'comparison.json')
    all_cases = read(D/'questions.json') + read(D/'extra_questions.json')
    assert len({q['question'] for q in all_cases}) == 29
    assert hashlib.sha256((D/'extra_questions.json').read_bytes()).hexdigest() == EXTRA
    historical = set()
    def gather(obj):
        if isinstance(obj,dict):
            for k,val in obj.items():
                if k in ('draft','answer','citations'):
                    historical.update(re.findall('EV[a-f0-9]{10}',str(val)))
                elif k not in ('model','evidence','sources','retrieved_evidence'):
                    gather(val)
        elif isinstance(obj,list):
            for item in obj:
                gather(item)
    for file in ['kg_round3/comparison','kg_round3/mas_comparison','kg_round2/comparison','kg_comparison','rag_comparison']:
        gather(read(V/(file+'.json')))
    corpus = {x['id']:x for x in read(ROOT/'outputs/knowledge/evidence.json')}
    used = {corpus[y]['text'] for y in historical if y in corpus}
    excluded = {q['id']:'prior_citation' for q in all_cases if q['reference'] and corpus[q['reference']]['text'] in used}
    for suffix in ['','_round2','_round4']:
        with (ROOT/('reports/kg_precision_review_ai'+suffix+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            texts = {x['text'] for x in csv.DictReader(f)}
        for q in all_cases:
            if q['reference'] and corpus[q['reference']]['text'] in texts:
                excluded.setdefault(q['id'],'kg_review')
    assert set(excluded)=={6,13,17,18,20}
    cases = [q for q in all_cases if q['id'] not in excluded]
    assert len(cases)==24 and len(set(corpus[q['reference']]['text'] for q in cases if q['reference']))==20
    grades = read(D/'extra_grades.json')
    data = dict(excluded=excluded, ids=[r['id'] for r in cases])
    configs = ('live','current_local','previous_local')
    for cfg in configs:
        data[cfg] = {}
        for be in ('offline','ollama'):
            extra = evaluate(cfg,be,all_cases[24:],grades,extra=True)['results']
            results = [x for x in original[cfg][be]['results'] if x['id'] not in excluded] + extra
            metrics = {k:sum(x[k] for x in results) for k in ['retrieval','first','any','control','cache','errors']}
            if be=='ollama':
                metrics['manual']=Counter(x['grade'] for x in results if x['id'] not in (21,22,23,24))
            data[cfg][be]=dict(metrics=metrics, results=results)
            print('STRICT',cfg,be,metrics)
    (D/'strict_comparison.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    rows=[]
    for i,q in enumerate(cases):
        row=dict(q)
        for cfg in configs:
            x=data[cfg]['ollama']['results'][i]
            assert x['id']==q['id']
            for k in ['grade','reason','answer','retrieval','first','any','control','citations']:
                row[cfg+'_'+k]=x[k]
            row[cfg+'_offline_answer']=data[cfg]['offline']['results'][i]['answer']
        rows.append(row)
    rows.sort(key=lambda r: (not bool(r['reference']),r['id']))
    with (ROOT/'reports/rag_llm_round4_strict.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    report()
