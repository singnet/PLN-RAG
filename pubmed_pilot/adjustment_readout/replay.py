"""Replay accepted atoms through service preparation, Qdrant write, and both SENF readers."""
import json
from hashlib import sha256
import sys
import uuid
from pathlib import Path

sys.path.insert(0, "/app")
from core.parser import ParseResult
from core.senf.features import FeatureBatch
from core.service import PLNRAGService
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
from storage.vector_store import VectorStore
from trace import D, T, PMIDS, read, sha


def replay(doc, path, export=None):
    batches = read(path)["batches"]
    parser = CanonicalSENFPLNParser()
    service = object.__new__(PLNRAGService)
    service._parser = parser
    db = VectorStore()
    db._collection = "senf_readout_replay_" + uuid.uuid4().hex
    db.embed = lambda _: [1.0, 0.0]
    expected = {}
    try:
        for b in batches:
            old = b["senf"]
            text = " ".join(b["text_units"])
            atoms = b["accepted_atoms"]
            result = ParseResult(parser_state=(old["sentence_id"], text, FeatureBatch.empty()))
            metadata, ok = service._prepare_parser_ingest(result, atoms, doc)
            assert ok and old == metadata["senf"], old["sentence_id"]
            db.store(text, atoms, [1.0, 0.0], metadata=metadata)
            expected[old["sentence_id"]] = (old, atoms, text)
        recalled = db.retrieve_senf_context("adjustment", len(batches))
        exact = db.retrieve_senf_branch_context("actual_root", len(batches))
        key = lambda r: r["senf"]["sentence_id"]
        assert sorted(recalled, key=key) == sorted(exact, key=key)
        assert {key(r) for r in recalled} == set(expected)
        out = []
        for r in sorted(recalled, key=key):
            old, atoms, text = expected[key(r)]
            assert (r["senf"], r["pln"], r["nl"]) == (old, atoms, text)
            assert parser._validated_recalled_senf(r) is not None, key(r)
            if export is not None:
                export.append(r)
            readout = r.get("senf_adjustments", {})
            if readout:
                assert readout["document_sha256"] == sha256(doc.encode()).hexdigest()
            for record in readout.get("records", []) + readout.get("unresolved", []):
                evidence = record["parsed_region"]
                for span in [*evidence["spans"], *evidence.get("anchors", {}).values()]:
                    assert doc[span["start"]:span["end"]] == span["text"]
                for src in record["sources"]:
                    assert src["atom"] in atoms
            out.append({"batch": key(r), "accepted": len(atoms), "frames": len(old["frames"]),
                        "role_assignments": sum(len(f["roles"]) for f in old["frames"]),
                        "readout": r.get("senf_adjustments")})
        return {"capture_sha256": sha(path), "batches": out}
    finally:
        db.reset()  # Unique collection created by this invocation.
        db._client.close()


def main():
    docs = {r["pmid"]: r["text"] for r in map(json.loads, (T/"corpus.jsonl").read_text().splitlines())}
    ref = read(D/"reference.json")
    for name in ("evidence-seal.json", "literal-seal.json"):
        for file, digest in read(T/name)["files"].items():
            assert sha(T/file) == digest, file
    result = {}
    export = {}
    for pmid in PMIDS:
        root = T/"captures"/pmid
        path = root/read(root/"complete.json")["attempt"]/"ingest.json"
        assert sha(path) == ref["captures"][pmid]
        result[pmid] = replay(docs[pmid], path, export.setdefault(pmid, []))
    root = D/"collective-run/41032231"
    path = root/read(root/"complete.json")["attempt"]/"ingest.json"
    result["41032231_opt_in"] = replay(docs["41032231"], path, export.setdefault("41032231_opt_in", []))
    from regressions import verify
    result["regression_checks"] = verify(result, docs, path, replay)
    if "--export-records" in sys.argv:
        for capture_id, records in export.items():
            for record in records:
                print(json.dumps({"capture": capture_id, "record": record}, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
