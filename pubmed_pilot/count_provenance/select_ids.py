import csv,hashlib,json,subprocess,time
from pathlib import Path
from urllib.parse import urlencode
D=Path(__file__).resolve().parent
strata=[("vision","China"),("hearing","Japan"),("sleep","Brazil"),("knee","India"),("balance","South Korea"),("physical activity","Finland")]
used={r["pmid"] for r in csv.DictReader((D.parent/"manifest.tsv").open(),delimiter="\t")}
used.update(r["pmid"] for r in json.loads((D.parent/"sample_size_pilot/selection.json").read_text()))
results=[]
assert not (D/"selection.json").exists()
for topic,place in strata:
    query=f'"{topic}"[tiab] AND "{place}"[tiab] AND (("eligible"[tiab] AND "included"[tiab]) OR "control group"[tiab] OR "control subjects"[tiab]) AND humans[mh] AND hasabstract AND 2020:2024[dp] NOT (review[pt] OR protocol[ti])'
    url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"+urlencode(dict(db="pubmed",term=query,retmax=100,sort="pub date",retmode="json"))
    ans=json.loads(subprocess.check_output(["curl","-4","-fsS","--retry","3","--retry-all-errors","--max-time","30",url]))["esearchresult"]
    pool=sorted(set(ans["idlist"])-used,key=lambda i:hashlib.sha256(("senf-count-stage-1/"+i).encode()).hexdigest())
    pick=next(iter(pool),None);used.add(pick)
    results.append(dict(topic=topic,place=place,query=query,pmid=pick,idlist=ans["idlist"]))
    time.sleep(.4)
(D/"selection.json").write_text(json.dumps(results,indent=2)+"\n")
