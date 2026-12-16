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


def test_competing_group_and_change_analyses_preserve_the_exposure():
    text = ("New-PH and Persistent-PH were associated with a 51% increase in age- and "
            "sex-adjusted mortality risk compared with No-PH. A 21% increase in mortality "
            "risk per 10 mm Hg increment increase in systolic PAP was observed from "
            "pre-KT to post-KT, adjusted for age, sex, and baseline sPAP.")
    group = "mortality_risk_analysis_comparing_new_ph_and_persistent_ph_with_no_ph"
    trajectory = "mortality_risk_analysis_per_10_mm_hg_increment_increase_in_systolic_pap_from_pre_kt_to_post_kt"
    assert pairs(text) == [(group, "age"), (group, "sex"), (trajectory, "age"),
                           (trajectory, "sex"), (trajectory, "baseline_s_pap")]


def test_adjustment_ends_at_outcome_verb_but_time_can_be_a_covariate():
    owner = "piecewise_cox_proportional_hazard_model"
    text = ("Piecewise Cox proportional hazards models adjusted for age, sex, and SOFA score "
            "assessed the association between BP parameters and 30-day and 1-year mortality.")
    assert pairs(text) == [(owner, "age"), (owner, "sex"), (owner, "sofa_score")]
    assert pairs(text.replace("SOFA score", "time since diagnosis"))[-1] == (owner, "time_since_diagnosis")


def test_a_lone_noun_does_not_borrow_the_next_head():
    found = pairs("Cox models were adjusted for age and body-mass index (model 1).")
    assert [c for _, c in found] == ["age", "body_mass_index"]
    found = pairs("The logistic model adjusted for sex and smoking status showed an effect.")
    assert [c for _, c in found] == ["sex", "smoking_status"]
    found = pairs("The Cox model adjusted for BMI and waist circumference.")
    assert [c for _, c in found] == ["bmi", "waist_circumference"]


def test_a_lone_adjective_still_shares_the_head_noun():
    found = pairs("The Cox model adjusted for maternal and paternal age.")
    assert [c for _, c in found] == ["maternal_age", "paternal_age"]
    found = pairs("The Cox model adjusted for clinical and demographic factors.")
    assert [c for _, c in found] == ["clinical_factor", "demographic_factor"]


def test_a_lone_modifier_takes_the_whole_shared_head():
    cases = {
        "free and total testosterone": ["free_testosterone", "total_testosterone"],
        "waist and hip circumference": ["waist_circumference", "hip_circumference"],
        "birth and current weight": ["birth_weight", "current_weight"],
        "systolic and diastolic blood pressure": ["systolic_blood_pressure", "diastolic_blood_pressure"],
        "hospital and surgeon volume": ["hospital_volume", "surgeon_volume"],
    }
    for phrase, expected in cases.items():
        found = pairs(f"The Cox model adjusted for {phrase}.")
        assert [c for _, c in found] == expected, phrase


def test_whether_hedges_only_its_own_clause():
    from core.senf.source_adapter import source_qualifications
    text = ("To determine whether changing paternity affects the risk of preeclampsia, "
            "a cohort study was conducted based on 140,147 women.")
    unit = unit_evidence(text)[0]
    assert source_qualifications(["study", "cohort_study"], unit, {})[0] is None
    assert source_qualifications(["changing_paternity", "preeclampsia"], unit, {})[0] == "possible"
    unit = unit_evidence("Studies evaluate whether digital tools improve glycemic control.")[0]
    assert source_qualifications(["digital_tool", "glycemic_control"], unit, {})[0] == "possible"


def test_a_questioned_adjustment_is_not_an_analysis():
    assert not adjustment_facts("Differences in study results were explained by whether individual "
                                "studies adjusted for potential confounders.")
    assert not adjustment_facts("We asked whether UI is associated with mortality and, if so, whether "
                                "adjustment for demographics, health, and functional status diminishes it.")


def test_adjustment_list_stops_at_a_result_verb_a_statistic_and_a_main_clause():
    found = pairs("Adjustment for health and functional status diminished the association of UI "
                  "and risk of death (mild to moderate UI, HR = 1.1).")
    assert [c for _, c in found] == ["health_status", "functional_status"]
    found = pairs("Vmax correlated with pressure, and insulin sensitivity adjusted for fat-free mass "
                  "(r = -0.55, P = 0.002), in the model.")
    assert [c for _, c in found] == ["fat_free_mass"]
    found = pairs("After being adjusted for potential confounders, consuming neither filtered nor "
                  "boiled water was independently associated with blastocystosis.")
    assert [c for _, c in found] == ["potential_confounder"]


def test_possible_confounders_name_a_class_and_do_not_hedge():
    from core.senf.source_adapter import source_qualifications
    text = "The SMRs were adjusted for age, gender, and other possible confounders in a Cox model."
    unit = unit_evidence(text)[0]
    assert unit.hedge is None
    assert source_qualifications(["cox_model", "age"], unit, {})[0] is None
    assert unit_evidence("This possibly reflects selection, and other factors.")[0].hedge == "possibly"
    assert unit_evidence("Potential confounders may explain this.")[0].hedge == "may"
