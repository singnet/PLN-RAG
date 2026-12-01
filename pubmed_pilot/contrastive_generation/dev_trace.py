import gzip,json
from common import *
R=P/'readout_transfer'
rendered=json.load(gzip.open(D/'development-rendered.json.gz'))
targets={t['id']:t for t in rd(R/'inventory.json')}
cases=[('T14',0,'qualified adjustment and logistic model both in direct input; no prior fact context','AdjustedFor study','IncludedForComparison'),
       ('T15',2,'1.28, mortality endpoint and original adjustments in one sentence. Reference contrast in earlier retrieved facts and adjacent direct treatment sentence. Later 1.16 stage unavailable as source to this call.','MortalityHazardRatio','AdjustedFor breast_cancer_mortality_hr_model'),
       *[(f'T{i}',2,'basic covariates, both endpoints and all three mortality estimates together in the four direct units. Prior context also named mortality; none of these numeric HRs was generated.','AttenuatedAssociation','AdjustedFor') for i in [17,18,19]]]
out={}
for k,index,description,*terms in cases:
    t=targets[k];p=t['pmid'];batch=rendered[p][index]
    path,=(R/'captures'/p).glob('*/generation.json')
    call=rd(path)['calls'][index]
    out[k]=dict(source_target=t,call_index=index,visibility=description,sentences=call['sentences'],context=call['context'],raw=[a for a in batch['raw'] if any(s in a for s in terms)],accepted=[a for a in batch['accepted'] if any(s in a for s in terms)],rendered_messages_sha256=hashlib.sha256(json.dumps(batch['messages'],ensure_ascii=False).encode()).hexdigest(),rendered_archive='development-rendered.json.gz')
save(D/'development-trace.json',out)
