import json
from pathlib import Path
import re

import pytest
from core.classification_scope import decide, project_bindings, phrase
from core.senf.source_adapter import sentence_spans

CASES = json.loads(
    (Path(__file__).parent / "fixtures/qualifier_scope/controls.json").read_text()
)


def fixture(document, text, atom, subject, prop, occurrence):
    matches = list(re.finditer(rf"\b{phrase(subject)}\b", text, re.I))
    match = matches[occurrence]
    lo, hi = next((a, b) for a, b in sentence_spans(text) if a <= match.start() < b)
    mention = dict(
        entity_id="e",
        mention_id="m",
        canonical_symbol=subject,
        surface=match[0],
        char_span=dict(start=match.start(), end=match.end()),
    )
    unit = dict(source_unit_id="u", text=text[lo:hi], char_span=dict(start=lo, end=hi))
    roles = [
        dict(position=0, name="Instance", filler=dict(entity_id="e", mention_id="m")),
        dict(position=1, name="Class", filler=dict(canonical_symbol=prop)),
    ]
    frame = dict(
        frame_id="f",
        clause_role="fact",
        polarity=True,
        modality=None,
        source_atom_id="test",
        predicate_head="IsA",
        context=dict(source_unit_id="u", branch_id="actual_root"),
        roles=roles,
    )
    return dict(
        document_id=document,
        nl=text,
        pln=[atom],
        senf=dict(
            entities=[dict(entity_id="e", canonical_symbol=subject)],
            mentions=[mention],
            frames=[frame],
            source_units=[unit],
            constraints=[],
        ),
    )


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_manifest(case):
    for i, (subject, prop, expected) in enumerate(case["claims"]):
        atom = f"(: test (IsA {subject} {prop}) (STV 1.0 1.0))"
        doc, text = case["name"], case["source"]
        records = [dict(document_id=doc, nl=text, pln=[atom])]
        metadata = []
        if "subject_occurrences" in case:
            rec = fixture(
                doc, text, atom, subject, prop, case["subject_occurrences"][i]
            )
            metadata = project_bindings(doc, [rec])
        result = decide(doc, atom, records, metadata)
        assert result["verdict"] == expected, result
        assert result["original_tv"] == ["STV", "1.0", "1.0"]
        if doc == "negated":
            assert (
                result["occurrences"][0]["readings"][0]["source_strength"] == "negated"
            )


def test_document_and_stale_offsets():
    atom = "(: test (IsA x sensor) (STV 1 1))"
    rec = fixture("alpha", "X is a sensor.", atom, "x", "sensor", 0)
    metadata = project_bindings("alpha", [rec])
    assert decide("beta", atom, [rec], metadata)["verdict"] == "abstain"
    metadata[0]["roles"][0]["mention"]["char_span"]["end"] += 1
    assert decide("alpha", atom, [rec], metadata)["verdict"] == "abstain"


def test_unrelated_typed_membership_uses_incumbent_admission():
    # The modifier belongs to the visitors, not to an unrelated reduction model.
    atom = "(: method (IsA reduction_model analytic_method) (STV 0.8 0.7))"
    text = "A reduction model evaluated visitors with mostly digital passes."
    decision = decide("demo", atom, [{"nl": text, "pln": [atom]}])
    assert decision["verdict"] == "defer"
    assert decision["reason"] == "outside attachment grammar; apply incumbent selector"


def test_missing_source_does_not_defer():
    atom = "(: missing (IsA tool sensor) (STV 1 1))"
    assert decide("demo", atom, [{"nl": "", "pln": [atom]}])["verdict"] == "abstain"


@pytest.mark.parametrize(
    "text",
    [
        "X is a sensor manufacturer.",
        "X is a sensor?",
        "X, a validated sensor prototype, failed.",
    ],
)
def test_prefix_and_question_are_not_type_definitions(text):
    atom = "(: test (IsA x sensor) (STV 1 1))"
    assert decide("doc", atom, [dict(nl=text, pln=[atom])])["verdict"] == "abstain"


def test_past_observation_and_modal_negation():
    atom = "(: test (IsA device sensor) (STV 1 1))"
    for text, strength in [
        ("The devices were sensors.", "observation"),
        ("A device might not be a sensor.", "tentative negation"),
    ]:
        result = decide("demo", atom, [dict(nl=text, pln=[atom])])
        assert result["verdict"] == "withhold"
        assert result["occurrences"][0]["readings"][0]["source_strength"] == strength


def test_conflicting_stored_modality_is_not_erased():
    atom = "(: test (IsA x sensor) (STV 1 1))"
    record = fixture("demo", "X is a sensor.", atom, "x", "sensor", 0)
    record["senf"]["frames"][0]["modality"] = "possible"
    assert (
        decide("demo", atom, [record], project_bindings("demo", [record]))["verdict"]
        == "abstain"
    )


def test_erase_counted_category_retaining_cohort_observation():
    case = next(c for c in CASES if c["name"] == "methods")
    text = case["source"].split(". ", 1)[1]
    for subject, prop, expected in case["claims"]:
        atom = f"(: test (IsA {subject} {prop}) (STV 1 1))"
        record = fixture("edited", text, atom, subject, prop, 0)
        d = decide("edited", atom, [record], project_bindings("edited", [record]))
        assert d["verdict"] == ("abstain" if expected == "admit" else "withhold")


def test_disease_domain_restricts_finite_predication():
    atom = "(: test (IsA x marker) (STV 1 1))"
    d = decide("demo", atom, [dict(nl="X is a marker in liver disease.", pln=[atom])])
    assert d["verdict"] == "withhold"
