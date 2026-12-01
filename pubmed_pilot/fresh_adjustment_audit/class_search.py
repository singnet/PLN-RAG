from select_studies import D, TOPIC, fetch, records, save
import hashlib
import json

query='(confounders[tiab] AND (potential[tiab] OR relevant[tiab]) AND (adjusted[tiab] OR adjusting[tiab])) AND '+TOPIC
if __name__=='__main__':
    assert (D/'class-amendment.json').exists()
    path=D/'class-indexed-ids.json'
    if not path.exists():
        ids=json.loads(fetch('esearch.fcgi',dict(db='pubmed',term=query,retmode='json',retmax=40,sort='pub date')))['esearchresult']['idlist']
        previously=set()
        for p in D.glob('*-pool.json'):
            previously.update(x['pmid'] for x in json.loads(p.read_text()))
        # Also exclude any identifier present in historical selection / abstract artifacts.
        import re
        for p in D.parent.rglob('*'):
            if D in p.parents or p.suffix not in {'.json','.jsonl','.tsv'}:continue
            if p.name.startswith(('screen','corpus','manifest','selection','fresh.jsonl','candidates','paper-','primary-','control-')):
                previously.update(re.findall(r'(?<!\d)\d{8}(?!\d)',p.read_text()))
        order=sorted(set(ids)-previously,key=lambda p:hashlib.sha256(('senf-fresh-audit-v1/'+p).encode()).digest())[:12]
        save(path,dict(query=query,returned=ids,order=order))
    order=json.loads(path.read_text())['order']
    if order and not (D/'class-indexed-pool.json').exists():
        xml=fetch('efetch.fcgi',dict(db='pubmed',id=','.join(order),retmode='xml'))
        save(D/'class-indexed-pool.json',records([dict(pmid=p,study_group='pmid-'+p,split='reserved') for p in order],xml))
