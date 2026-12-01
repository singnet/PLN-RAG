"""Replay six frozen papers through the selected parser. Optionally check both Qdrant readers."""
import argparse
import hashlib
import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.parser import ParseResult
from core.senf.features import FeatureBatch
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
from storage.vector_store import VectorStore


def read(path):
    return json.loads(path.read_text())


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("pilot", type=Path, help="path to the original pubmed_pilot fixture directory")
    args.add_argument("--qdrant", action="store_true", help="use a fresh temporary Qdrant collection per study")
    options = args.parse_args()
    root = options.pilot / "readout_transfer"
    seal = root / "results-seal.json"
    assert hashlib.sha256(seal.read_bytes()).hexdigest() == "8b502e14cd51e9722288f7fcb640d78f13bb2c28594f4c6c98c5b1aa871a921a"
    hashes = read(seal)["files"]
    def verified(path):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == hashes[str(path.relative_to(root))], path
        return path
    total = frames = 0
    papers = [json.loads(line) for line in verified(root / "previous.jsonl").read_text().splitlines()]
    for paper in papers:
        parser = CanonicalSENFPLNParser()
        cap = root / "captures" / paper["pmid"]
        marker = read(verified(cap / "complete.json"))
        trace = read(verified(cap / marker["attempt"] / "ingest.json"))
        recorded = {r["senf"]["sentence_id"]: r for r in paper["records"]}
        generated = {}
        skipped = []
        db = VectorStore() if options.qdrant else None
        if db:
            db._collection = "senf_publication_" + uuid.uuid4().hex
            db.embed = lambda _: [1., 0.]
        try:
            for index, batch in enumerate(trace["batches"], 1):
                if not batch["senf"]:
                    skipped.append(index)
                    continue
                key = batch["senf"]["sentence_id"]
                text = " ".join(batch["text_units"])
                atoms = batch["accepted_atoms"]
                data = parser.prepare_ingest(ParseResult(parser_state=(key, text, FeatureBatch.empty())), atoms)
                record = {"nl": text, "pln": atoms, "senf": data["senf"]}
                assert record == recorded[key] and parser._validated_recalled_senf(record)
                generated[key] = record
                frames += len(record["senf"]["frames"])
                if db:
                    db.store(text, atoms, [1., 0.], metadata=data)
            assert generated == recorded and skipped == [r["batch"] for r in paper["skipped"]]
            total += len(recorded)
            if db:
                for rows in (db.retrieve_senf_context("model adjustment", len(recorded)),
                             db.retrieve_senf_branch_context("actual_root", len(recorded))):
                    ordered = sorted(rows, key=lambda r: r["senf"]["sentence_id"])
                    assert ordered == paper["records"]
        finally:
            if db:
                db.reset()
                db.close()
    assert len(papers) == 6 and total == 19
    print(f"Matched {len(papers)} papers, {total} records, {frames} frames. Qdrant readers checked: {options.qdrant}.")


if __name__ == "__main__":
    main()
