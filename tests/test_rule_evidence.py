from core.rule_evidence import evidence_metadata, inspect_proofs

RULE = "(: tool_rule (Implication (Premises (IsA $x digital_tool)) (Conclusions (Improve $x glycemic_control))) (STV 0.6 0.7))"
FACT = "(: tool (IsA logbook digital_tool) (STV 1 1))"
PROOF = "(: (tool_rule tool) (Improve logbook glycemic_control) (STV 0.6 0.7))"


def test_rule_warrant_and_direct_fact_preference():
    for text, status in [("Digital tools may improve glycemic control.", "hedged"),
                         ("All digital tools improve glycemic control.", "explicit_generic"),
                         ("These tools were evaluated.", "unverified")]:
        entries = evidence_metadata([RULE, FACT], text)["proof_warrants"]
        assert entries[0]["status"] == status
        proofs, audit = inspect_proofs([PROOF], lambda _: entries)
        assert bool(proofs) == (status == "explicit_generic")
        assert audit[0]["admitted"] == bool(proofs)
        direct = "(: result (Improve logbook glycemic_control) (STV 1 1))"
        assert inspect_proofs([PROOF, direct], lambda _: entries)[0] == [direct]
    assert inspect_proofs([PROOF], lambda ids: [])[0] == []


def test_question_is_not_a_stated_universal_and_rule_warrants_survive_retrieval():
    from storage.vector_store import VectorStore
    from core.rule_evidence import provenance_ids
    source = "All digital tools improve glycemic control?"
    saved = evidence_metadata([RULE], source)
    assert saved["proof_warrants"][0]["status"] == "unverified"
    assert VectorStore._senf_record(saved)["proof_warrants"] == saved["proof_warrants"]
    assert provenance_ids(["rule", ["conjunction", "a", "b"]]) == {"rule", "a", "b"}
    assert provenance_ids(["rule", "conjunction"]) == {"rule", "conjunction"}
