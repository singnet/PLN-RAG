"""Verify shared capture, replay both registries, and prepare neutral evidence per study."""
import hashlib
import json
from collections import Counter

from replay import HERE, PILOT, SENFExtractor, candidate, read, replay, score_exemplars, senf_to_payload
from core.statement_validation import parse_expression

RUN = PILOT / "runs/adjustment-heldout"
SPEC = read(HERE / "llm-proposal.json")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def has_exact(expr):
    if not isinstance(expr, list):
        return False
    return (len(expr) == 3 and expr[0] == "AdjustedFor") or any(has_exact(child) for child in expr)


def readout(frame):
    if frame["predicate_head"] == "AdjustedFor":
        by_meaning = {SPEC["meaning_by_role"].get(r["name"]): r["filler"] for r in frame["roles"]}
        if set(by_meaning) == {"analysis_source", "adjustment_variable"}:
            return by_meaning
    return None


def controls(a, b):
    result = {}
    for head, args, expected in (("AdjustedFor", "paper age", True), ("Measures", "paper age", False),
                                ("RestrictedTo", "paper age", False), ("StratifiedBy", "paper age", False),
                                ("AdjustedFor", "paper age sex", False)):
        atom = f"(: fact ({head} {args}) (STV 1 1))"
        inputs = ("control", "The study considered age.", [atom])
        x, y = [senf_to_payload(m.extract(*inputs)) for m in (a, b)]
        bound = readout(y["frames"][0])
        passed = readout(x["frames"][0]) is None and (bound is not None) == expected
        if expected:
            values = {e["entity_id"]:e["canonical_symbol"] for e in y["entities"]}
            passed = passed and {k:values[v["entity_id"]] for k,v in bound.items()} == {
                "analysis_source":"paper","adjustment_variable":"age"}
        else:
            passed = passed and x == y
        if not passed:
            raise ValueError(head)
        result[f"{head}/{len(args.split())}"] = {"named_readout":bool(bound), "passed":True}
    return result


def main():
    frozen = read(HERE / "freeze.json")
    if any(sha(PILOT.parent / path) != digest for path,digest in frozen["sha256"].items()):
        raise ValueError("Freeze checksum mismatch")
    if sha(HERE / "inventory.json") != (HERE / "inventory.sha256").read_text().split()[0]:
        raise ValueError("Inventory checksum mismatch")
    if read(RUN / "protocol.json") != read(HERE / "generation-config.json")["generation"]:
        raise ValueError("Capture protocol mismatch")
    sources = {r["pmid"]:r for r in map(json.loads,(PILOT/"corpus.jsonl").read_text().splitlines())}
    inventory = read(HERE / "inventory.json")["studies"]
    if {p.parent.name for p in RUN.glob("*/complete.json")} != {s["pmid"] for s in inventory}:
        raise ValueError("Capture does not cover the inventory")
    a, b = SENFExtractor(role_registry="baseline"), candidate(SPEC)
    directory = HERE / "paired"
    directory.mkdir(exist_ok=True)
    summary = {"controls":controls(a,b), "studies":{}}
    for study in inventory:
        pmid = study["pmid"]
        root = RUN / pmid
        attempt = root / read(root/"complete.json")["attempt"]
        ingest, tape = read(attempt/"ingest.json"), read(attempt/"generation.json")
        src = sources[pmid]
        if not (ingest["complete"] and ingest["split"]=="reserved" and
                ingest["pmid"] == tape["metadata"]["pmid"] == pmid and
                ingest["text_sha256"] == tape["metadata"]["text_sha256"] == src["text_sha256"]):
            raise ValueError(pmid)
        packet = {"source":{"pmid":pmid,"text":src["text"]}, "inventory":study["targets"],
                  "meanings":{**SPEC["meaning_by_role"],"Arg0":"first positional filler","Arg1":"second positional filler"},
                  "batches":[]}
        stats = Counter()
        opportunities = set()
        shared = []
        cursor = 0
        for i,batch in enumerate(ingest["batches"],1):
            if batch["generation_start"] != cursor or batch["generation_stop"] <= cursor:
                raise ValueError("Broken tape boundaries")
            cursor = batch["generation_stop"]
            atoms = {f"{i}.{j}":atom for j,atom in enumerate(batch["accepted_atoms"],1)}
            exact_atoms = [k for k,v in atoms.items() if has_exact(parse_expression(v)[2])]
            stats["accepted_exact_atoms"] += len(exact_atoms)
            record = {"units":batch["text_units"],"atoms":atoms,"readable":batch["senf"] is not None,
                      "accepted_exact_atom_ids":exact_atoms,"other_frames":[],"exact":[]}
            packet["batches"].append(record)
            stats["batches"] += 1
            stats["accepted_atoms"] += len(atoms)
            old = batch["senf"]
            if old is None:
                stats["unreadable_batches"] += 1
                shared.append(None)
                continue
            left,right = replay(batch,a,None), replay(batch,b,SPEC)
            new = senf_to_payload(score_exemplars(b.extract(old["sentence_id"]," ".join(batch["text_units"]),old["source_atoms"])))
            shared.append({"x":old,"y":new})
            bindings = {v["frame"]:v for v in right}
            id_map = {}
            for key,atom in atoms.items():
                words = atom.split()
                if len(words)>1:
                    id_map.setdefault(words[1],[]).append(key)
            stats["verified_frames"] += len(old["frames"])
            for x,y in zip(old["frames"],new["frames"],strict=True):
                refs = id_map.get(x["source_atom_id"],[])
                fid = str(i)+"/"+x["frame_id"]
                if x["frame_id"] in bindings:
                    if len(refs)!=1:
                        raise ValueError("Ambiguous source for adjustment")
                    opportunities.update(refs)
                    record["exact"].append({"id":fid,"atom_ids":refs,"ordered_fillers":bindings[x["frame_id"]]["values"],
                                            "x":x,"y":y})
                else:
                    record["other_frames"].append({"id":fid,"atom_ids":refs,"predicate":x["predicate_head"],
                         "clause":x["clause_role"],"polarity":x["polarity"],"context":x["context"],
                         "roles":[r["name"] for r in x["roles"]]})
            stats["exact_frames"] += len(left)
        if cursor != len(tape["calls"]):
            raise ValueError("Unconsumed generation tape")
        stats["distinct_exact_atoms_with_frames"] = len(opportunities)
        stats["collateral_changes"] = 0  # replay() asserts whole-payload equality with only two names changed
        save(directory / f"{pmid}.json",shared)
        save(directory / f"{pmid}.packet.json",packet)
        summary["studies"][pmid] = {**stats,"ingest_sha256":sha(attempt/"ingest.json"),
               "tape_sha256":sha(attempt/"generation.json"),"paired_sha256":sha(directory/f"{pmid}.json"),
               "packet_sha256":sha(directory/f"{pmid}.packet.json")}
    save(HERE/"paired-summary.json",summary)


if __name__=="__main__":
    main()
