from core.senf.extractor import SENFExtractor
from core.senf.source_adapter import (
    abbreviations,
    adjustment_atoms,
    adjustment_facts,
    rule_warrant,
    unit_evidence,
)
from core.senf.types import senf_from_payload, senf_to_payload


GB = (
    "In the multivariable model adjusting for age, sex, extent of resection, radiotherapy, "
    "concomitant temozolomide (TMZ), and number of adjuvant TMZ cycles, Δ leu/PCT remained "
    "independently associated with worse OS (HR 1.62, 95% CI 1.04-2.52; p = 0.031)."
)
TETRA = (
    "In univariable Cox analysis, lower TETRA levels were associated with higher all-cause "
    "mortality (HR = 1.38 per 10 ng/mL decrease, 95% CI: 1.06-1.81, p = 0.045), but this "
    "association was not significant after adjustment for age and NT-proBNP (HR = 1.22)."
)


def pairs(text):
    return [(f.owner, f.covariate) for f in adjustment_facts(text)]


def test_adjustment_list_stops_at_main_clause_subject():
    found = pairs(GB)
    assert [c for _, c in found] == [
        "age", "sex", "extent_of_resection", "radiotherapy",
        "concomitant_temozolomide", "number_of_adjuvant_tmz_cycle",
    ]
    assert {o for o, _ in found} == {"multivariable_model"}


def test_adjusted_result_is_not_owned_by_the_univariable_analysis():
    assert pairs(TETRA) == [("adjusted_cox_analysis", "age"), ("adjusted_cox_analysis", "nt_pro_bnp")]


def test_shared_head_noun_and_slash_pairs_expand():
    text = ("Models were adjusted for demographic and health characteristics. "
            "A Cox analysis included adjustment for age, cancer stage/type, sex and BMI.")
    found = [c for _, c in pairs(text)]
    assert "demographic_characteristic" in found and "health_characteristic" in found
    assert "cancer_stage" in found and "cancer_type" in found


def test_owner_falls_back_to_a_preceding_analysis_sentence():
    text = ("Multivariable logistic regression analyses were used. After adjusting for "
            "socio-economic and health-related confounders, persons with hearing loss were more likely to use services.")
    assert pairs(text) == [
        ("multivariable_logistic_regression_analysis", "socio_economic_confounder"),
        ("multivariable_logistic_regression_analysis", "health_related_confounder"),
    ]


def test_adjustment_atoms_are_content_addressed():
    atoms = adjustment_atoms(TETRA)
    assert len(atoms) == len(set(atoms)) == 2
    assert all(a.startswith("(: srcadj_") and "(AdjustedFor adjusted_cox_analysis " in a for a in atoms)


def test_no_adjustment_language_yields_nothing():
    assert adjustment_facts("We enrolled 95 adults. Survival was longer in the treated group.") == []


def test_hedges_and_qualifiers_are_read_per_sentence():
    units = unit_evidence(
        "Patients with mostly advanced cancer were enrolled. Digital tools may improve control."
    )
    assert units[0].hedge is None and units[0].qualifiers == (("mostly", "advanced cancer were enrolled"),)
    assert units[1].hedge == "may"


def test_abbreviations_map_short_to_long_form():
    found = abbreviations("The Fried Frailty Phenotype (FFP) and Simple FRAIL Questionnaire (SFQ) were assessed.")
    assert found == {"ffp": "Fried Frailty Phenotype", "sfq": "Simple FRAIL Questionnaire"}


RULE = ("(: tool_rule (Implication (Premises (IsA $tool digital_tool)) "
        "(Conclusions (Improve $tool glycemic_control))) (STV 0.6 0.7))")


def test_generic_rule_anchored_to_a_hedge_is_blocked():
    text = "Digital tools can help reduce the burden of self-management and may improve glycemic control."
    warrant = rule_warrant(RULE, text)
    assert warrant["status"] == "blocked" and warrant["genericity"] == "generic"
    assert warrant["cue"] == "can"


def test_asserted_or_conditional_rules_are_admitted():
    assert rule_warrant(RULE, "Digital tools improve glycemic control in every trial.")["status"] == "admitted"
    conditional = ("(: biomarker_rule (Implication (Premises (Correlated $x severe_disease_risk)) "
                   "(Conclusions (AccurateBiomarkerFor $x covid_19))) (STV 0.8 0.9))")
    hedged = "Correlated indices may serve as accurate biomarkers for COVID-19 severe disease risk."
    assert rule_warrant(conditional, hedged)["status"] == "admitted"


def test_unanchored_generic_rule_is_admitted():
    assert rule_warrant(RULE, "The weather was mild.")["status"] == "admitted"


def _extract(text, atoms, adapter=True):
    return SENFExtractor(source_adapter=adapter).extract("s1", text, atoms)


def test_extractor_marks_hedged_frames_and_round_trips():
    text = "Tetranectin levels may reflect disease progression. Tetranectin is a glycoprotein."
    atoms = ["(: f1 (Reflects tetranectin disease_progression) (STV 1.0 1.0))",
             "(: f2 (IsA tetranectin glycoprotein) (STV 1.0 1.0))"]
    senf = _extract(text, atoms)
    by_head = {f.predicate_head: f for f in senf.frames}
    assert by_head["Reflects"].modality == "possible"
    assert by_head["IsA"].modality is None
    restored = senf_from_payload(senf_to_payload(senf))
    assert restored is not None and restored.constraints == senf.constraints


def test_extractor_records_population_quantifier_and_round_trips():
    text = "Hospitalized patients with mostly advanced cancer were assessed."
    atoms = ["(: f1 (IsA hospitalized_patient advanced_cancer_patient) (STV 1.0 1.0))"]
    senf = _extract(text, atoms)
    assert [(c.kind, c.value) for c in senf.constraints] == [("quantifier", "mostly")]
    restored = senf_from_payload(senf_to_payload(senf))
    assert restored is not None and restored.constraints == senf.constraints


def test_adapter_off_reproduces_previous_extraction():
    text = "Tetranectin levels may reflect disease progression."
    atoms = ["(: f1 (Reflects tetranectin disease_progression) (STV 1.0 1.0))"]
    assert senf_to_payload(_extract(text, atoms, adapter=False)) == senf_to_payload(
        SENFExtractor().extract("s1", text, atoms)
    )
    assert _extract(text, atoms, adapter=False).frames[0].modality is None


def test_quantifier_outside_vocabulary_is_rejected():
    text = "Hospitalized patients with mostly advanced cancer were assessed."
    atoms = ["(: f1 (IsA hospitalized_patient advanced_cancer_patient) (STV 1.0 1.0))"]
    payload = senf_to_payload(_extract(text, atoms))
    payload["constraints"][0]["value"] = "always"
    assert senf_from_payload(payload) is None


def test_hedge_already_in_a_filler_does_not_mark_the_frame():
    text = "Tetranectin as a potential biomarker in heart failure."
    senf = _extract(text, ["(: f1 (IsA tetranectin potential_biomarker) (STV 1.0 1.0))"])
    assert senf.frames[0].modality is None
