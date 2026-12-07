import pytest

from core.senf.extractor import extract_senf
from core.senf.weave import build_weaves


def align(query, source):
    q = extract_senf("q", "Which marker predicts disease?", [f"(: q {query} $tv)"])
    s = extract_senf("s", "CRP predicts disease.", [f"(: s {source} (STV 1 1))"])
    return next((w for w in build_weaves(q, [s]) if w.aligned), None)


def test_variable_binds_at_the_fact_occurrence():
    assert align("(PredictsSeverity crp disease)", "(PredictsSeverity crp disease)")
    result = align("(PredictsSeverity $biomarker disease)", "(PredictsSeverity crp disease)")
    assert result and result.pairs[0].bindings == (("$biomarker", "crp"),)
    assert result.pairs[0].source_frame_id == "s:f0"


@pytest.mark.parametrize("source", ["(PredictsSeverity crp other)", "(Not (PredictsSeverity crp disease))",
                                    "(May (PredictsSeverity crp disease))", "(PredictsSeverity $x disease)"])
def test_variable_never_manufactures_an_asserted_witness(source):
    result = align("(PredictsSeverity $biomarker disease)", source)
    assert not result or not result.pairs[0].bindings


def test_repeated_variable_requires_one_binding():
    assert not align("(Matches $x $x)", "(Matches crp disease)")
    assert align("(Matches $x $x)", "(Matches crp crp)").pairs[0].bindings == (("$x", "crp"),)


def test_lexical_predicate_and_scope_projection(monkeypatch):
    from config import get_settings
    monkeypatch.setattr(get_settings(), "senf_lexical_predicates", True)
    assert not align("(LinkedTo $marker disease)", "(AssociatedWith crp disease)")
    result = align("(Enciphers $marker message)", "(Encrypts crp message)")
    assert result and result.pairs[0].bindings == (("$marker", "crp"),)
    scoped = align("(Reduces therapy $outcome)", "(ReducesIn therapy symptoms children)")
    assert scoped and scoped.predicate_maps[0].source_positions == (0, 1)
    assert not align("(ReducesIn therapy symptoms children)", "(Reduces therapy symptoms)")
    assert not align("(Causes $marker disease)", "(AssociatedWith crp disease)")
    assert not align("(HasPart $x wheel)", "(PartOf wheel car)")


def test_named_roles_drive_slot_order_on_declared_relation():
    from dataclasses import replace
    from core.senf.weave import _role_pairs
    q = extract_senf("q", "", ["(: q (Enciphers x y) $tv)"]).frames[0]
    s = extract_senf("s", "", ["(: s (Encrypts y x) (STV 1 1))"]).frames[0]
    q.roles = [replace(r, name=name) for r, name in zip(q.roles, ("Marker", "Endpoint"))]
    s.roles = [replace(r, name=name) for r, name in zip(s.roles, ("Endpoint", "Marker"))]
    assert [(qr.position, sr.position) for qr, sr in _role_pairs(q, s)] == [(0, 1), (1, 0)]


def test_partial_sense_overlap_can_retrieve_but_cannot_license_projection(monkeypatch):
    from config import get_settings
    from core.senf.weave import licenses_projection
    monkeypatch.setattr(get_settings(), "senf_lexical_predicates", True)
    assert align("(Rescinds $who permit)", "(Revokes ada permit)")
    assert not licenses_projection("Rescinds", "Revokes")
    assert not align("(PaidBy $who firm)", "(Pays ada firm)")
    monkeypatch.setattr(get_settings(), "senf_lexical_predicates", False)
    assert not align("(Enciphers $who message)", "(Encrypts ada message)")
