from core.senf.analysis_ownership import add_assignments, assignments, frame_assignment
from core.senf.extractor import SENFExtractor
from core.senf.types import senf_to_payload


def test_scope_is_document_local_and_survives_frame_roundtrip():
    text = "Model 1 was adjusted for age. Model 2 was adjusted for age and baseline pressure."
    atoms = []
    add_assignments(text, text, atoms)
    other = []
    add_assignments(text, "Another paper. " + text, other)
    assert len(atoms) == 3 and set(atoms).isdisjoint(other)
    record = senf_to_payload(SENFExtractor().extract("s1", text, atoms))
    observed = {}
    for f in record["frames"]:
        key, owner, cov = frame_assignment(f, record)
        a, b = f["frame_span"].values()
        observed[owner,cov] = (key, text[a:b])
    assert ("model_1","baseline_pressure") not in observed
    assert observed["model_2","age"] == observed["model_2","baseline_pressure"]
    assert observed["model_2","age"][1] == "Model 2 was adjusted for age and baseline pressure."


def test_broad_class_stays_broad_and_unasserted_adjustment_is_skipped():
    text = "We adjusted for potential confounders. Baseline differences included age and sex."
    assert [(a.owner,a.covariate) for a in assignments(text)] == [("this_study","potential_confounders")]
    assert not list(assignments("We asked whether model 2 was adjusted for age."))
    assert not list(assignments("Model 1 was adjusted for age but model 2 was not."))


def test_semicolon_in_confidence_interval_does_not_change_owner():
    text = ("Red and Blue were associated with a 30% (HR 1.3; P = .03) increase in "
            "age- and sex-adjusted mortality risk compared with Green.")
    pairs = [(a.owner,a.covariate) for a in assignments(text)]
    assert pairs == [("mortality_risk_analysis_comparing_red_and_blue_with_green", c) for c in ("age","sex")]


def test_numbered_models_with_further_adjustment_and_trailing_statistics():
    found = lambda t: [(a.owner, a.covariate) for a in assignments(t)]
    assert found("Model 1 was adjusted for age; model 2 was further adjusted for smoking.") == [
        ("model_1", "age"), ("model_2", "smoking")]
    assert found("Model 3 additionally adjusted for BMI (n = 200).") == [("model_3", "bmi")]
    assert found("Models were adjusted for age and sex.") == []
