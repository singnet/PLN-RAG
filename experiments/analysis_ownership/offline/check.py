"""Summarize matched queries without a model grader and verify paired ablations."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

out=Path(__file__).resolve().parent
ws=out.parent
def load(p):
    return json.loads(p.read_text())
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def tsv(p):
    with p.open() as f:
        return list(csv.DictReader(f,delimiter='\t'))

table=[]
for doc in ('camera','rod','collection','hearing','stroke','spap'):
    arms=[load(out/f'{doc}-{arm}.json') for arm in 'ABC']
    for k in arms[0]:
        runs=[a[k] for a in arms]
        assert runs[0]['raw']==runs[1]['raw']==runs[2]['raw']
        assert runs[0]['hits']==runs[1]['hits']==runs[2]['hits']
        assert runs[2]['mask'] and not runs[1]['mask']
        a,b,c=[r['response'] for r in runs]
        assert b['attempted_queries']==c['attempted_queries'] and b['proof']==c['proof'] and b['answer']==c['answer']
        for i,(run,resp) in enumerate(zip(runs,[a,b,c])):
            status=('prose-off proof diagnostic' if doc in ('hearing','stroke','spap')
                    else 'exact saved response' if run['renderer_receipts'] else 'missing exact prose receipt')
            table.append(dict(dataset=doc,id=k,arm='ABC'[i],question=resp['query'],translation=run['raw']['queries'],
                attempted=resp['attempted_queries'],proof=resp['proof'],answer=resp['answer'],
                rendering=status,mask=run['mask'],record_rebuilds=run['rebuilt']))
with (out/'per-question.tsv').open('w') as f:
    writer=csv.DictWriter(f,fieldnames=table[0],delimiter='\t')
    writer.writeheader();writer.writerows(table)
rows=tsv(out/'per-paper.tsv')
assert len(rows)==36
for paper in {r['paper'] for r in rows}:
    a,b=[r for r in rows if r['paper']==paper]
    assert {k:v for k,v in a.items() if k!='arm'}=={k:v for k,v in b.items() if k!='arm'}
    assert (a['before_sha256']!=a['after_sha256'])==(paper=='11723514')
assert sum(int(r['named_before']) for r in rows if r['arm']=='A')==11
assert sum(int(r['named_after']) for r in rows if r['arm']=='A')==12
for arm in 'AB':
    fn=f'{arm}.json'
    full,removed=[load(out/m/'11723514'/fn) for m in ('after','remove')]
    assert full['rules']==removed['rules'] and removed['removed_probe']['proofs']==[]
    assert len(full['delivered']['derived'])==3 and len(removed['delivered']['derived'])==2
    for record in (full,removed):
        for q in record['queries']:
            if not q['query'].startswith('(: $prf (ReportsAdjustedStatistic'):
                continue
            assert all(a.split()[1] in q['proofs'][0] for a in q['origins'])
print('PASS: all 18 positive/bypass batch comparisons, control rule equality and proof leaves; '
      f'{len(table)//3} three-way service questions, exact matched inputs and visible/hidden proof results.')
inputs=[ws/'stage1j_fresh_panel'/f for f in ('pack.py','registry.json','workload.json','fresh-ratings.json','fresh-inventory.json','freeze.json')]
inputs+=list((ws/'stage1j_fresh_panel/pubmed/fresh').glob('*/[AB].json'))
inputs+=list((ws/'stage1j_fresh_panel/pubmed/fresh').glob('*/[AB]-batch.json'))
inputs += [ws/'stage1k_analysis_ownership'/f for f in ('target-index.tsv','target-trace.json','freeze.json','question.json','pubmed/development/40449880/B.json')]
for doc in ('camera','rod','collection'):
    p=ws/'pubmed_pilot/role_questions/run'/doc
    inputs += [p/'inherited.json',*p.glob('draws/*answer*.json'),*p.glob('draws/*nl2pln*.json')]
inputs += [ws/'pubmed_pilot/stroke_learner/retrieved.json',ws/'contextual_exemplar_trial/development.json',*list((ws/'pubmed_pilot/runs/kimi-k3-dev/39718197').glob('*/ingest.json'))]
(out/'input-hashes.json').write_text(json.dumps({str(p.relative_to(ws)):digest(p) for p in sorted(set(inputs))},indent=2)+'\n')
