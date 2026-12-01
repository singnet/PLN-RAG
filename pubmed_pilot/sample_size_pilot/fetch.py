import subprocess
from urllib.parse import urlencode
from common import *
sys.path.insert(0,str(PILOT))
from prepare import records
verify()
out=D/"corpus.jsonl"
if out.exists():raise SystemExit("Corpus already saved")
rows=[dict(pmid=s["pmid"],split="reserved",study_group=s["topic"]+"/"+s["place"]) for s in read(D/"selection.json") if s["pmid"]]
url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?"+urlencode(dict(db="pubmed",retmode="xml",id=",".join(r["pmid"] for r in rows)))
xml=subprocess.check_output(["curl","-4","-fsS","--max-time","45","--retry","4","--retry-all-errors",url])
contents=records(rows,xml)
with out.open("x") as f:
    for r in contents:f.write(json.dumps(r,ensure_ascii=False)+"\n")
(D/"corpus.sha256").write_text(sha(out)+"  corpus.jsonl\n")
