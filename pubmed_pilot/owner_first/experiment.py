"""Compare interpretations on immutable selected passages; seal owner records before unblinding claims."""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,str(P/'adjustment_scope_challenge'))
from challenge import projection,prior,read,save,digest,now
original_validate=prior.validate
def h(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False).encode()).hexdigest()
def validate(stage,r,data):
    if stage=='checker':
        return original_validate(stage,r,data)
    if stage=='owners':
        assert isinstance(r['records'],list)
        for rec in r['records']:
            level=rec['level']
            assert level in ('single_model','model_family','paper_wide','unspecified')
            assert rec['description'] and isinstance(rec['owner_words'],list) and rec['adjustment_words']
            assert bool(rec['owner_words'])==(level!='unspecified'), 'Empty owner_words only for unspecified'
            for q in rec['owner_words']+rec['adjustment_words']:
                assert q and any(q in s for s in data['passages']), 'Copy exact contiguous fragments from one passage each'
    elif stage=='compare':
        assert type(r['attested'])==bool and r['owner_match'] in ('same','different','unknown') and r['reason']
        assert all(type(i)==int and 0<=i<len(data['records']) for i in r['record_ids'])
        assert r['record_ids'] or not r['attested']
    else: raise ValueError(stage)
def setup():
    prior_dir=P/'adjustment_scope_challenge'
    src=prior_dir/'scored-claims.json'
    assert digest(src)==read(prior_dir/'results-seal.json')['files'][src.name]
    assert digest(D/'checker.txt')==digest(prior_dir/'checker.txt')
    jobs=[dict(code=r['code'],claim=r['claim'],passages=r['checker']['quotes']) for r in read(src)]
    save(D/'dev-inputs.json',jobs)
    files=['protocol.md','experiment.py','checker.txt','owners.txt','compare.txt','dev-inputs.json']
    save(D/'design.json',dict(utc=now(),files={s:digest(D/s) for s in files},source=digest(src),runner=digest(P/'fresh_adjustment_audit/evaluate.py'),readouts=digest(prior_dir/'challenge.py')))
def decision(base,match,claim):
    membership='supported' if match['attested'] else projection(base,claim)
    scope={'same':'supported','different':'unsupported','unknown':'unresolved'}[match['owner_match']]
    strict=scope if membership=='supported' else membership
    return dict(paper=membership,strict=strict,kind=base['kind'])
def run(phase):
    design=read(D/'design.json')
    for s,v in design['files'].items():assert digest(D/s)==v
    assert digest(P/'fresh_adjustment_audit/evaluate.py')==design['runner']
    assert digest(P/'adjustment_scope_challenge/challenge.py')==design['readouts']
    base=D/phase
    base.mkdir(exist_ok=True)
    for stage in ('checker','owners','compare'):
        dest=base/(stage+'.txt')
        if not dest.exists():dest.write_bytes((D/(stage+'.txt')).read_bytes())
        assert digest(dest)==design['files'][stage+'.txt']
    jobs=read(D/(phase+'-inputs.json'))
    prior.D=base
    # The shared request adapter uses its output directory to locate the project key.
    # Use the original workspace-relative credential resolver without exposing the key.
    import os
    if 'OPENAI_API_KEY' not in os.environ:
        env=D.parents[3]/'PLN-RAG and related experiments/PLN-RAG/.env'
        os.environ['OPENAI_API_KEY']=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in env.read_text().splitlines() if l.startswith('OPENAI_API_KEY='))
    prior.validate=validate
    owners={h(j['passages']):{'passages':j['passages']} for j in jobs}
    def batch(args):
        with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(prior.evaluate,args))
    first=[('owners',k,v) for k,v in owners.items()]+[('checker',j['code'],dict(abstract='\n'.join(j['passages']),claim=j['claim'])) for j in jobs]
    batch(first)
    seal=base/'owner-seal.json'
    hashes={k:digest(base/'owners'/(k+'.json')) for k in owners}
    if not seal.exists():save(seal,dict(utc=now(),records=hashes,inputs=digest(D/(phase+'-inputs.json'))))
    assert read(seal)['records']==hashes and read(seal)['inputs']==digest(D/(phase+'-inputs.json'))
    batch([('compare',j['code'],dict(**read(base/'owners'/(h(j['passages'])+'.json')),claim=j['claim'])) for j in jobs])
    out=[]
    for j in jobs:
        k=h(j['passages']);code=j['code'];cur=read(base/'checker'/(code+'.json'));comp=read(base/'compare'/(code+'.json'))
        out.append(dict(**j,owner_record=k,owners=read(base/'owners'/(k+'.json'))['records'],comparison=comp,
                        current=dict(paper=projection(cur,j['claim']),strict=cur['status'],kind=cur['kind']),candidate=decision(cur,comp,j['claim'])))
    save(base/'decisions.json',out)
if __name__=='__main__':
    if sys.argv[1]=='setup':setup()
    else:run(sys.argv[1])
