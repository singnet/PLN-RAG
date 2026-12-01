from select_papers import D, read, sha, save, fetch, records, hashlib, json, datetime, timezone, sys
term='("regression models"[tiab] AND (adjusted[tiab] OR adjusting[tiab]) AND (fracture[tiab] OR nutrition[tiab] OR physical activity[tiab])) AND 2016:2025[dp] AND hasabstract NOT (review[pt] OR protocol[ti])'
pin=D/'supplement-freeze.json'
if sys.argv[1]=='freeze':
    assert not pin.exists() and not read(D/'family-pool.json')['rows']
    save(pin,dict(utc=datetime.now(timezone.utc).isoformat(),reason='Original family pool empty. Supplemental family-only search before generation.',query=term,rule='Same frozen order, exclusions, first 3 eligible, maximum 30. Also exclude original stage pool.',prior=sha(D/'freeze.json'),script=sha(D/'family_supplement.py')))
else:
    assert read(pin)['script']==sha(D/'family_supplement.py')
    q=json.loads(fetch('esearch.fcgi',dict(db='pubmed',term=term,retmode='json',retmax=200,sort='pub date')))['esearchresult']
    ranked=sorted(set(q['idlist'])-set(read(D/'exclusions.json'))-set(read(D/'stage-pool.json')['ids']),key=lambda p:hashlib.sha256(('senf-readout-transfer/1/'+p).encode()).digest())[:30]
    rows=records([dict(pmid=p,study_group='pmid-'+p,split='reserved') for p in ranked],fetch('efetch.fcgi',dict(db='pubmed',id=','.join(ranked),retmode='xml')))
    save(D/'family-supplement.json',dict(query=term,search=q,ids=ranked,rows=rows))
