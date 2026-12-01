"""Render the two comparison tables from the adjudicated stage-specific counts."""
import csv
from blind import D,read
rows=list(csv.DictReader((D/"per-study.tsv").open(),delimiter="\t"))
totals=read(D/"summary.json")
arms=("off","frozen","revised")
checks={"Correct owner and named member or qualified class (stored)":"stored_owner_and_covariate",
        "Qualified classes preserved / 6":"class_recovered","Explicit members recovered / 37":"member_recovered",
        "Explicit members omitted / 37":"member_omitted","Explicitly inherited member recovered / 1":"inherited_recovered",
        "Unsupported individual refinements (all emitted)":"emitted_refinement","Unsupported broader-owner assertions (all emitted)":"emitted_broader_owner",
        "All supported inventory targets / 46":"stored_targets","Inventory targets supported by the same frame’s excerpt / 46":"same_frame_supported_targets"}
out=["| Outcome, distinct claims (affected papers) | Hint off | Frozen hint | Revised hint |","|---|---:|---:|---:|"]
for label,k in checks.items():
    vals=[totals[arm][k] for arm in arms]
    out.append("| "+label+" | "+" | ".join(f"{v['distinct_claims']} ({v['papers']})" for v in vals)+" |")
out+=["","| PMID | Source targets | Correct owner and member/class, off / frozen / revised | Broader-owner errors, off / frozen / revised | Same-frame support, off / frozen / revised |",
      "|---|---:|---:|---:|---:|"]
for p in read(D/"inventory.json"):
    rr={r["arm"]:r for r in rows if r["pmid"]==p}
    out.append(f"| {p} | {rr['off']['targets']} | "+" | ".join(" / ".join(rr[a][k] for a in arms) for k in ("stored_owner_and_covariate","emitted_broader_owner","same_frame_supported_targets"))+" |")
(D/"tables.md").write_text("\n".join(out)+"\n")
