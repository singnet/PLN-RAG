import hashlib, json, re, sys
from pathlib import Path
from datetime import datetime, timezone
D = Path(__file__).resolve().parent
P = D.parent
sys.path.insert(0, str(P/'scope_followup'))
from fetch import fetch, records
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text())
def save(p, x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
queries = {
    'family': '("regression models"[tiab] AND ("models adjusted for"[tiab] OR "models were adjusted for"[tiab] OR "models adjusting for"[tiab]))',
    'stage': '(("further adjustment"[tiab] OR "additional adjustment"[tiab] OR "further adjusted"[tiab]) AND (HR[tiab] OR "hazard ratio"[tiab]) AND mortality[tiab])'}
if __name__ == '__main__':
    freeze = D/'freeze.json'
    if sys.argv[1]=='freeze':
        assert not freeze.exists()
        seen=set()
        for path in P.rglob('*'):
            if D in path.parents: continue
            seen.update(re.findall(r'(?<!\d)[1-4]\d{7}(?!\d)',path.name))
            if path.suffix in ('.json','.jsonl','.tsv','.csv','.md','.py','.txt'):
                seen.update(re.findall(r'(?<!\d)[1-4]\d{7}(?!\d)',path.read_text(errors='replace')))
        save(D/'exclusions.json',sorted(seen))
        manifest=P/'adjustment_readout/manifest.json'
        for k,v in read(manifest)['files'].items(): assert sha(P.parent/k)==v,k
        save(freeze,dict(utc=datetime.now(timezone.utc).isoformat(),base=read(manifest)['base'],repair_manifest=sha(manifest),
                         hashes={f:sha(D/f) for f in ['protocol.md','select_papers.py','exclusions.json']}))
    else:
        for f,v in read(freeze)['hashes'].items(): assert sha(D/f)==v
        for key,q in queries.items():
            path=D/(key+'-pool.json')
            if path.exists(): continue
            term=q+' AND 2016:2025[dp] AND hasabstract NOT (review[pt] OR protocol[ti])'
            search=json.loads(fetch('esearch.fcgi',dict(db='pubmed',term=term,retmode='json',retmax=200,sort='pub date')))['esearchresult']
            ids=sorted(set(search['idlist'])-set(read(D/'exclusions.json')),key=lambda p:hashlib.sha256(('senf-readout-transfer/1/'+p).encode()).digest())[:30]
            rows=records([dict(pmid=i,study_group='pmid-'+i,split='reserved') for i in ids],fetch('efetch.fcgi',dict(db='pubmed',id=','.join(ids),retmode='xml')))
            save(path,dict(query=term,ids=ids,rows=rows))
