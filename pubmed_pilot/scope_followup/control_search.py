import csv
import hashlib
import json
import sys
from fetch import D, fetch, records

path = D / "control-order.json"
if not path.exists():
    seen = {r["pmid"] for r in csv.DictReader((D.parent / "manifest.tsv").open(), delimiter="\t")}
    for name in ("sample_size_pilot", "count_provenance"):
        seen.update(r["pmid"] for r in json.loads((D.parent / name / "selection.json").read_text()))
    seen.update(json.loads((D.parent / "analysis_scope/selection.json").read_text())["order"][:40])
    query = '(adjusted[tiab] AND (confounders[tiab] OR covariates[tiab])) AND (BMI[tiab] OR sleep[tiab] OR weight[tiab]) AND hasabstract AND 2018:2024[dp] NOT (review[pt] OR protocol[ti])'
    raw = json.loads(fetch("esearch.fcgi", dict(db="pubmed", term=query, retmode="json", sort="pub date", retmax=100)))["esearchresult"]
    ids = sorted(set(raw["idlist"]) - seen, key=lambda p: hashlib.sha256(("scope-followup/" + p).encode()).digest())[:20]
    path.write_text(json.dumps(dict(query=query, ids=ids, response=raw), indent=2))
ids = json.loads(path.read_text())["ids"]
n = int(sys.argv[1])
ids = ids[n:n+8]
out = D / f"control-{n}.json"
if not out.exists() and ids:
    xml = fetch("efetch.fcgi", dict(db="pubmed", id=",".join(ids), retmode="xml"))
    rows = [dict(pmid=i, study_group="pmid-" + i, split="reserved") for i in ids]
    out.write_text(json.dumps(records(rows, xml), ensure_ascii=False, indent=2))
