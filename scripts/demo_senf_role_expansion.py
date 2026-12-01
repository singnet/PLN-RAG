"""Exercise ordinary document ingestion and verify pre/post records after service restart."""
import argparse
import asyncio
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from api.models import IngestSource
from config import get_settings
from core.service import PLNRAGService
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser


class ControlGeneration:
    """Known raw fixture outputs. Only the negative control reverses development order."""
    def __init__(self, row, index):
        recipient, item, sender = row["ordered"]
        contrast = [sender, item, recipient] if index < 3 else row["ordered"]
        self.statements = [
            f"(: e{index}a (CustodyChange {' '.join(row['ordered'])}) (STV 1 1))",
            f"(: e{index}b (TransferRecord {' '.join(contrast)}) (STV 1 1))",
        ]

    def generate(self, **kwargs):
        return SimpleNamespace(statements=self.statements, queries=[])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase", choices=["ingest", "restart"])
    cli.add_argument("--live-extraction", action="store_true", help="Use normal NL-to-PLN on the same documents")
    cli.add_argument("--documents", type=Path, help="Live-only JSON array of documents with id, kind and text")
    args = cli.parse_args()
    if args.documents and not args.live_extraction:
        cli.error("--documents requires --live-extraction")
    cfg = get_settings()
    root = Path(cfg.senf_role_expansion_dir)
    if not cfg.senf_role_expansion_enabled or not cfg.qdrant_collection.startswith("senf_expansion_demo_"):
        cli.error("Set the expansion flag, a dedicated directory and a senf_expansion_demo_ Qdrant collection")
    if args.phase == "ingest" and (root / "decisions.sqlite3").exists():
        cli.error("Use a fresh demo directory and Qdrant collection")
    docs = json.loads((args.documents or ROOT / "tests/fixtures/senf_roles/expansion-documents.json").read_text())
    parser = CanonicalSENFPLNParser()
    service = PLNRAGService(parser)
    try:
        if args.phase == "ingest":
            log = []
            for i, doc in enumerate(docs):
                if not args.live_extraction:
                    parser.set_generation_backend(ControlGeneration(doc, i))
                version = parser.role_registry_sha256
                row, = asyncio.run(service.ingest_batch([doc["text"]], [IngestSource(document_id=doc["id"], kind=doc["kind"])]))
                log.append({"source": doc["id"], "version": version, "ingestion": row.model_dump()})
                (root / "ingest.json").write_text(json.dumps(log, indent=2))
                print(i + 1, row.status, parser.role_registry_sha256, flush=True)
        else:
            store = service._vector_store
            paths = {"vector": store.retrieve_senf_context(docs[-1]["text"], 100),
                     "branch": store.retrieve_senf_branch_context("actual_root", 100)}
            evidence = {}
            for name, records in paths.items():
                evidence[name] = []
                for r in records:
                    parsed = parser._validated_recalled_senf(r)
                    if parsed is None:
                        raise ValueError(f"Unverifiable record on {name}")
                    evidence[name].append({"text": r["nl"], "sha256": r.get("senf_role_registry_sha256"),
                                           "frames": [[f.predicate_head, [x.name for x in f.roles]] for f in parsed.frames]})
            (root / "retrieval.json").write_text(json.dumps(evidence, indent=2))
            expected = json.loads((root / "ingest.json").read_text())
            expected_versions = {row["ingestion"]["text"]: row["version"] for row in expected if row["ingestion"]["atoms"]}
            for records in evidence.values():
                assert {r["text"]: r["sha256"] for r in records} == expected_versions
            with closing(sqlite3.connect(root / "decisions.sqlite3")) as db:
                decisions = {key: json.loads(value) for key, value in db.execute("SELECT signature,record FROM candidates")}
            (root / "decisions.json").write_text(json.dumps(decisions, indent=2))
            if not args.live_extraction:
                assert decisions["CustodyChange/3"]["status"] == "activated"
                assert decisions["TransferRecord/3"]["status"] == "withheld"
                assert expected_versions[docs[0]["text"]] is None
                assert expected_versions[docs[-1]["text"]] == parser.role_registry_sha256 and parser.role_registry_sha256
                for records in evidence.values():
                    for record in records:
                        roles = dict(record["frames"])["CustodyChange"]
                        assert (roles == ["Arg0", "Arg1", "Arg2"]) == (record["sha256"] is None)
            print({s: r["status"] for s, r in decisions.items()})
    finally:
        service.close()


if __name__ == "__main__":
    main()
