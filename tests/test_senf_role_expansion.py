import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

from api.models import IngestSource
from core.senf import expansion
from core.senf.extractor import SENFExtractor
from core.senf.role_evaluation import Reading, score
from core.senf.role_registry import ProposalOrigin, RoleEntry, RoleRegistry
from core.senf.types import SENF_PAYLOAD_KEY, senf_to_payload


ENTRY = RoleEntry(predicate="CustodyChange", arity=3, roles=[
    {"name": "Recipient", "definition": "New custodian"}, {"name": "Object", "definition": "Item"},
    {"name": "Transferor", "definition": "Previous custodian"}], limits="An explicit transfer")


def reading(source, recipient, item, sender):
    return Reading(status="asserted", evidence=source, reason="explicit transfer",
                   fillers=dict(Recipient=recipient, Object=item, Transferor=sender))


def test_source_answers_discriminate_direction_and_require_evidence():
    study = {"passage": "Ada passed the keys to Lin.", "atom": "(: e (CustodyChange lin key ada) (STV 1 1))"}
    correct = reading(study["passage"], "Lin", "keys", "Ada")
    assert score(ENTRY, study, correct)["outcome"] == "supported"
    reversed_atom = {**study, "atom": "(: e (CustodyChange ada key lin) (STV 1 1))"}
    assert [r["status"] for r in score(ENTRY, reversed_atom, correct)["roles"]] == ["wrong direction", "supported", "wrong direction"]
    for change in ({"status": "unclear"}, {"evidence": "A different sentence."}, {"fillers": {"Recipient": "Lin"}}):
        assert score(ENTRY, study, correct.model_copy(update=change))["outcome"] == "unresolved"


def test_auto_discovery_splits_documents_reuses_draft_and_retries_exact_gate(tmp_path, monkeypatch):
    manager = expansion.RoleExpansion(SimpleNamespace(senf_role_registry_path=None, senf_role_expansion_dir=str(tmp_path)))
    generated = []
    monkeypatch.setattr(expansion, "create_lm", lambda: SimpleNamespace(model="test-model"))

    def propose(data, lm, parent):
        generated.append(json.loads(data))
        origin = ProposalOrigin(model=lm.model, evidence_sha256=expansion.sha(data), instructions_sha256="1"*64, reason="explicit")
        return RoleRegistry(version=1, entries=[ENTRY], proposal=origin), "explicit"
    monkeypatch.setattr(expansion, "propose", propose)

    def judge(entry, ex, lm):
        return score(entry, ex, reading(ex["passage"], "Lin", "camera", "Ada"))
    monkeypatch.setattr(expansion, "read_roles", judge)
    verdicts = iter(["inconclusive", "pass"])
    candidates = []
    def gate(cfg, root, path, parent):
        candidates.append(path)
        return {"decision": next(verdicts)}
    monkeypatch.setattr(expansion, "stress25", gate)

    def ingest(i, source_id, kind="independent"):
        text = f"On day {i} Ada handed the camera to Lin."
        atom = "(: e (CustodyChange lin camera ada) (STV 1 1))"
        stored = senf_to_payload(SENFExtractor().extract("s", text, [atom]))
        manager.observe(text, IngestSource(document_id=source_id, kind=kind), [(text, [atom], {SENF_PAYLOAD_KEY: stored})])

    ingest(1, "paper1")
    ingest(1, "duplicate")
    ingest(2, "paper1")
    ingest(3, "paper2")
    assert not generated
    ingest(4, "paper3")
    ingest(5, "control", "synthetic")
    ingest(6, "paper4")
    assert not candidates
    ingest(7, "paper5")
    assert not manager.versions()
    ingest(7, "paper5")  # repeat the failed infrastructure check without another model draw
    (digest, path), = manager.versions()
    assert candidates == [path, path] and expansion.sha(path.read_bytes()) == digest
    assert [e["source_id"] for e in generated[0]["examples"]] == ["paper1", "paper2", "paper3"]
    assert len(generated) == 1
    with closing(sqlite3.connect(manager.db)) as db:
        state = json.loads(db.execute("SELECT record FROM candidates").fetchone()[0])
    assert state["status"] == "activated" and set(state["judgments"]) == {"paper4", "paper5", "control"}
    assert expansion.RoleExpansion(manager.cfg).versions() == manager.versions()
