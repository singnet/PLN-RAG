"""Reconstruct literal atoms and exact frame excerpts using the previous readout."""
import gzip, importlib.util, json, secrets, sys
from collections import Counter
from common import *
old = P / 'contrastive_generation'
spec = importlib.util.spec_from_file_location('previous_packets',old/'packets.py')
prev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prev)

def make(phase):
    root = D/phase
    prev.D=root
    saltfile=root/'salt.txt'
    if not saltfile.exists(): saltfile.write_text(secrets.token_hex(24))
    key={}; costs={}
    for mark in sorted((root/'captures').glob('*/*/complete.json')):
        cap=mark.parent
        p=cap.name
        arm=cap.parent.name
        bundle=prev.packetize(arm,p,saltfile.read_text())
        graphs={s:set(v['originals']) for s,v in bundle['stages'].items()}
        union=sorted(set.union(*graphs.values()),key=lambda x:prev.token(saltfile.read_text(),p+x))
        tag=prev.token(saltfile.read_text(), p+'|'+arm+'|'+json.dumps(sorted(union)))[:16]
        ids={x:'a'+str(i) for i,x in enumerate(union,1)}
        row=next(json.loads(line) for line in (root/'corpus.jsonl').read_text().splitlines() if json.loads(line)['pmid']==p)
        packet=dict(source=row['text'],targets=rd(root/'inventory.json')[p],atoms={i:x for x,i in ids.items()})
        save(root/'audit-input'/f'{tag}.json',packet)
        key[tag]=dict(arm=arm,pmid=p,stages={s:[ids[x] for x in union if x in g] for s,g in graphs.items()},refs={ids[x]:v for x,v in bundle['refs'].items()},originals={s:{ids[k]:v for k,v in v['originals'].items()} for s,v in bundle['stages'].items()})
        attempt=cap/rd(mark)['attempt']
        batches=rd(attempt/'ingest.json')['batches']; calls=rd(attempt/'generation.json')['calls']
        cfg=rd(cap/'config.json')
        frozen=rd(old/'freeze.json')['capture']
        assert cfg['source_sha256']==frozen['source_sha256'] and cfg['packages']==frozen['packages']
        assert {k:v for k,v in cfg['settings'].items() if k!='canonical_pln_nl2pln_module_path'}=={k:v for k,v in frozen['settings'].items() if k!='canonical_pln_nl2pln_module_path'}
        expected_hash={'baseline':frozen['parser_program_sha256'],'previous':sha(old/'program.json'),'revision':sha(D/'program.json')}[arm]
        assert cfg['parser_program_sha256']==expected_hash
        ordered=[(x['text_units'],c['sentences']) for x,c in zip(batches,calls)]
        source_hash=hashlib.sha256(json.dumps(ordered).encode()).hexdigest()
        resp=[r for b in batches for r in b['responses']]
        messages=json.load(gzip.open(cap/'messages.json.gz'))
        assert [m['id'] for m in messages]==[r['generation_id'] for r in resp]
        assert all(len(m['messages'])=={'baseline':26,'previous':38,'revision':42}[arm] for m in messages)
        costs.setdefault(p,{})[arm]=dict(source_order_sha=source_hash,batches=len(calls),responses=len(resp),extra_responses=len(resp)-len(calls),finish=dict(Counter(m['finish_reason'] for m in messages)),**{k:sum(r[k] for r in resp) for k in ['prompt_tokens','completion_tokens','cached_tokens','provider_cost_usd']})
    for v in costs.values(): assert len({a['source_order_sha'] for a in v.values()})==1
    save(root/'key.json',key);save(root/'usage.json',costs)
if __name__=='__main__':make(sys.argv[1])
