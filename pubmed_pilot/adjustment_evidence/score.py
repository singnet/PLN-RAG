"""Verify the sealed replay, then compare decisions to the archived primary judgments."""
import csv
import hashlib
from collections import Counter
from pathlib import Path

from check import HERE, PILOT, read, run
import json


def verify():
    freeze = read(HERE / "freeze.json")
    paths = {**freeze["frozen"], **freeze["inputs"]}
    for path, expected in paths.items():
        assert hashlib.sha256((PILOT.parent / path).read_bytes()).hexdigest() == expected, path
    for path, expected in read(HERE / "audit-seal.json")["hashes"].items():
        assert hashlib.sha256((HERE / path).read_bytes()).hexdigest() == expected, path
    for stage in ("development", "audit"):
        assert run(stage) == read(HERE / (stage + ".json")), stage


def score():
    verify()
    prior = {(w["pmid"], w["term"]): w for w in read(PILOT / "adjustment_membership/claim-witnesses.json")
             if w["arm"] == "frozen" and w["term"].startswith("(AdjustedFor ")}
    table, joined = [], []
    seen = set()
    abstract = {r["pmid"]:r["text"] for r in map(json.loads,(PILOT / "adjustment_membership/fresh.jsonl").read_text().splitlines())}
    fields = ["supported_admitted","unsupported_flagged","unsupported_admitted","supported_flagged","unresolved"]
    for pmid, study in read(HERE / "audit.json").items():
        counts = Counter()
        for claim in study["claims"]:
            keys = [(pmid,t) for t in claim["terms"]]
            seen.update(keys)
            refs = [prior[k] for k in keys]
            status, = {r["status"] for r in refs}
            reference_id, = {r["key"] for r in refs}
            bucket = (status + "_" + {"admit":"admitted","flag":"flagged"}[claim["decision"]]
                      if claim["decision"] != "unresolved" else "unresolved")
            counts[bucket] += 1
            assert bucket in fields
            row = dict(pmid=pmid, **claim, reference_id=reference_id, prior_status=status, audit_bucket=bucket)
            if bucket == "unresolved":
                # Explanatory context, after sealing. The frozen checker made no positive judgment.
                assert keys == [("39433104", "(AdjustedFor subanalysis_2017 additional_adjustment)")]
                quote = read(HERE / "audit-cards.json")[pmid]["passages"]["unspecified"][0]
                start = abstract[pmid].index(quote)
                row["review_context"] = dict(quote=quote,start=start,end=start+len(quote),
                    reason="The male subanalysis since 2017 is identifiable. The source reports additional adjustments without naming a variable or qualifying a class. The prior supported judgment credits the adjustment event. The frozen membership check abstained.")
            joined.append(row)
        table.append(dict(pmid=pmid,claims=sum(counts.values()),**{f:counts[f] for f in fields}))
    assert seen == set(prior)
    assert len({(r["pmid"],r["reference_id"]) for r in joined}) == len(joined)
    with (HERE / "by-paper.tsv").open("w") as out:
        writer = csv.DictWriter(out,fieldnames=list(table[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    (HERE / "scored-claims.json").write_text(json.dumps(joined,ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    score()
