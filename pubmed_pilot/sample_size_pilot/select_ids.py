import csv, hashlib, json, time
from pathlib import Path
from urllib.parse import urlencode
import subprocess

D=Path(__file__).resolve().parent
strata=[("hearing","Japan"),("sleep","Brazil"),("myopia","China"),("physical activity","Finland"),
        ("dental caries","India"),("low back pain","Ethiopia"),("loneliness","Spain"),("balance","South Korea")]
out=D/"selection.json"
if out.exists():
    raise SystemExit("Selection already recorded")
with (D.parent/"manifest.tsv").open() as f:
    used={r["pmid"] for r in csv.DictReader(f,delimiter="\t")}
results=[]
for topic, place in strata:
    query=f'"{topic}"[tiab] AND "{place}"[tiab] AND cross-sectional[tiab] AND hasabstract AND 2020:2024[dp] NOT (review[pt] OR protocol[ti])'
    args=dict(db="pubmed",term=query,sort="pub date",retmax=100,retmode="json",tool="senf_pilot")
    url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"+urlencode(args)
    response=json.loads(subprocess.check_output(["curl","-4","-fsS","--max-time","30","--retry","4","--retry-all-errors",url]))["esearchresult"]
    ids=response["idlist"]
    available=sorted(set(ids)-used,key=lambda p:hashlib.sha256(("senf-sample-v1/"+p).encode()).hexdigest())
    pmid=available[0] if available else None
    used.add(pmid)
    results.append(dict(topic=topic,place=place,query=query,count=response["count"],ids=ids,pmid=pmid))
    time.sleep(.5)
out.write_text(json.dumps(results,indent=2)+"\n")
