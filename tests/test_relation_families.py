import pytest

from config import get_settings
from core.senf.extractor import SENFExtractor
from core.senf.identity import resolve_identity
from core.senf.relation_families import same_family, signature
from core.senf.weave import build_weaves, licenses_projection


@pytest.mark.parametrize("query,source", [
    ("LinkedTo", "AssociatedWith"),
    ("CorrelatesWith", "AssociatedWith"),
    ("Reduces", "Lowers"),
    ("ReducesHbA1c", "LowersHbA1c"),
    ("Improves", "Enhances"),
    ("Causes", "Induces"),
    ("Predicts", "Forecasts"),
    ("PredictorOf", "Predicts"),
    ("Inhibits", "Suppresses"),
    ("IncreasesRisk", "RaisesRisk"),
])
def test_family_members_match(query, source):
    assert same_family(query, source)


@pytest.mark.parametrize("query,source", [
    ("Reduces", "Increases"),            # antonyms
    ("PredictsSeverity", "AssociatedWith"),
    ("ReducesHbA1c", "LowersWeight"),     # different residual content
    ("Treats", "TreatedBy"),             # voice reverses direction
    ("MayImprove", "Improves"),          # a hedge is not the asserted relation
    ("ReflectsMoreLight", "Indicates"),
    ("Connects", "AssociatedWith"),
])
def test_non_members_do_not_match(query, source):
    assert not same_family(query, source)


def test_scoped_source_drops_trailing_population_marker():
    assert same_family("Lowers", "ReducesIn", extra_scope=True)
    assert not same_family("Lowers", "ReducesIn")


def test_unknown_relation_has_no_signature():
    assert signature("GreatestDaylight") == ()


@pytest.fixture
def families(monkeypatch):
    monkeypatch.setattr(get_settings(), "senf_relation_families", True)


def _weave(question, query_atom, source_text, source_atoms):
    x = SENFExtractor()
    source = x.extract("src", source_text, source_atoms)
    query = x.extract("q", question, [query_atom])
    graph = resolve_identity([source, query], threshold=0.5)
    return build_weaves(query, [source], k=3, identity_graph=graph)


def test_weave_binds_variable_across_a_family(families):
    weaves = _weave(
        "Which marker is linked to severe COVID-19?",
        "(: $prf (LinkedTo $marker severe_covid_19) $tv)",
        "CRP is associated with severe COVID-19.",
        ["(: f (AssociatedWith crp severe_covid_19) (STV 1.0 1.0))"],
    )
    aligned = [w for w in weaves if w.aligned]
    assert aligned and aligned[0].pairs[0].bindings == (("$marker", "crp"),)
    assert licenses_projection("LinkedTo", "AssociatedWith")


def test_weave_refuses_antonym(families):
    weaves = _weave(
        "Which drug increases HbA1c?",
        "(: $prf (Increases $drug hba1c) $tv)",
        "Metformin reduces HbA1c.",
        ["(: f (Reduces metformin hba1c) (STV 1.0 1.0))"],
    )
    assert not any(w.aligned for w in weaves)


def test_families_off_keeps_previous_behaviour():
    weaves = _weave(
        "Which marker is linked to severe COVID-19?",
        "(: $prf (LinkedTo $marker severe_covid_19) $tv)",
        "CRP is associated with severe COVID-19.",
        ["(: f (AssociatedWith crp severe_covid_19) (STV 1.0 1.0))"],
    )
    assert not any(w.aligned for w in weaves)
    assert not licenses_projection("LinkedTo", "AssociatedWith")
