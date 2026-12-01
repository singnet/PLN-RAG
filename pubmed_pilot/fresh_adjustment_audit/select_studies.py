import hashlib
import json
import sys
from pathlib import Path

D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,str(P/'scope_followup'))
from fetch import fetch, records
TOPIC='(sleep[tiab] OR obesity[tiab] OR "physical activity"[tiab] OR nutrition[tiab] OR osteoarthritis[tiab]) AND 2025[dp] AND hasabstract NOT (review[pt] OR protocol[ti])'
QUERIES={'multi':'("model 2"[tiab] OR "model 1"[tiab]) AND (adjusted[tiab] OR adjusting[tiab])',
         'list':'("adjusted for age"[tiab] OR "adjusting for age"[tiab])',
         'class':'("adjusted for potential confounders"[tiab] OR "adjusting for potential confounders"[tiab] OR "adjusted for relevant confounders"[tiab])'}
def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
    assert (D/'freeze.json').exists()
    seen=set()
    for pattern in ['*/corpus.jsonl','corpus.jsonl','*/fresh.jsonl','*/screen-*.json','analysis_scope/candidates-*.json','scope_followup/primary-*.json','scope_followup/control-[0-9]*.json','scope_followup/paper-[0-9]*.json']:
        for path in P.glob(pattern):
            if D in path.parents:continue
            data=([json.loads(x) for x in path.read_text().splitlines()] if path.suffix=='.jsonl' else json.loads(path.read_text()))
            seen.update(r['pmid'] for r in data if isinstance(r,dict) and 'pmid' in r)
    for key,q in QUERIES.items():
        path=D/(key+'-ids.json')
        if not path.exists():
            query='('+q+') AND '+TOPIC
            ids=json.loads(fetch('esearch.fcgi',dict(db='pubmed',term=query,retmode='json',retmax=40,sort='pub date')))['esearchresult']['idlist']
            order=sorted(set(ids)-seen,key=lambda p:hashlib.sha256(('senf-fresh-audit-v1/'+p).encode()).digest())[:12]
            save(path,dict(query=query,returned=ids,order=order))
        order=json.loads(path.read_text())['order']
        path=D/(key+'-pool.json')
        if order and not path.exists():
            xml=fetch('efetch.fcgi',dict(db='pubmed',id=','.join(order),retmode='xml'))
            save(path,records([dict(pmid=p,study_group='pmid-'+p,split='reserved') for p in order],xml))
