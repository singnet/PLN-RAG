from copy import deepcopy

import pytest

from core.senf.role_registry import RoleRegistry
from scripts.check_senf_expansion_stress25 import ARM, compare, registry_delta, validated_rows


def result(case_id, correct):
    return {
        "case": {"case_id": case_id, "expected_proof": True},
        "role_registry_sha256": None,
        "answer_correct": correct, "answer_score": float(correct), "proof_found": True,
        "end_to_end": {
            "ingest": [{"status": "success", "error": None, "atoms": ["(: e (Custody item) (STV 1 1))"]}],
            "query": {"executed_query": "(: $p (Custody item) $tv)", "senf": {"version": 7},
                      "query_status": "well_aligned", "proof": ["(: e (Custody item) (STV 1 1))"]},
        },
    }


def test_equal_totals_cannot_mask_a_lost_answer():
    before = {"A": result("A", True), "B": result("B", False)}
    after = {"A": result("A", False), "B": result("B", True)}
    gate = compare(before, after, before.keys(), {("Custody", 1)})
    assert gate["decision"] == "regression"
    assert gate["lost_answers"] == ["A"] and gate["gained_answers"] == ["B"]
    assert gate["gold_proof_regressions"] == []
    assert gate["cases"]["A"]["new_signature_occurrences_in_baseline_ingest"] == 1


def test_proof_loss_and_no_reference_success_are_visible():
    before = {"A": result("A", False), "B": result("B", True)}
    after = deepcopy(before)
    after["A"]["proof_found"] = False
    after["A"]["end_to_end"]["query"]["proof"] = []
    gate = compare(before, after, before.keys(), set())
    assert gate["decision"] == "regression" and gate["gold_proof_regressions"] == ["A"]
    assert gate["lost_answers"] == []
    assert compare({"A": before["A"]}, {"A": before["A"]}, ["A"], set())["decision"] == "inconclusive"
    assert compare(before, before, before.keys(), set())["decision"] == "pass"


def test_replay_evidence_must_be_complete_and_match_registry():
    ids = ["A", "B"]
    rows = [result(i, True) for i in ids]
    runs = [{"parser": ARM, "case_id": i, "calls": 1, "context_mismatches": 0,
             "repeated_calls": 0, "unconsumed_calls": {}, "feature_calls": 0,
             "unconsumed_feature_calls": {}} for i in ids]
    report = {"valid": True, "validity_warnings": [], "suite": "stress25_v1", "case_count": 2,
              "mode": "isolated", "active_parsers": [ARM], "parsers": {ARM: rows},
              "generation_tape": {"mode": "replay", "sha256": "hash", "captured_calls": 2, "parser_runs": runs}}
    def inspect():
        return validated_rows(report, ids, "hash", None)
    assert list(inspect()) == ids
    rows[1]["role_registry_sha256"] = "wrong"
    with pytest.raises(ValueError, match="registry"):
        inspect()
    rows[1]["role_registry_sha256"] = None
    runs[0]["context_mismatches"] = 1
    with pytest.raises(ValueError, match="drift"):
        inspect()
    runs.pop(0)
    with pytest.raises(ValueError, match="Incomplete"):
        inspect()


def test_only_additive_registry_comparisons():
    data = {"version": 1, "entries": [{"predicate": "HeldBy", "arity": 1,
             "roles": [{"name": "Holder", "definition": "Current holder"}], "limits": "Asserted holder"}]}
    before = RoleRegistry.model_validate(data)
    candidate_data = deepcopy(data)
    candidate_data["entries"].append({**data["entries"][0], "predicate": "PossessedBy"})
    candidate = RoleRegistry.model_validate(candidate_data)
    assert registry_delta(candidate, before, "p") == {("PossessedBy", 1)}
    with pytest.raises(ValueError, match="removes or redefines"):
        registry_delta(before, candidate, "q")


def test_frozen_replay_does_not_inherit_service_model_configuration(tmp_path, monkeypatch):
    from scripts.check_senf_expansion_stress25 import replay_environment
    monkeypatch.delenv("QDRANT_URL", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("QDRANT_URL=http://store:6333\nLANGEXTRACT_MODEL_URL=\n")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://provider.invalid")
    env = replay_environment("tape-model")
    assert env["QDRANT_URL"] == "http://store:6333"
    assert env["OPENAI_MODEL"] == "tape-model" and env["OPENAI_API_KEY"] == "offline"
    assert env["SENF_ROLE_EXPANSION_ENABLED"] == "false"
    assert env["PLNRAG_BENCHMARK_IGNORE_DOTENV"] == "1"
    assert "LANGEXTRACT_MODEL_URL" not in env and "OPENAI_BASE_URL" not in env
