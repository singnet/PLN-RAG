"""Summarize independent scope and citation judgments alongside the saved trace review."""
import csv
from copy import deepcopy

from scope_common import D, read, save, sha, verify


def summarize(scored, prefix=""):
    rows = []
    witnesses = []
    for target in read(D / "inventory.json"):
        pmid = target["pmid"]
        audit = read(D / "audit" / f"{pmid}.json")
        judgment = scored[pmid]
        semantic = judgment["semantic"]
        frames = audit["frames"]
        citations = judgment["links"]["judgments"]
        cited = {j["id"] for j in citations if j["supports_positive_scope"]}
        positive = set(semantic["positive_frames"])
        scoped_and_linked = bool(cited & positive)
        comparator_clear = not any(semantic[k] for k in
                                   ("wrong_attribution", "unscoped_adjustment", "propagation_hazard"))
        safe = semantic["positive_specific"] and semantic["both_analyses_identifiable"] and comparator_clear
        direct = any(frames[key]["predicate"] == "AdjustedFor" and frames[key]["clause"] == "fact"
                     for key in positive)
        ids = {j["id"] for j in citations}
        for key in ("positive_frames", "wrong_frames", "generic_frames", "context_frames",
                    "exclusion_frames", "adjustment_frames"):
            ids.update(semantic[key])
        witnesses.append({
            "pmid": pmid, "source_contrast": target, "adjudication": judgment,
            "evidence": {k: {"frame": frames[k], "accepted": [audit["atoms"][i] for i in frames[k]["atoms"]]}
                         for k in sorted(ids)},
        })
        rows.append(dict(pmid=pmid, covariate=target["covariate"],
                         specific=int(semantic["positive_specific"]), direct=int(direct),
                         analyses_distinct=int(semantic["both_analyses_identifiable"]),
                         wrong_comparator=int(semantic["wrong_attribution"]),
                         explicit_exclusion=int(semantic["explicit_comparator_exclusion"]),
                         paper_or_ambiguous=int(semantic["unscoped_adjustment"]),
                         potential_propagation=int(semantic["propagation_hazard"]),
                         has_adjustment_record=int(bool(semantic["adjustment_frames"])),
                         sentence_support=int(bool(cited)), scoped_record_linked=int(scoped_and_linked),
                         safe_binding=int(safe), complete=int(safe and scoped_and_linked)))
    with (D / f"{prefix}study.tsv").open("w", newline="") as out:
        writer = csv.DictWriter(out, rows[0], delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    save(D / f"{prefix}witnesses.json", witnesses)
    save(D / f"{prefix}totals.json", {k: sum(row[k] for row in rows) for k in rows[0]
                                      if k not in ("pmid", "covariate")})


def main():
    verify()
    for name, digest in read(D / "scoring-freeze.json")["files"].items():
        assert sha(D / name) == digest, name
    raw = {row["pmid"]: row for row in read(D / "judgments.json")}
    summarize(raw, "raw-")
    reviewed = deepcopy(raw)
    for pmid, changes in read(D / "trace-review.json").items():
        reviewed[pmid]["semantic"].update(changes["fields"])
        reviewed[pmid]["trace_review"] = changes["reason"]
    summarize(reviewed)


if __name__ == "__main__":
    main()
