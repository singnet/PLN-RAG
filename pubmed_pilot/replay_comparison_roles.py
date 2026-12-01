"""Compare frozen SENF payloads with baseline and comparison_v1 preparation and recall."""
import hashlib
import json
import os
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys

REPO = Path.cwd()
sys.path.insert(0, str(REPO))
from config import get_settings
from core.parser import ParseResult
from core.senf.features import FeatureBatch
from core.senf.types import SENF_PAYLOAD_KEY
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "runs/batching-kimi"
ROLES = {("GreaterThan", 2): ["LeftOperand", "RightOperand"],
         ("HigherAverageESS", 3): ["Study", "ComparedGroup", "ReferenceGroup"]}


def read(path):
    return json.loads(path.read_text())


def require(value, message):
    if not value:
        raise ValueError(message)


def replay(arm, expected):
    directory = RUN / arm
    protocol = read(directory / "protocol.json")
    require(protocol["split"] == "development", arm)
    require(hashlib.sha256((ROOT / "corpus.jsonl").read_bytes()).hexdigest() == protocol["corpus_sha256"], arm)
    require(protocol["settings"]["senf_feature_provider"] == "none", arm)
    require(protocol["settings"]["senf_exemplar_enabled"], arm)
    parsers = {}
    for registry in ("baseline", "comparison_v1"):
        os.environ["SENF_ROLE_REGISTRY"] = registry
        get_settings.cache_clear()
        parsers[registry] = CanonicalSENFPLNParser()
    markers = sorted(directory.glob("*/complete.json"))
    require({m.parent.name for m in markers} == set(expected), arm)
    counts = Counter()
    papers = {}
    for marker in markers:
        pmid = marker.parent.name
        trace = read(marker.parent / read(marker)["attempt"] / "ingest.json")
        require(trace["complete"] and trace["pmid"] == pmid and trace["text_sha256"] == expected[pmid], pmid)
        changes = []
        for i, batch in enumerate(trace["batches"], 1):
            old = batch["senf"]
            text = " ".join(batch["text_units"])
            accepted = batch["accepted_atoms"]
            payloads = {}
            for name, parser in parsers.items():
                state = old["sentence_id"], text, FeatureBatch.empty()
                meta = parser.prepare_ingest(ParseResult(parser_state=state), accepted)
                payloads[name] = meta[SENF_PAYLOAD_KEY]
            require(payloads["baseline"] == old, f"baseline drift {pmid}/{i}")
            predicted = deepcopy(old)
            changed = False
            for frame in predicted["frames"]:
                roles = frame["roles"]
                target = ROLES.get((frame["predicate_head"], len(roles)))
                if target:
                    for j, (role, label) in enumerate(zip(roles, target)):
                        require(role["name"] == f"Arg{j}" and role["position"] == j, frame["frame_id"])
                        role["name"] = label
                    changes.append(dict(batch=i, frame=frame["frame_id"], atom=frame["source_atom_id"],
                                        predicate=frame["predicate_head"]))
                    changed = True
            require(predicted == payloads["comparison_v1"], f"unexpected payload change {pmid}/{i}")
            record = {"nl": text, "pln": accepted, SENF_PAYLOAD_KEY: old}
            for name, parser in parsers.items():
                valid = parser._validated_recalled_senf(record) is not None
                counts[f"{name}_accepts_old"] += valid
                require(valid == (name == "baseline" or not changed), f"recall {name} {pmid}/{i}")
            record[SENF_PAYLOAD_KEY] = payloads["comparison_v1"]
            require(parsers["comparison_v1"]._validated_recalled_senf(record) is not None, f"new recall {pmid}/{i}")
            counts["new_accepts_new"] += 1
            counts["batches"] += 1
            counts["changed_batches"] += changed
            counts["frames"] += len(predicted["frames"])
        papers[pmid] = changes
    heads = Counter(item["predicate"] for changes in papers.values() for item in changes)
    return {"totals": counts, "changed_frames_by_predicate": heads, "changes_by_paper": papers}


def main():
    rows = map(json.loads, (ROOT / "corpus.jsonl").read_text().splitlines())
    expected = {row["pmid"]: row["text_sha256"] for row in rows if row["split"] == "development"}
    paths = ["config.py", "core/senf/extractor.py", "parsers/canonical_senf_pln_parser.py"]
    results = {"source_sha256": {p: hashlib.sha256((REPO / p).read_bytes()).hexdigest() for p in paths}}
    for arm in ("units-4", "units-8"):
        results[arm] = replay(arm, expected)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
