"""Audit exact-frame evidence references and re-assess affected studies with offsets resolved."""
from evaluator import evaluate
from heldout_replay import HERE, read, save


def main():
    prior = read(HERE/"scoring-audit.json")
    checks, rescored = {}, {}
    for pmid,rows in prior.items():
        packet = read(HERE/"paired"/f"{pmid}.packet.json")
        full = read(HERE/"paired"/f"{pmid}.json")
        by_id = {f["id"]:f for b in packet["batches"] for f in b["exact"]}
        checks[pmid] = []
        for row in rows:
            for pair in row["exact_pairs"]:
                evidence = {}
                for arm in ("x","y"):
                    f = pair[arm]
                    i = int(pair["id"].split("/")[0])-1
                    units = full[i][arm]["source_units"]
                    unit = next(u for u in units if u["source_unit_id"]==f["context"]["source_unit_id"])
                    bounds = f["clause_span"]
                    resolved = f["source_text"][bounds["start"]:bounds["end"]]
                    assert unit["text"] == resolved
                    targets = [u["source_unit_id"] for u in units for t in row["source_targets"]
                               if t["passage"] in u["text"]]
                    evidence[arm] = {"stored_source_unit":unit["source_unit_id"],"stored_clause_text":resolved,
                                     "inventory_passage_units":targets,"matches_inventory":unit["source_unit_id"] in targets}
                checks[pmid].append({"frame":pair["id"],**evidence})
                by_id[pair["id"]]["resolved_source_references"] = evidence
        if any(not e["x"]["matches_inventory"] or not e["y"]["matches_inventory"] for e in checks[pmid]):
            save(HERE/f"span-check-packet-{pmid}.json",packet)
            for attempt in range(1,4):
                label = "span-check-"+pmid + (f"-try-{attempt}" if attempt > 1 else "")
                try:
                    rescored[pmid] = evaluate("scoring",label,packet)
                    break
                except ValueError:
                    if attempt == 3:
                        raise
    save(HERE/"span-audit.json",checks)
    save(HERE/"span-check-scores.json",rescored)


if __name__=="__main__":
    main()
