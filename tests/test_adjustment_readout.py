"""Source-only counterexamples for the saved adjustment readout."""
from core.senf.adjustment_evidence import family_evidence, region, stage_evidence
from core.senf.adjustment_readout import adjustment_readout
from core.senf.extractor import extract_senf
from core.senf.types import senf_to_payload

FIRST = ("In models adjusted for age, individuals were at higher risk for symptomatic HF "
         "(hazard ratio [HR], 1.90) or the composite of HF/cardiovascular death (HR, 1.71).")
NEXT = "These results remained significant after further adjustment of the model to include smoking (HF: HR, 1.89)."
MORT = ("Those who avoided health care had an increased adjusted risk of all-cause mortality "
        "(hazard ratio [HR] 1.30), which remained nearly identical after adjustment for disease "
        "(HR 1.20, 95% CI = 0.93 to 1.54).")
HEALTH = "However, this association attenuated after additional adjustment for age (HR 0.93, 95% CI = 0.71 to 1.20)."
FAMILY = "Associations were examined using Poisson and linear regression models adjusted for age."
OWNER = "poisson_and_linear_regression_model"
MEMBERS = ["poisson_regression_model", "linear_regression_model"]


def payload(document, terms):
    atoms = [f"(: a{i} {term} (STV 1.0 1.0))" for i, term in enumerate(terms)]
    return senf_to_payload(extract_senf("doc:s1", document, atoms))


def test_family_requires_collective_and_member_evidence():
    terms = [f"(AdjustedFor {OWNER} age)", *(f"(ModelFamilyMember {OWNER} {m})" for m in MEMBERS)]
    source = payload(FAMILY, terms)
    record, = adjustment_readout(source, FAMILY)["records"]
    assert record["members"] == sorted(MEMBERS)
    assert record["owner"] == OWNER
    assert record["parsed_region"]["owner_words"] == "Poisson and linear regression models"
    assert {s["atom"] for s in record["sources"]} == set(source["source_atoms"])
    assert family_evidence(FAMILY, MEMBERS[0], MEMBERS, "age")["status"] == "missing"
    separate = payload(FAMILY, [f"(AdjustedFor {member} age)" for member in MEMBERS])
    assert adjustment_readout(separate, FAMILY) is None


def test_family_does_not_attach_other_analysis_or_infer_negated_adjustment():
    for clause in ("but the sensitivity model was", "were not"):
        doc = FAMILY.replace("models adjusted", f"models {clause} adjusted")
        assert family_evidence(doc, OWNER, MEMBERS, "age")["status"] == "missing"


def test_stages_require_matching_direct_covariate_endpoint_and_anchor():
    doc = FIRST + "\n" + NEXT
    first = stage_evidence(doc, "symptomatic_hf", "1.90", ["age"])
    later = stage_evidence(doc, "symptomatic_hf", "1.89", ["age", "smoking"])
    assert first["direct_covariates"] == ["age"]
    assert later["direct_covariates"] == ["smoking"]
    assert [doc[s["start"]:s["end"]] for s in later["spans"]] == [FIRST, NEXT]
    for point, covs in [("1.90", ["age", "smoking"]), ("1.89", ["age"]), ("1.71", ["age"])]:
        assert stage_evidence(doc, "symptomatic_hf", point, covs)["status"] == "missing"
    assert stage_evidence(NEXT, "symptomatic_hf", "1.89", ["smoking"])["status"] == "missing"


def test_nested_hr_joins_by_model_and_frame_identity_and_ignores_ci_bounds():
    doc = MORT + " " + HEALTH
    terms = ["(HazardRatio (Association avoidance all_cause_mortality) ncd_model (PointMass 1.20))",
             "(AdjustedFor ncd_model disease)",
             "(HazardRatio (Association avoidance all_cause_mortality) health_model (PointMass 0.93))",
             "(AdjustedFor health_model age)"]
    source = payload(doc, terms)
    rows = adjustment_readout(source, doc)["records"]
    assert {(r["owner"], r["estimate"], tuple(r["parsed_region"]["direct_covariates"])) for r in rows} == {
        ("ncd_model", "1.20", ("disease",)), ("health_model", "0.93", ("age",))}
    assert stage_evidence(MORT, "all_cause_mortality", "0.93", ["disease"])["status"] == "missing"
    assert stage_evidence(HEALTH, "all_cause_mortality", "0.93", ["age"])["status"] == "missing"
    frames = [f for f in source["frames"] if f["predicate_head"] == "HazardRatio"]
    frames[0]["roles"][0]["filler"] = frames[1]["roles"][0]["filler"]
    assert [r["owner"] for r in adjustment_readout(source, doc)["records"]] == ["health_model"]


def test_ambiguous_spans_do_not_resolve_to_first_occurrence():
    assert family_evidence(FAMILY + " " + FAMILY, OWNER, MEMBERS, "age")["status"] == "ambiguous"
    assert region("x y x", ["x"]) == {"status": "ambiguous", "spans": []}
    assert region("x y", ["z"]) == {"status": "missing", "spans": []}
    assert region("x y", ["y", "x"])["status"] == "ambiguous"


def test_collective_generation_hint_is_opt_in_and_ingest_only(monkeypatch):
    from config import get_settings
    from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
    parser = object.__new__(CanonicalSENFPLNParser)

    def hinted(text, query=False):
        _, hints = parser._build_parser_inputs_batch([text], [], query, [])
        return any("ModelFamilyMember" in h for h in hints)

    monkeypatch.setattr(get_settings(), "senf_collective_model_hints", False)
    assert not hinted(FAMILY)
    monkeypatch.setattr(get_settings(), "senf_collective_model_hints", True)
    assert hinted(FAMILY)
    assert not hinted(FAMILY, query=True)
    assert not hinted("The regression was adjusted for age.")
