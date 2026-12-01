import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.parser import ParseResult
from core.senf.extractor import SENFExtractor
from core.senf.features import FeatureBatch
from core.senf.role_registry import RoleEntry, RoleRegistry
from parsers.canonical_pln_parser import CanonicalPLNParser
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
from scripts import propose_senf_roles as cli
from storage.vector_store import VectorStore

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = (ROOT / "tests/fixtures/senf_roles/custody-dev.json").read_bytes()
ENTRY = RoleEntry(predicate="CustodyChange", arity=3, roles=[
    {"name": "Recipient", "definition": "New custodian"},
    {"name": "Item", "definition": "Transferred object"},
    {"name": "Sender", "definition": "Previous custodian"},
], limits="Only explicit transfers of custody.")


def test_proposal_binds_configured_lm_and_preserves_order():
    lm = SimpleNamespace(model="configured-model")
    predictor = Mock(return_value=SimpleNamespace(entry=ENTRY, reason="Passages identify all three participants."))
    with patch.object(cli.dspy, "Predict", return_value=predictor):
        draft, _ = cli.propose(EVIDENCE, lm)
    predictor.set_lm.assert_called_once_with(lm)
    assert draft.proposal.model == lm.model
    assert draft.proposal.evidence_sha256 == hashlib.sha256(EVIDENCE).hexdigest()
    assert draft.entries == [ENTRY]


def test_cli_uses_parser_factory_and_never_overwrites(tmp_path, monkeypatch):
    output = tmp_path / "draft.json"
    monkeypatch.setattr("sys.argv", ["propose", str(ROOT / "tests/fixtures/senf_roles/custody-dev.json"), str(output)])
    with patch.object(cli, "create_lm") as factory, patch.object(cli.dspy, "Predict") as predict:
        predict.return_value.return_value = SimpleNamespace(entry=None, reason="Ambiguous direction")
        assert cli.main() == 2
        assert not output.exists()
        factory.return_value.model = "configured-model"
        predict.return_value.return_value = SimpleNamespace(entry=ENTRY, reason="Consistent")
        assert cli.main() == 0
        contents = output.read_bytes()
        with pytest.raises(SystemExit):
            cli.main()
        assert output.read_bytes() == contents and factory.call_count == 2


def test_invalid_evidence_and_wrong_proposal_are_rejected():
    raw = json.loads(EVIDENCE)
    raw["arity"] = 4
    with patch.object(cli.dspy, "Predict") as predict:
        with pytest.raises(ValueError, match="Signature mismatch"):
            cli.propose(json.dumps(raw).encode(), Mock())
        predict.assert_not_called()
        predict.return_value.return_value = SimpleNamespace(
            entry=ENTRY.model_copy(update={"predicate": "Other"}), reason="different predicate")
        with pytest.raises(ValueError, match="different signature"):
            cli.propose(EVIDENCE, Mock())


def test_registry_validation():
    for roles in (ENTRY.roles[:-1], [ENTRY.roles[0]] * 3):
        with pytest.raises(ValueError, match="distinct role"):
            RoleEntry(**{**ENTRY.model_dump(), "roles": roles})
    for entries in ([ENTRY, ENTRY], [ENTRY.model_copy(update={"predicate": "Lent"})]):
        with pytest.raises(ValueError, match="Existing role"):
            SENFExtractor(registry=RoleRegistry(version=1, entries=entries))
    # The published biomedical proposal bundle uses the same extension point.
    SENFExtractor(registry=RoleRegistry.model_validate_json((ROOT / "data/senf_roles/pubmed.json").read_bytes()))


