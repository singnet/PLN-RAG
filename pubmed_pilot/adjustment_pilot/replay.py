"""Replay a single AdjustedFor role entry on the cached development SENF inputs."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent
REPO = PILOT.parent / "PLN-RAG"
sys.path.insert(0, str(REPO))
from core.senf.exemplars import score_exemplars
from core.senf.extractor import SENFExtractor, _ROLE_REGISTRIES
from core.senf.types import senf_from_payload, senf_to_payload


def read(path):
    return json.loads(path.read_text())


def candidate(spec):
    if spec["predicate"] != "AdjustedFor" or spec["arity"] != 2 or spec["scope"] != "exact_signature":
        raise ValueError("Unsupported patch scope; implement and check its semantics before freezing.")
    roles = spec["roles"]
    if len(roles) != 2 or len(set(roles)) != 2 or set(roles) != set(spec["meaning_by_role"]):
        raise ValueError("Expected two distinct role names with definitions")
    mapping = {**_ROLE_REGISTRIES["baseline"], ("AdjustedFor", 2): tuple(roles)}
    # Instantiate an isolated extractor with the production lookup code. The baseline map is untouched.
    with patch.dict(_ROLE_REGISTRIES, {"pilot_candidate": mapping}):
        return SENFExtractor(role_registry="pilot_candidate")


def replay(batch, model, spec):
    old = batch["senf"]
    if not all(a in [" ".join(s.split()) for s in batch["accepted_atoms"]] for a in old["source_atoms"]):
        raise ValueError("Stored semantic source missing from accepted atoms")
    text = " ".join(batch["text_units"])
    result = model.extract(old["sentence_id"], text, old["source_atoms"])
    new = senf_to_payload(score_exemplars(result))
    if senf_from_payload(new) is None:
        raise ValueError("Undecodable replay payload")
    expected = deepcopy(old)
    pairs = []
    symbols = {e["entity_id"]: e["canonical_symbol"] for e in old["entities"]}
    for f in expected["frames"]:
        if f["predicate_head"] != "AdjustedFor" or len(f["roles"]) != 2:
            continue
        values = []
        for i, role in enumerate(f["roles"]):
            if role["name"] != f"Arg{i}" or role["position"] != i:
                raise ValueError("Unexpected inherited role binding")
            filler = role["filler"]
            values.append(symbols[filler["entity_id"]] if filler["type"] == "entity_ref" else filler)
            if spec:
                role["name"] = spec["roles"][i]
        pairs.append(dict(frame=f["frame_id"], atom_id=f["source_atom_id"], values=values,
                          roles=[r["name"] for r in f["roles"]],
                          clause=f["clause_role"], polarity=f["polarity"]))
    if new != expected:
        raise ValueError(f"Unexpected change outside the proposed labels: {old['sentence_id']}")
    return pairs


def development():
    run = PILOT / "runs/kimi-k3-dev"
    spec_file = HERE / "llm-proposal.json"
    spec = read(spec_file)
    original = SENFExtractor()
    proposal = candidate(spec)
    with (PILOT / "expansion-split.tsv").open() as f:
        dev = {r["pmid"] for r in csv.DictReader(f, delimiter="\t") if r["split"] == "development"}
    reference = {(r["pmid"], r["keys"]): list(r["roles"].values())
                 for r in read(PILOT / "registry-gap-counts.json")["pilot"]}
    if {m.parent.name for m in run.glob("*/complete.json")} != dev:
        raise ValueError("Incomplete or unexpected development capture")
    found = set()
    totals = Counter()
    audit = []
    for pmid in sorted(dev):
        d = run / pmid
        path = d / read(d / "complete.json")["attempt"]
        for i, batch in enumerate(read(path / "ingest.json")["batches"], 1):
            if batch["senf"] is None:
                totals["original_batches_without_payload"] += 1
                continue
            baseline_pairs = replay(batch, original, None)
            patched_pairs = replay(batch, proposal, spec)
            totals["verified_payload_pairs"] += 1
            totals["frames_per_arm"] += len(batch["senf"]["frames"])
            for base, pair in zip(baseline_pairs, patched_pairs, strict=True):
                positions = [k for k, a in enumerate(batch["accepted_atoms"], 1) if a.split()[1] == pair["atom_id"]]
                if len(positions) != 1:
                    raise ValueError("Ambiguous claim provenance")
                key = pmid, f"{i}.{positions[0]}"
                if key in found or pair["values"] != reference[key] or pair["values"] != base["values"]:
                    raise ValueError(f"Unexpected development pair {key}")
                found.add(key)
                meanings = {spec["meaning_by_role"][r]: v for r, v in zip(pair["roles"], pair["values"])}
                correct = meanings == dict(zip(("analysis_source", "adjustment_variable"), reference[key]))
                totals["original_source_faithful"] += 1
                totals["proposal_source_faithful"] += correct
                totals["proposal_correctly_named_pairs"] += correct
                totals["proposal_new_binding_errors"] += not correct
                audit.append(dict(pmid=pmid, key=key[1], original=base, proposed=pair))
    if found != reference.keys():
        raise ValueError("Missing development reference")
    controls = {}
    for predicate, args in (("AdjustedFor", "paper age sex"), ("StratifiedBy", "paper age"),
                            ("Measures", "paper age")):
        statement = f"(: check ({predicate} {args}) (STV 1 1))"
        inputs = ("s", "The study considered age.", [statement])
        baseline = senf_to_payload(original.extract(*inputs))
        controls[f"{predicate}/{len(args.split())}"] = senf_to_payload(proposal.extract(*inputs)) == baseline
    if not all(controls.values()):
        raise ValueError("Out-of-scope control changed")
    print(json.dumps(dict(proposal_sha256=hashlib.sha256(spec_file.read_bytes()).hexdigest(),
                          development_only=True, abstracts=len(dev), totals=totals,
                          unchanged_control_payloads=controls, pairs=audit), indent=2))


if __name__ == "__main__":
    development()
