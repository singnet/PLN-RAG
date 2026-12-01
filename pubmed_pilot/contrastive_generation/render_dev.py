import sys,json,gzip,hashlib
from pathlib import Path
sys.path.insert(0,'/app')
from dspy import ChatAdapter
from nl2pln import NL2PLNModule,pln_spec
from core.lm import create_lm
from benchmark_replay import content_hash
D=Path(__file__).resolve().parent
P=D.parent/'readout_transfer'
module=NL2PLNModule();module.load('data/simba_canonical_pln.json')
predict=module.nl2pln.predict
out={}
for p in ['41148145','33983438','37898163']:
    a,=(P/'captures'/p).glob('*/generation.json')
    b=json.loads(a.with_name('ingest.json').read_text())['batches']
    calls=json.loads(a.read_text())['calls']
    out[p]=[]
    for c,bt in zip(calls,b):
        assert c['pln_spec_sha256']==content_hash(str(pln_spec))
        msg=ChatAdapter().format(predict.signature,predict.demos,dict(sentences=c['sentences'],context=c['context'],pln_spec=pln_spec))
        out[p].append(dict(index=c['call_index'],messages=msg,raw=c['statements'],accepted=bt['accepted_atoms'],usage=bt['responses']))
lm=create_lm()
out['configuration']=dict(model=lm.model,kwargs={k:v for k,v in lm.kwargs.items() if k not in ['api_key','api_base','base_url']},adapter='dspy.ChatAdapter',num_retries=lm.num_retries,demos=len(predict.demos))
with gzip.open(D/'development-rendered.json.gz','wt') as f:json.dump(out,f,ensure_ascii=False)
print(out['configuration'])
