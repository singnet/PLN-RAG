import re,sys
from common import *
sys.path.insert(0,str(P/'scope_followup'))
from fetch import fetch,records
queries={
 'stages':'(("further adjustment"[tiab] OR "additionally adjusted"[tiab]) AND ("hazard ratio"[tiab] OR HR[tiab]) AND (risk[tiab] OR mortality[tiab]))',
 'families':'(("poisson and"[tiab] OR "and poisson"[tiab] OR "linear and logistic"[tiab] OR "logistic and linear"[tiab]) AND (adjusted[tiab] OR adjusting[tiab] OR controlling[tiab]))',
 'classes':'(("baseline covariates"[tiab] OR "baseline differences"[tiab] OR "significant covariates"[tiab]) AND (adjusted[tiab] OR adjusting[tiab]))',
 'members':'(("adjusted for age"[tiab] OR "adjusting for age"[tiab]) AND (sleep[tiab] OR hearing[tiab]) AND regression[tiab])'}
if __name__=='__main__':
    if sys.argv[1]=='freeze':
        assert not (D/'freeze.json').exists()
        seen=set()
        for p in P.rglob('*'):
            if D in p.parents:continue
            if p.suffix in ('.json','.jsonl','.tsv','.csv','.md','.txt','.py'):
                seen.update(re.findall(r'(?<!\d)[1-4]\d{7}(?!\d)',p.read_text(errors='replace')))
            seen.update(re.findall(r'(?<!\d)[1-4]\d{7}(?!\d)',p.name))
        save(D/'exclusions.json',sorted(seen))
        prior=P/'readout_transfer'
        for name,h in rd(prior/'results-seal.json')['files'].items():assert sha(prior/name)==h
        save(D/'freeze.json',dict(utc=now(),base=BASE,prior=sha(prior/'results-seal.json'),capture=rd(prior/'captures/protocol.json'),model_kwargs={'temperature':None,'max_tokens':None,'cache':False,'num_retries':3},collective_hint=False,files={n:sha(D/n) for n in ['protocol.md','select_fresh.py','exclusions.json','program.py','program.json','synthetic-examples.json','capture.py','scoring.txt','development-rendered.json.gz']}))
    else:
        verify('freeze.json')
        for name,q in queries.items():
            path=D/(name+'-pool.json')
            if path.exists():continue
            term=q+' AND 2014:2025[dp] AND hasabstract NOT (review[pt] OR protocol[ti])'
            source=json.loads(fetch('esearch.fcgi',dict(db='pubmed',term=term,retmode='json',retmax=250,sort='pub date')))['esearchresult']
            ids=sorted(set(source['idlist'])-set(rd(D/'exclusions.json')),key=lambda p:hashlib.sha256(('senf-demos/1/'+p).encode()).digest())[:20]
            rows=records([dict(pmid=i,study_group='pmid-'+i,split='reserved') for i in ids],fetch('efetch.fcgi',dict(db='pubmed',id=','.join(ids),retmode='xml'))) if ids else []
            save(path,dict(term=term,search=source,rows=rows))
