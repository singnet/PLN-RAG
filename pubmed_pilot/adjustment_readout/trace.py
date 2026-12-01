"""Trace inspection cases from the sealed transfer experiment before revising the reader."""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
P = D.parent
T = P / "owner_transfer"
REPO = P.parent / "PLN-RAG-scope"
BASE = "80191c18702a44341848a002995c539e53bfe384"
PMIDS = ["41322081", "41032231", "38860394", "38697627"]


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def capture(pmid):
    root = T / "captures" / pmid
    return root / read(root / "complete.json")["attempt"]


def relevant(atom):
    terms = ["Model", "AdjustedFor", "AnalysisMethod", "HazardRatio", "AssessedWith",
             "AttenuatedAfterAdjustment", "NearlyIdenticalAfterAdjustment", "IsA "]
    return any(term in atom for term in terms)


def main():
    for seal in ["literal-seal.json", "evidence-seal.json", "results-seal.json"]:
        for path, digest in read(T / seal)["files"].items():
            assert sha(T / path) == digest, path
    manifest = P / "owner_context_revision/candidate-freeze.json"
    assert sha(manifest) == read(T / "design.json")["manifest"]
    for path, digest in read(manifest)["hashes"].items():
        assert sha(P.parent / path) == digest, path

    cfg = read(T / "captures/protocol.json")
    for path, digest in cfg["source_sha256"].items():
        original = subprocess.check_output(["git", "-C", str(REPO), "show", f"{BASE}:{path}"])
        assert hashlib.sha256(original).hexdigest() == digest, path

    out = {}
    for pmid in PMIDS:
        directory = capture(pmid)
        ingest = read(directory / "ingest.json")
        tape = read(directory / "generation.json")["calls"]
        batches = []
        for index, batch in enumerate(ingest["batches"], 1):
            calls = tape[batch["generation_start"]:batch["generation_stop"]]
            raw = [s for call in calls for s in call["statements"] if relevant(s)]
            accepted = [s for s in batch["accepted_atoms"] if relevant(s)]
            senf = batch["senf"]
            frames = [f for f in senf["frames"] if any(" " + f["source_atom_id"] + " " in s for s in accepted)]
            if raw or accepted:
                batches.append(dict(batch=index, input=batch["text_units"], raw=raw, accepted=accepted,
                                    frames=frames, entities=senf["entities"]))
        out[pmid] = dict(batches=batches, selected=read(T / "evidence.json")[pmid],
                         resolver=read(T / "context-audit.json")[pmid])
    write(D / "before.json", out)
    module = importlib.util.spec_from_file_location("frozen_context", P / "owner_context_revision/replay.py")
    frozen = importlib.util.module_from_spec(module)
    sys.path.insert(0, str(P / "owner_context_revision"))
    module.loader.exec_module(frozen)
    decisions = read(T / "decisions.json")
    inputs = {}
    for pmid in PMIDS:
        facts = frozen.context(capture(pmid) / "ingest.json")
        pairs = [item for item in decisions.values() if item["pmid"] == pmid]
        digest = hashlib.sha256(json.dumps(facts, ensure_ascii=False).encode()).hexdigest()
        assert len(pairs) == 2 and all(item["context_sha"] == digest for item in pairs)
        inputs[pmid] = {"facts": facts, "paired_records": pairs}
    write(D / "resolver-inputs.json", inputs)
    write(D / "reference.json", {
        "extraction": BASE, "selector": sha(P / "owner_first/checker.txt"),
        "selector_driver": sha(T / "run_check.py"), "selector_backend": sha(P / "fresh_adjustment_audit/evaluate.py"),
        "selected_evidence": sha(T / "evidence.json"), "model": cfg["settings"]["openai_model"],
        "program": cfg["parser_program_sha256"], "protocol": sha(T / "captures/protocol.json"),
        "checker": read(T / "design.json")["candidate"], "freeze": sha(manifest),
        "traces": sha(D / "before.json"), "captures": {p: sha(capture(p) / "ingest.json") for p in PMIDS}})


if __name__ == "__main__":
    main()
