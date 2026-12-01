"""Run the selector on the original once; share its passages, draws and paper context."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,os,sys
from search_pool import D,P,ROOT,manifest,rd,sha,now
sys.path.insert(0,str(P/'owner_context_revision'))
sys.path.insert(0,str(P/'owner_first'))
from experiment import prior,validate,decision,h,save,projection
from replay import context
from resolve import resolve

def verified(name):
    for f,v in rd(D/name)['files'].items():assert sha(D/f)==v,f

def ingest(p):
    root=D/'captures'/p
    return root/rd(root/'complete.json')['attempt']/'ingest.json'

def direct(stage,folder,jobs):
    dest=D/folder
    dest.mkdir(exist_ok=True)
    (dest/(stage+'.txt')).write_bytes((P/'owner_first'/(stage+'.txt')).read_bytes())
    prior.D=dest
    prior.validate=validate
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(prior.evaluate,[(stage,k,data) for k,data in jobs]))

def main(stage):
    for f,v in rd(manifest)['hashes'].items():assert sha(ROOT/f)==v,f
    for f,v in rd(D/'design.json')['hashes'].items():assert sha(D/f)==v
    verified('source-seal.json')
    verified('literal-seal.json')
    jobs=rd(D/'literals.json')
    corpus={r['pmid']:r for r in map(json.loads,(D/'corpus.jsonl').read_text().splitlines())}
    if not os.environ.get('OPENAI_API_KEY'):
        prior.D=D
        os.environ['OPENAI_API_KEY']=prior.key()
    if stage=='select':
        direct('checker','selector',[(p,dict(abstract=corpus[p]['text'],claim=r['original'])) for p,r in jobs.items()])
        evidence={p:rd(D/'selector/checker'/(p+'.json'))['quotes'] for p in jobs}
        save(D/'evidence.json',evidence)
        return
    verified('evidence-seal.json')
    ev=rd(D/'evidence.json'); ids=rd(D/'blind-ids.json')
    items=[(ids[p][k],p,r[k]) for p,r in jobs.items() for k in ('original','variant')]
    items.sort()
    direct('owners','interpretation',[(h(v),{'passages':v}) for v in ev.values()])
    owners={p:rd(D/'interpretation/owners'/(h(v)+'.json'))['records'] for p,v in ev.items()}
    save(D/'owner-seal.json',dict(utc=now(),records={p:h(v) for p,v in owners.items()}))
    direct('checker','interpretation',[(i,dict(abstract='\n'.join(ev[p]),claim=t)) for i,p,t in items])
    direct('compare','interpretation',[(i,dict(records=owners[p],claim=t)) for i,p,t in items])
    out={}
    for i,p,t in items:
        facts=context(ingest(p))
        cur=rd(D/'interpretation/checker'/(i+'.json'));comp=rd(D/'interpretation/compare'/(i+'.json'))
        pred=decision(cur,comp,t)
        cand,why=resolve(t,ev[p],owners[p],comp,pred,facts)
        out[i]=dict(pmid=p,claim=t,passages=ev[p],context_sha=h(facts),owners=owners[p],comparison=comp,predecessor=pred,candidate=cand,resolution=why)
    save(D/'decisions.json',out)
if __name__=='__main__':main(sys.argv[1])
