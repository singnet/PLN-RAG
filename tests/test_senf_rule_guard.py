from types import SimpleNamespace

from core.service import PLNRAGService
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser

RULE_PROOF = ("(: (tool_rule logbook_is_tool) (Improve digital_diabetes_logbook glycemic_control) "
              "(STV 0.6 0.7))")
DIRECT = "(: trial_fact (Improve digital_diabetes_logbook glycemic_control) (STV 1.0 1.0))"


def _service(warrants):
    service = PLNRAGService.__new__(PLNRAGService)
    service._vector_store = SimpleNamespace(
        lookup_proof_warrants=lambda ids: [w for w in warrants if w["id"] in ids]
    )
    return service


def test_guard_drops_only_proofs_using_blocked_rules():
    log = []
    service = _service([{"id": "tool_rule", "status": "blocked", "cue": "can"},
                        {"id": "logbook_is_tool", "status": "fact"}])
    assert service._guard_hedged_generic_rules([RULE_PROOF, DIRECT], log) == [DIRECT]
    assert log[0]["rules"] == ["tool_rule"] and log[0]["cues"] == ["can"]


def test_guard_admits_rules_without_a_blocking_warrant():
    service = _service([{"id": "tool_rule", "status": "admitted"}])
    assert service._guard_hedged_generic_rules([RULE_PROOF], []) == [RULE_PROOF]
    assert _service([])._guard_hedged_generic_rules([RULE_PROOF], []) == [RULE_PROOF]


def test_parser_warrants_cover_every_accepted_atom():
    text = "Digital tools can help reduce the burden of self-management and may improve glycemic control."
    accepted = [
        "(: tool_rule (Implication (Premises (IsA $tool digital_tool)) "
        "(Conclusions (Improve $tool glycemic_control))) (STV 0.6 0.7))",
        "(: logbook_is_tool (IsA digital_diabetes_logbook digital_tool) (STV 1.0 1.0))",
    ]
    meta = CanonicalSENFPLNParser._proof_warrants(accepted, text)
    assert meta["proof_atom_ids"] == ["tool_rule", "logbook_is_tool"]
    statuses = {w["id"]: w["status"] for w in meta["proof_warrants"]}
    assert statuses == {"tool_rule": "blocked", "logbook_is_tool": "fact"}
