"""Pin and replay the inspected challenge. Gold labels are read only for scoring."""
import csv
import json
import sys
from pathlib import Path

D=Path(__file__).resolve().parent
P=D.parent
ROOT=P.parent
sys.path.insert(0,str(P/'fresh_adjustment_audit'))
from evaluate import read,save,digest,now
sys.path.insert(0,str(ROOT/'PLN-RAG-scope'))
from core.statement_validation import parse_expression
from resolve import resolve

PREVIOUS=P/'owner_first'
CHALLENGE=P/'adjustment_scope_challenge'

def archived_inputs():
    old=read(CHALLENGE/'freeze.json')['inputs']
    rows=read(PREVIOUS/'paired.json')
    paths=[p for p in old if p.endswith('/ingest.json')]
    captures={}
    for pm in {r['pmid'] for r in rows}:
        path,=[p for p in paths if pm in Path(p).parts]
        captures[pm]=P/path
    files=[PREVIOUS/'dev/decisions.json',PREVIOUS/'paired.json',PREVIOUS/'family-control/result.json',PREVIOUS/'family-control/checker/item.json',
           PREVIOUS/'result-seal.json',PREVIOUS/'design.json',CHALLENGE/'scored-claims.json',CHALLENGE/'results-seal.json',CHALLENGE/'freeze.json',
           ROOT/'PLN-RAG-scope/core/statement_validation.py']
    for r in rows:
        files.extend([PREVIOUS/'dev/compare'/(r['code']+'.json'),PREVIOUS/'dev/checker'/(r['code']+'.json')])
    files.extend(captures.values())
    return captures,files

def pin():
    captures,files=archived_inputs()
    for folder,seal in [(PREVIOUS,'result-seal.json'),(CHALLENGE,'results-seal.json')]:
        for name,sha in read(folder/seal)['files'].items():
            assert digest(folder/name)==sha,name
    old=read(CHALLENGE/'freeze.json')['inputs']
    for f in captures.values():assert digest(f)==old[str(f.relative_to(P))]
    if (D/'input-pin.json').exists():raise FileExistsError('Existing pin')
    save(D/'input-pin.json',dict(utc=now(),artifacts={str(f.relative_to(ROOT)):digest(f) for f in files},
                                 captures={pm:str(f.relative_to(ROOT)) for pm,f in sorted(captures.items())},
                                 design={p:digest(D/p) for p in ('resolve.py','protocol.md','replay.py')}))

def context(path):
    result=[]
    for idx,b in enumerate(read(path)['batches'],1):
        payload=b['senf']
        if not payload:continue
        atoms={}
        for raw in b['accepted_atoms']:
            expr=parse_expression(raw)
            if len(expr)==4 and expr[0]==':' and isinstance(expr[2],list):
                atoms[expr[1]]=(raw,expr[2])
        entities={e['entity_id']:e['canonical_symbol'] for e in payload['entities']}
        for f in payload['frames']:
            atom_id=f['source_atom_id']
            if atom_id not in atoms or f['polarity'] is not True or f['clause_role']!='fact' or f['modality'] is not None:continue
            raw,e=atoms[atom_id]
            if not e or e[0] not in ('ModelOf','HazardRatio','AdjustedFor','AnalysisModel','AssessedAssociation') or f['predicate_head']!=e[0]:continue
            roles=sorted(f['roles'],key=lambda r:r['position'])
            ids=[r['filler'].get('entity_id') for r in roles]
            values=[entities[i] if i else r['filler'].get('value') for i,r in zip(ids,roles)]
            # Keep a fact only when its framed arguments agree with the same accepted expression.
            if len(e)!=len(values)+1 or any((parse_expression(v) if isinstance(v,str) and v.startswith('(') else v)!=arg for v,arg in zip(values,e[1:])):continue
            span=f['clause_span']
            excerpt=f['source_text'][span['start']:span['end']] if span else ''
            result.append(dict(atom=raw,expr=e,batch=idx,frame=f['frame_id'],roles=[r['name'] for r in roles],entities=ids,values=values,excerpt=excerpt))
    return result

def decision_rows():
    pin=read(D/'input-pin.json')
    for p,v in pin['artifacts'].items():assert digest(ROOT/p)==v,p
    for p,v in pin['design'].items():assert digest(D/p)==v,p
    facts={pm:context(ROOT/f) for pm,f in pin['captures'].items()}
    prior=read(PREVIOUS/'dev/decisions.json');gold={r['code']:r for r in read(PREVIOUS/'paired.json')}
    earlier={r['code']:r for r in read(CHALLENGE/'scored-claims.json')}
    control=read(PREVIOUS/'family-control/result.json')
    family=next(r for r in prior if r['owner_record']==control['owner_record'])
    marker='extra-narrowing'
    gold[marker]=dict(pmid=gold[family['code']]['pmid'],group='narrowing_control',edit='narrow',expected_strict=False,expected_paper=True)
    prior.append(dict(code=marker,claim=control['claim'],passages=control['passages'],owners=family['owners'],
                      comparison=control['comparison'],candidate=control['candidate'],current=control['current']))
    out=[]
    for r in prior:
        code=r['code'];g=gold[code]
        revised,trace=resolve(r['claim'],r['passages'],r['owners'],r['comparison'],r['candidate'],facts[g['pmid']])
        assert revised['paper']==r['candidate']['paper'] and revised['kind']==r['candidate']['kind']
        out.append(dict(code=code,pmid=g['pmid'],group=g['group'],edit=g['edit'],claim=r['claim'],
                        passages=r['passages'],owner_records=r['owners'],prior=r['candidate'],revised=revised,resolution=trace,
                        whole_abstract=earlier[code]['readouts'] if code in earlier else None,passage_only=r['current'],
                        expected_paper=g['expected_paper'],expected_strict=g['expected_strict']))
    assert len(out)==24 and len({r['code'] for r in out})==24
    return out,facts

def main():
    rows,facts=decision_rows()
    save(D/'paired.json',rows)
    changed=[r for r in rows if r['prior']!=r['revised']]
    save(D/'changed-decisions.json',changed)
    with (D/'by-item.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['PMID','group','edit','claim','prior_paper','revised_paper','prior_exact','revised_exact','frozen_type'])
        for r in rows:w.writerow([r['pmid'],r['group'],r['edit'],r['claim'],r['prior']['paper'],r['revised']['paper'],r['prior']['strict'],r['revised']['strict'],r['prior']['kind']])
    trace={}
    for r in changed:
        owner=r['claim'][1:-1].split()[1]
        trace[r['code']]=[f for f in facts[r['pmid']] if owner in f['values'] or
                          (r['resolution'] and 'stages' in r['resolution']['evidence'] and
                           f['expr'][0] in ('ModelOf','HazardRatio') and f['values'][0] in
                           {x['values'][0] for x in facts[r['pmid']] if x['expr']==['ModelOf',x['values'][0],r['resolution']['evidence']['recorded_endpoints'][0]]})]
    save(D/'referent-traces.json',trace)
    print('Replayed',len(rows),'items;',len(changed),'changed.')
if __name__=='__main__':
    if sys.argv[1:] == ['pin']:pin()
    else:main()
