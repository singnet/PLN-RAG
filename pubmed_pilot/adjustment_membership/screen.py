"""Freeze eligible ID streams before obtaining new abstracts."""
import csv
import hashlib
import json
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
P = D.parent
sys.path.insert(0,str(P/"scope_followup"))
from fetch import fetch, records

def read(path):
    return json.loads(path.read_text())

def order():
    old = P / "scope_followup"
    seen = {r["pmid"] for r in csv.DictReader((P/"manifest.tsv").open(), delimiter="\t")}
    for name in ("sample_size_pilot","count_provenance"):
        seen.update(r["pmid"] for r in read(P / name / "selection.json"))
    for folder, glob in ((P/"analysis_scope","candidates-*.json"),(old,"primary-*.json"),(old,"control-[0-9]*.json")):
        for path in folder.glob(glob):
            seen.update(r["pmid"] for r in read(path))
    scope = read(P/"analysis_scope/selection.json")["order"][40:]
    pool = read(old/"control-order.json")["response"]["idlist"]
    classes = sorted(pool, key=lambda p:hashlib.sha256(("membership-v1/"+p).encode()).digest())
    return {k:[p for p in stream if p not in seen][:18] for k,stream in (("members",scope),("classes",classes))}

if __name__=="__main__":
    if sys.argv[1]=="order":
        with (D/"order.json").open("x") as f:json.dump(order(),f,indent=2)
    else:
        assert (D/"freeze.json").exists()
        stream, index = sys.argv[1],int(sys.argv[2])
        ids = read(D/"order.json")[stream][index:index+6]
        path=D/f"screen-{stream}-{index}.json"
        if not path.exists():
            xml=fetch("efetch.fcgi",dict(db="pubmed",id=",".join(ids),retmode="xml"))
            rows=[dict(pmid=p,study_group="pmid-"+p,split="reserved") for p in ids]
            path.write_text(json.dumps(records(rows,xml),indent=2,ensure_ascii=False))
