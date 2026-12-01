"""Validate and join the independent judgments to source passages, ordered atoms and both frames."""
from collections import Counter
import csv
from heldout_replay import HERE, read, save, sha

COLUMNS = ("studies","source_targets","accepted_exact_atoms","exact_frames","faithful_positional",
           "x_labeled_pairs","y_labeled_pairs","x_faithful","y_faithful","additional_faithful","corrected_errors",
           "new_unsupported","wrong_fillers","lost_faithful","collateral_changes","missing_targets",
           "alternative_atoms","unreadable_batches")
BOOL = [arm+"_"+field for arm in ("x","y") for field in ("faithful","pair_correct","wrong_binding","unsupported")]


def main():
    summary = read(HERE/"paired-summary.json")
    scores = read(HERE/"scoring.json")
    inventory = read(HERE/"inventory.json")
    assert sha(HERE/"inventory.json")==(HERE/"inventory.sha256").read_text().split()[0]
    assert set(scores)==set(summary["studies"])=={s["pmid"] for s in inventory["studies"]}
    audit, all_counts = {}, {}
    for pmid,assessment in scores.items():
        packet = read(HERE/"paired"/f"{pmid}.packet.json")
        pair = read(HERE/"paired"/f"{pmid}.json")
        targets = {t["id"]:t for t in packet["inventory"]}
        exact = {f["id"]:f for b in packet["batches"] for f in b["exact"]}
        atoms = {k:v for b in packet["batches"] for k,v in b["atoms"].items()}
        accepted_exact = {k for b in packet["batches"] for k in b["accepted_exact_atom_ids"]}
        no_frame_exact = accepted_exact - {i for f in exact.values() for i in f["atom_ids"]}
        seen_targets,seen_frames,seen_keys,seen_alt = set(),set(),set(),set()
        covered = set()
        audit[pmid] = []
        stats = summary["studies"][pmid]
        counts = Counter({k:stats.get(k,0) for k in ("accepted_exact_atoms","exact_frames","collateral_changes","unreadable_batches")})
        counts.update(studies=1,source_targets=len(targets))
        for row in assessment["claims"]:
            if row["key"] in seen_keys or any(type(row[k]) is not bool for k in BOOL):
                raise ValueError(f"Invalid or duplicate judgment {pmid}")
            t,f,alt = (set(row[k]) for k in ("source_ids","exact_frame_ids","alternative_atom_ids"))
            if not(t or f or alt) or t-targets.keys() or f-exact.keys() or alt-atoms.keys():
                raise ValueError(f"Invalid references {pmid} {row}")
            if not row["passage"] or row["passage"] not in packet["source"]["text"]:
                raise ValueError(f"Non-verbatim evidence {pmid} {row['key']}")
            if not f and any(row[k] for k in ("x_pair_correct","y_pair_correct","x_wrong_binding","y_wrong_binding")):
                raise ValueError(f"Binding without exact frame {pmid}")
            if row["x_pair_correct"] or row["x_wrong_binding"]:
                raise ValueError(f"Explicit meaning assigned to positional labels {pmid}")
            seen_targets |= t
            seen_frames |= f
            seen_keys.add(row["key"])
            seen_alt |= alt
            if f or alt:
                covered |= t
            counts["faithful_positional"] += bool(f) and row["x_faithful"]
            counts["x_labeled_pairs"] += row["x_pair_correct"]
            counts["y_labeled_pairs"] += row["y_pair_correct"]
            counts["x_faithful"] += row["x_faithful"]
            counts["y_faithful"] += row["y_faithful"]
            counts["additional_faithful"] += row["y_faithful"] and not row["x_faithful"]
            counts["corrected_errors"] += row["x_unsupported"] and row["y_faithful"] and not row["y_unsupported"]
            counts["new_unsupported"] += row["y_unsupported"] and not row["x_unsupported"]
            counts["wrong_fillers"] += row["y_wrong_binding"]
            counts["lost_faithful"] += row["x_faithful"] and not row["y_faithful"]
            relevant = alt | {k for fid in f for k in exact[fid]["atom_ids"]}
            other_frames = []
            for idx, batch in enumerate(packet["batches"]):
                for other in batch["other_frames"]:
                    if alt.intersection(other["atom_ids"]):
                        fid = other["id"].split("/",1)[1]
                        full = {arm:next(v for v in pair[idx][arm]["frames"] if v["frame_id"]==fid) for arm in ("x","y")}
                        other_frames.append({"id":other["id"],**full})
            audit[pmid].append({"judgment":row,"source_targets":[targets[k] for k in sorted(t)],
                "accepted_atoms":{k:atoms[k] for k in sorted(relevant)},
                "exact_pairs":[exact[k] for k in sorted(f)],"alternative_frames":other_frames})
        if seen_targets != targets.keys() or seen_frames != exact.keys() or not no_frame_exact <= seen_alt:
            raise ValueError(f"Incomplete union {pmid}")
        counts["alternative_atoms"] = len(seen_alt-accepted_exact)
        counts["missing_targets"] = len(targets.keys()-covered)
        all_counts[pmid] = {k:counts[k] for k in COLUMNS}
    totals = {k:sum(row[k] for row in all_counts.values()) for k in COLUMNS}
    with (HERE/"results.tsv").open("w") as out:
        writer = csv.DictWriter(out,["pmid",*COLUMNS],delimiter="\t")
        writer.writeheader()
        for pmid,row in all_counts.items():
            writer.writerow({"pmid":pmid,**row})
        writer.writerow({"pmid":"TOTAL",**totals})
    save(HERE/"scoring-audit.json",audit)
    print(totals)


if __name__=="__main__":
    main()
