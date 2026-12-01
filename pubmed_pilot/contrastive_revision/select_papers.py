"""Create the precommitted source-only PubMed pools."""
import re,sys
from common import *
sys.path.insert(0,str(P/'scope_followup'))
from fetch import fetch,records
queries={
 'family':'("linear and logistic regression"[tiab] OR "logistic and linear regression"[tiab] OR "linear and logistic regressions"[tiab] OR "poisson and linear"[tiab]) AND (adjusting[tiab] OR "adjusted for"[tiab] OR "controlling for"[tiab])',
 'separate':'("model 1"[tiab] AND "model 2"[tiab]) AND ("adjusted for"[tiab] OR "additionally adjusted"[tiab])',
 'initial':'("further adjustment"[tiab] OR "further adjusted"[tiab]) AND ("hazard ratio"[tiab] OR HR[tiab]) AND (cardiovascular[tiab] OR mortality[tiab])',
 'crude':'("crude HR"[tiab] OR "unadjusted HR"[tiab] OR "crude hazard ratio"[tiab] OR "unadjusted hazard ratio"[tiab]) AND ("adjusted HR"[tiab] OR "adjusted hazard ratio"[tiab])',
 'strata':'("stratified by sex"[tiab] OR "stratified by gender"[tiab]) AND ("adjusted for age"[tiab] OR "adjusting for age"[tiab])'}
if __name__=='__main__':
    if sys.argv[1]=='rule':
        assert not (D/'selection-rule.json').exists()
        seen=set()
        for path in P.rglob('*'):
            if D in path.parents:continue
            if path.is_file() and path.suffix in ('.json','.jsonl','.tsv','.csv','.md','.txt','.py'):
                seen.update(re.findall(r'(?<!\d)[1-4]\d{7}(?!\d)',path.read_text(errors='replace')))
            seen.update(re.findall(r'(?<!\d)[1-4]\d{7}(?!\d)',path.name))
        save(D/'exclusions.json',sorted(seen))
        save(D/'selection-rule.json',dict(utc=now(),files={f:sha(D/f) for f in ['protocol.md','select_papers.py','exclusions.json']}))
    else:
        verify('selection-rule.json')
        for group,query in queries.items():
            path=D/'pools'/(group+'.json')
            if path.exists():continue
            term='('+query+') AND hasabstract AND 2014:2025[dp] NOT (review[pt] OR protocol[ti])'
            res=json.loads(fetch('esearch.fcgi',dict(db='pubmed',term=term,retmax=400,retmode='json',sort='pub date')))['esearchresult']
            pool=sorted(set(res['idlist'])-set(rd(D/'exclusions.json')),key=lambda p:hashlib.sha256(('bounded-revision/1/'+p).encode()).digest())[:18]
            rows=records([dict(pmid=p,study_group='pmid-'+p,split='reserved') for p in pool],fetch('efetch.fcgi',dict(db='pubmed',id=','.join(pool),retmode='xml'))) if pool else []
            save(path,dict(query=term,rows=rows))
