"""Fetch the next frozen ID block without sending targets or extraction output."""
import sys
import json
import hashlib
from pathlib import Path
from urllib.parse import urlencode
import subprocess

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from prepare import records


def fetch(endpoint, params):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/" + endpoint + "?" + urlencode(params)
    return subprocess.check_output(["curl", "-4", "-fsS", "--retry", "3", "--max-time", "40", url])


def main():
    assert (D / "freeze.json").exists()
    stream, offset = sys.argv[1], int(sys.argv[2])
    prev = json.loads((D.parent / "analysis_scope/selection.json").read_text())["order"]
    if stream == "primary":
        ids = prev[16:40]
    elif stream == "paper":
        assert (D / "primary-16.json").exists()
        cache = D / "paper-order.json"
        if not cache.exists():
            import csv
            seen = {r["pmid"] for r in csv.DictReader((D.parent / "manifest.tsv").open(), delimiter="\t")}
            for previous in ("sample_size_pilot", "count_provenance"):
                seen.update(r["pmid"] for r in json.loads((D.parent / previous / "selection.json").read_text()))
            seen.update(prev[:40])
            query = ('("we adjusted for"[tiab] OR "study adjusted for"[tiab] OR "after accounting for"[tiab]) '
                     'AND (BMI[tiab] OR sleep[tiab] OR weight[tiab]) AND hasabstract AND 2018:2024[dp] NOT (review[pt] OR protocol[ti])')
            raw = json.loads(fetch("esearch.fcgi", dict(db="pubmed", term=query, retmode="json", sort="pub date", retmax=100)))["esearchresult"]["idlist"]
            ranked = sorted(set(raw) - seen, key=lambda p: hashlib.sha256(("scope-followup/" + p).encode()).digest())[:20]
            cache.write_text(json.dumps(dict(query=query, ids=ranked), indent=2))
        ids = json.loads(cache.read_text())["ids"]
    else:
        raise ValueError(stream)
    ids = ids[offset:offset + 8]
    path = D / f"{stream}-{offset}.json"
    if path.exists():
        return
    data = fetch("efetch.fcgi", dict(db="pubmed", id=",".join(ids), retmode="xml"))
    rows = [dict(pmid=i, study_group="pmid-" + i, split="reserved") for i in ids]
    path.write_text(json.dumps(records(rows, data), ensure_ascii=False, indent=2))
if __name__ == "__main__":
    main()
