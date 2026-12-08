from types import SimpleNamespace

import pytest

from experiments.analysis_ownership.comparison import comparison, project_comparisons


def fact(body):
    return f"(: observation ({body}) (STV 0.9 0.8))"


@pytest.mark.parametrize("body", [
    "SimilarAcross odd_ratio red blue", "Not (SimilarAcross age_adjusted_odd_ratio red blue)",
    "SimilarAcross age_adjusted_odd_ratio red red", "SimilarAcross age_adjusted_odd_ratio red $model",
    "SimilarAcross age_adjusted_odd_ratio red", "Compared age_adjusted_odd_ratio red blue",
])
def test_only_explicit_positive_distinct_owner_comparisons(body):
    assert comparison(fact(body)) is None


def test_type_and_frame_both_required_and_rules_stable_on_owner_ablation():
    raw = fact("SimilarAcross weight_adjusted_hazard_ratio red blue")
    def replay(owners, frame_ok):
        rules, queries = [], []
        premises = [dict(atom=fact(f"IsA {v} prognostic_model"), body=["IsA", v, "prognostic_model"], quantifier=None)
                    for v in owners]
        project_comparisons([raw], premises, lambda *_: frame_ok, SimpleNamespace(add_atom=lambda *_: None),
                            lambda *args: rules.append(args), lambda *args: queries.append(args))
        return rules, queries
    full, both = replay(["red", "blue"], True)
    reduced, one = replay(["blue"], True)
    assert full == reduced
    assert [q[0] for q in both] == ["(ReportsAdjustedStatistic weight_adjusted_hazard_ratio red)",
                                    "(ReportsAdjustedStatistic weight_adjusted_hazard_ratio blue)"]
    assert one == [both[1]]
    assert "IsA $m1 prognostic_model" in reduced[1][1]
    assert replay(["red", "blue"], False) == ([], [])