def test_normal_ingest_and_recall_after_registry_selection(tmp_path, monkeypatch):
    from config import get_settings
    cfg = get_settings()
    monkeypatch.setattr(CanonicalPLNParser, "__init__", lambda self: None)
    monkeypatch.setattr(cfg, "senf_role_registry_path", None)
    baseline = CanonicalSENFPLNParser()
    path = tmp_path / "roles.json"
    path.write_text(RoleRegistry(version=1, entries=[ENTRY]).model_dump_json())
    monkeypatch.setattr(cfg, "senf_role_registry_path", str(path))
    candidate = CanonicalSENFPLNParser()
    text = "Lin passed the camera to Ada."
    atoms = ["(: e (CustodyChange ada camera lin) (STV 1 1))", "(: x (CustodyChange camera) (STV 1 1))"]

    def ingest(parser):
        result = ParseResult(parser_state=("s1", text, FeatureBatch.empty()))
        data = parser.prepare_ingest(result, atoms)
        return VectorStore._senf_record({"nl": text, "pln": atoms, **data})

    old, new = ingest(baseline), ingest(candidate)
    assert candidate._validated_recalled_senf(old)
    assert candidate._validated_recalled_senf(new)
    assert baseline._validated_recalled_senf(new) is None
    assert candidate._validated_recalled_senf({**new, "senf_role_registry_sha256": "unknown"}) is None
    frames = new["senf"]["frames"]
    assert [r["name"] for r in frames[0]["roles"]] == ["Recipient", "Item", "Sender"]
    assert [r["name"] for r in frames[1]["roles"]] == ["Arg0"]
    assert new["senf_role_registry_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    for i, role in enumerate(frames[0]["roles"]):
        role["name"] = f"Arg{i}"
    assert old["senf"] == new["senf"]
    assert candidate._validated_recalled_senf(new) is None


def test_extension_retains_existing_entries_and_parent_records(tmp_path, monkeypatch):
    from config import get_settings

    parent = ROOT / "data/senf_roles/pubmed.json"
    lm = SimpleNamespace(model="configured-model")
    predictor = Mock(return_value=SimpleNamespace(entry=ENTRY, reason="Consistent"))
    with patch.object(cli.dspy, "Predict", return_value=predictor):
        draft, _ = cli.propose(EVIDENCE, lm, parent)
    assert draft.entries[:-1] == RoleRegistry.model_validate_json(parent.read_bytes()).entries
    assert draft.proposal.base_registry_sha256 == hashlib.sha256(parent.read_bytes()).hexdigest()
    child = tmp_path / "extended.json"
    child.write_text(draft.model_dump_json(exclude_none=True))
    with patch.object(cli.dspy, "Predict") as predict:
        with pytest.raises(ValueError, match="already has a configured"):
            cli.propose(EVIDENCE, lm, child)
        predict.assert_not_called()

    cfg = get_settings()
    monkeypatch.setattr(CanonicalPLNParser, "__init__", lambda self: None)
    monkeypatch.setattr(cfg, "senf_role_registry_path", str(parent))
    engine = CanonicalSENFPLNParser()
    text = "The study included fifty nurses."
    atoms = ["(: n (SampleSize study 50) (STV 1 1))"]
    data = engine.prepare_ingest(ParseResult(parser_state=("s2", text, FeatureBatch.empty())), atoms)
    stored = VectorStore._senf_record({"nl": text, "pln": atoms, **data})
    monkeypatch.setattr(cfg, "senf_role_registry_path", str(child))
    monkeypatch.setattr(cfg, "senf_role_registry_history", [str(parent)])
    assert CanonicalSENFPLNParser()._validated_recalled_senf(stored)


def test_dotenv_supplies_the_same_model_factory(tmp_path, monkeypatch):
    from config import get_settings
    from parsers import canonical_pln_parser
    monkeypatch.chdir(tmp_path)
    for key in ("OPENAI_MODEL", "OPENAI_API_KEY", "OPENAI_BASE_URL"):
        monkeypatch.delenv(key, raising=False)
    (tmp_path / ".env").write_text(
        "OPENAI_MODEL=openrouter/example/model\nOPENAI_API_KEY=test-placeholder\n"
        "OPENAI_BASE_URL=https://example.test/v1\n")
    get_settings.cache_clear()
    try:
        assert cli.create_lm is canonical_pln_parser.create_lm
        with patch("core.lm.dspy.LM") as make:
            cli.create_lm()
        make.assert_called_once_with("openrouter/example/model", api_key="test-placeholder",
                                     base_url="https://example.test/v1", cache=False)
    finally:
        get_settings.cache_clear()
