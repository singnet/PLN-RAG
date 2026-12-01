"""Check selected defaults and replay the inspected PubMed count-link regressions offline."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import Settings
from core.senf.exemplars import score_exemplars
from core.senf.extractor import SENFExtractor
from core.senf.types import senf_from_payload, senf_to_payload


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, help="also verify the original external captures and review")
    args = parser.parse_args()
    settings = Settings(_env_file=None)
    assert settings.parser == "canonical_pln" and settings.senf_role_registry == "baseline"
    assert settings.senf_weave_engine == "beam"
    assert not (settings.senf_collective_model_hints or settings.senf_analysis_scope_hints)
    assert (settings.parser_batch_sentences, settings.parser_batch_max_chars) == (4, 2000)
    assert sha(ROOT / settings.canonical_pln_nl2pln_module_path) == "98453b8d866ff0158c7850df7ebc30c733537d19a4b4558d3e85ef9e7047754e"
    fixture = json.loads((ROOT / "tests/fixtures/senf_pubmed/count-links.json").read_text())
    if args.pilot:
        assert sha(args.pilot / "scope_followup/count-regressions.json") == fixture["review_sha256"]
    total = corrected = 0
    for batch in fixture["batches"]:
        if args.pilot:
            assert sha(args.pilot / batch["source"]) == batch["input_sha256"]
        record = SENFExtractor(role_registry="pubmed_count_base").extract(
            batch["sentence_id"], batch["text"], batch["source_atoms"])
        payload = senf_to_payload(score_exemplars(record))
        assert senf_from_payload(payload) is not None
        assert len(payload["frames"]) == batch["frame_count"]
        total += len(payload["frames"])
        for change in batch["checks"]:
            frame, = [f for f in payload["frames"] if f["frame_id"] == change["frame_id"]]
            span = frame.pop("clause_span")
            assert span == change["span"] and frame.pop("frame_span") is None
            assert frame["context"].pop("source_unit_id") == change["unit_id"]
            assert batch["text"][span["start"]:span["end"]] == change["quote"]
            corrected += 1
        preserved = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        assert hashlib.sha256(preserved).hexdigest() == batch["preserved_payload_sha256"]
    assert (total, corrected) == (95, 4)
    print(f"Verified selected defaults, {total} preserved frames and {corrected} repaired count links.")


if __name__ == "__main__":
    main()
