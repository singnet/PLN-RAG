import sys
from select_ids import D,get,json
sys.path.insert(0,str(D.parent))
from prepare import records
order=json.loads((D/'selection.json').read_text())['order']
n=int(sys.argv[1]); ids=order[n:n+8]
rows=[dict(pmid=i,study_group="pmid-"+i,split="reserved") for i in ids]
out=D/f'candidates-{n}.json'
if out.exists():raise ValueError('Candidate block exists')
xml=get('efetch.fcgi',dict(db='pubmed',retmode='xml',id=','.join(ids)))
out.write_text(json.dumps(records(rows,xml),ensure_ascii=False,indent=2)+'\n')
