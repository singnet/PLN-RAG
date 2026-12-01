"""Development expectations only. The ingest/readout code never loads this module."""
from trace import capture, read, T
from core.senf.adjustment_evidence import sentences


def rows(result, key="records"):
    return [r for b in result["batches"] for r in (b["readout"] or {}).get(key, [])]


def verify(result, docs, new_capture, replay):
    family = rows(result["41322081"])
    assert len(family) == 3
    assert {r["owner"] for r in family} == {"generalized_logistic_regression_model"}
    assert all(set(r["members"]) == {"centered_interaction_term_model", "uncentered_interaction_term_model"}
               for r in family)
    assert not rows(result["41032231"])
    new_family = rows(result["41032231_opt_in"])
    assert len(new_family) == 4
    assert {r["owner"] for r in new_family} == {"poisson_and_linear_regression_model"}
    assert all(set(r["members"]) == {"poisson_regression_model", "linear_regression_model"} for r in new_family)

    heart = {r["estimate"]: r for r in rows(result["38860394"])}
    assert set(heart) == {"1.89", "1.90", "1.68", "1.71"}
    for point in ("1.89", "1.90"):
        assert heart[point]["endpoint"] == "symptomatic_hf"
    for point in ("1.68", "1.71"):
        assert heart[point]["endpoint"] == "heart_failure_cardiovascular_death"
    for point in ("1.90", "1.71"):
        assert set(heart[point]["parsed_region"]["direct_covariates"]) == {"aortic_stenosis", "severe_coronary_artery_disease"}
        assert heart[point]["owner"] == "hf_risk_factor_adjusted_model"
    for point in ("1.89", "1.68"):
        assert heart[point]["parsed_region"]["direct_covariates"] == ["prior_myocardial_infarction"]
        assert heart[point]["owner"] == "further_adjusted_model"

    mortality = {r["estimate"]:r for r in rows(result["38697627"])}
    assert set(mortality) == {"0.93", "1.20"}
    assert all(r["endpoint"] == "all_cause_mortality" for r in mortality.values())
    assert mortality["1.20"]["owner"] == "ncd_adjusted_model"
    assert mortality["1.20"]["parsed_region"]["direct_covariates"] == ["history_of_non_communicable_disease"]
    assert mortality["0.93"]["owner"] == "self_perceived_health_adjusted_model"
    assert mortality["0.93"]["parsed_region"]["adjustment_words"] == "mental and physical self-perceived health factors"

    # Remove only source evidence. Keep every accepted atom, stored batch text
    # and frame identical. Replay these controls through the same storage path.
    checks = {}
    for p, cue, target in [
            ("41322081", "models using uncentered versus centered", "family_adjustment"),
            ("41032231", "using Poisson and linear regression models", "family_adjustment"),
            ("38860394", "HR], 1.90", "stage_estimate"),
            ("38697627", "HR] 1.30", "stage_estimate")]:
        original = docs[p]
        quote, = [s for s in sentences(original) if cue in s]
        path = new_capture if p == "41032231" else capture(p)/"ingest.json"
        audited = replay(original.replace(quote, ""), path)
        assert not [r for r in rows(audited) if r["type"] == target], p
        unbound = rows(audited, "unresolved")
        assert unbound and all(r["parsed_region"]["status"] == "missing" for r in unbound)
        checks[p] = {"removed_evidence": quote, "missing_bindings": len(unbound),
                     "supported_bindings": 0, "kind": "constructed evidence-deletion control"}
    # Component ablation. The old selector excerpts are verbatim but sometimes
    # discontiguous. A blank line delimits them in this restricted source view.
    # Only counts are reported. Canonical offsets always come from the full document.
    for p in checks:
        clips = read(T/"evidence.json")[p]
        path = new_capture if p == "41032231" else capture(p)/"ingest.json"
        # For adjacent-sentence evidence, keep discontiguous source clips apart:
        # the separator forms its own unit and cannot supply an antecedent.
        result = replay("\n[unselected source]\n".join(clips), path)
        checks[p]["old_selector_supported"] = len(rows(result))
        checks[p]["old_selector_missing"] = len(rows(result, "unresolved"))
    return checks
