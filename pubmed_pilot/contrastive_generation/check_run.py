from collections import Counter
import gzip,sys
from common import *
sys.path.insert(0,str(P.parent/'PLN-RAG-scope'))
from core.statement_validation import validate_statements
def main():
    verify('freeze.json');verify('inventory-seal.json')
    prior=P/'readout_transfer'
    assert sha(prior/'results-seal.json')==rd(D/'freeze.json')['prior']
    base=rd(P.parent/'PLN-RAG-scope/data/simba_canonical_pln.json')
    var=rd(D/'program.json')
    added=var['nl2pln.predict']['demos'][12:]
    assert len(added)==6
    var['nl2pln.predict']['demos']=var['nl2pln.predict']['demos'][:12]
    assert var==base
    assert all(not validate_statements(d['statements'])[1] for d in added)
    usage={};counts={}
    for p in rd(D/'inventory.json'):
        records={}
        for side in ('baseline','examples'):
            dest=D/'captures'/side/p
            a=dest/rd(dest/'complete.json')['attempt']
            batches=rd(a/'ingest.json')['batches'];calls=rd(a/'generation.json')['calls']
            cfg=rd(dest/'config.json')
            assert cfg['source_sha256']==rd(prior/'captures/protocol.json')['source_sha256']
            records[side]=[(x['text_units'],c['sentences']) for x,c in zip(batches,calls)]
            msg=json.load(gzip.open(dest/'messages.json.gz'))
            res=[r for b in batches for r in b['responses']]
            assert len(msg)==len(res) and all(c['id']==r['generation_id'] for c,r in zip(msg,res))
            u=dict(logical=len(calls),responses=len(res),extra_responses=len(res)-len(calls),prompt_tokens=sum(r['prompt_tokens'] for r in res),completion_tokens=sum(r['completion_tokens'] for r in res),cached_tokens=sum(r['cached_tokens'] for r in res),usd=sum(r['provider_cost_usd'] for r in res),finish_reasons=dict(Counter(m['finish_reason'] for m in msg)),providers=dict(Counter(r['provider'] for r in res)))
            usage.setdefault(side,{})[p]=u
            counts.setdefault(side,{})[p]=dict(batches=len(batches),raw=sum(len(c['statements']) for c in calls),accepted=sum(len(b['accepted_atoms']) for b in batches),frames=sum(len(r['senf']['frames']) for r in rd(dest/'retrieved.json')))
        assert records['baseline']==records['examples'],p
    save(D/'generation-cost.json',usage);save(D/'pipeline-counts.json',counts)
if __name__=='__main__':main()
