"""Replay SENF preparation against the accepted atoms of the frozen Kimi run.

Run inside the PLN-RAG environment from its checkout, with no network.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from core.parser import ParseResult
from core.senf.features import FeatureBatch
from core.senf.types import SENF_PAYLOAD_KEY
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser


def main():
    run = Path(sys.argv[1])
    protocol = json.loads((run / "protocol.json").read_text())["settings"]
    assert protocol["senf_feature_provider"] == "none" and protocol["senf_exemplar_enabled"]
    parser = CanonicalSENFPLNParser()
    same = recovered = frames = atoms = 0
    impacted = set()
    corpus = Path(__file__).resolve().parent / "corpus.jsonl"
    expected = {r["pmid"]: r["text_sha256"] for r in map(json.loads, corpus.read_text().splitlines())
                if r["split"] == "development"}
    markers = sorted(run.glob("*/complete.json"))
    if {m.parent.name for m in markers} != set(expected):
        raise ValueError("Incomplete or unexpected development sample")
    for mark in markers:
        attempt = mark.parent / json.loads(mark.read_text())["attempt"]
        trace = json.loads((attempt / "ingest.json").read_text())
        if not trace["complete"] or trace["text_sha256"] != expected[mark.parent.name]:
            raise ValueError(f"Incomplete or mismatched trace: {attempt}")
        for index, batch in enumerate(trace["batches"]):
            previous = batch["senf"]
            sid = previous["sentence_id"] if previous else f"{trace['pmid']}:s{index + 1}"
            state = (sid, " ".join(batch["text_units"]), FeatureBatch.empty())
            result = parser.prepare_ingest(ParseResult(parser_state=state), batch["accepted_atoms"])
            current = (result or {}).get(SENF_PAYLOAD_KEY)
            if current is None or previous is not None and current != previous:
                raise ValueError(f"Replay mismatch in {sid}")
            if previous is None:
                recovered += 1
                atoms += len(batch["accepted_atoms"])
                frames += len(current["frames"])
                impacted.add(trace["pmid"])
            else:
                same += 1
    print(json.dumps(dict(identical=same, recovered=recovered, recovered_frames=frames,
                          accepted_atoms_in_recovered_batches=atoms, affected_papers=sorted(impacted))))


if __name__ == "__main__":
    main()
