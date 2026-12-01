from pathlib import Path
import hashlib,json,re,sys
D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,str(P/'scope_followup'))
from fetch import fetch,records
from datetime import datetime,timezone
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def rd(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
ROOT=P.parent
manifest=P/'owner_context_revision/candidate-freeze.json'
queries={
'family':'("regression models"[tiab] AND (adjusting[tiab] OR "adjusted for"[tiab])) AND (obesity[tiab] OR sleep[tiab] OR osteoarthritis[tiab])',
'stage':'(("further adjustment"[tiab] OR "additional adjustment"[tiab] OR "further adjusted"[tiab] OR "additional adjustments"[tiab]) AND (HR[tiab] OR "hazard ratio"[tiab])) AND (mortality[tiab] OR diabetes[tiab] OR cardiovascular[tiab])',
'reporting':'("we adjusted for"[Title/Abstract:~0] OR "results were adjusted for"[Title/Abstract:~0] OR "we controlled for"[Title/Abstract:~0]) AND (obesity[tiab] OR sleep[tiab] OR osteoarthritis[tiab])'}
def pin():
 for name,v in rd(manifest)['hashes'].items():assert sha(ROOT/name)==v,name
 seen=set()
 for path in P.rglob('*'):
    if D in path.parents or path.suffix not in ('.json','.tsv','.jsonl','.md'):continue
    if path.suffix=='.tsv' or path.name.startswith(('candidate','selection','screen','ids','order','corpus','fresh','development.jsonl','primary-','control-','paper-','inventory','manifest','multi-','list-','class-')) or 'pool' in path.name:
        seen.update(re.findall(r'(?<!\d)[1-4]\d{7}(?!\d)',path.read_text()))
 # Also exclude all capture directories regardless of manuscript or pool naming.
 seen.update(p.name for p in P.rglob('*') if re.fullmatch(r'\d{8}',p.name))
 save(D/'exclusions.json',sorted(seen))
 save(D/'design.json',dict(utc=now(),manifest=sha(manifest),hashes={n:sha(D/n) for n in ('protocol.md','search_pool.py','exclusions.json')},candidate=rd(manifest)['hashes']['pubmed_pilot/owner_context_revision/resolve.py']))
def main():
 if sys.argv[1]=='pin':
    assert not (D/'design.json').exists()
    pin();return
 for name,v in rd(D/'design.json')['hashes'].items():assert sha(D/name)==v
 for k,q in queries.items():
    out=D/(k+'-pool.json')
    if out.exists():continue
    term=f'({q}) AND 2015:2025[dp] AND hasabstract NOT (review[pt] OR protocol[ti])'
    result=json.loads(fetch('esearch.fcgi',dict(db='pubmed',term=term,retmode='json',retmax=120,sort='pub date')))['esearchresult']
    order=sorted(set(result['idlist'])-set(rd(D/'exclusions.json')),key=lambda p:hashlib.sha256(('owner-transfer-v1/'+p).encode()).digest())[:48]
    rows=[]
    for i in range(0,len(order),16):
        ids=order[i:i+16]
        xml=fetch('efetch.fcgi',dict(db='pubmed',id=','.join(ids),retmode='xml'))
        rows.extend(records([dict(pmid=p,study_group='pmid-'+p,split='reserved') for p in ids],xml))
    save(out,dict(query=term,result=result,order=order,rows=rows))
if __name__=='__main__':main()
