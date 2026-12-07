from core.answer_binding import answering_proofs


def test_fallback_must_ground_original_slots_and_constraints():
    q = "(: $p (Gave ada bat $who) $tv)"
    p = "(: a (Gave ada compass kai) (STV 1 1))"
    bat = "(: b (Gave ada bat lee) (STV 1 1))"
    assert answering_proofs(q, "(: $p (Gave ada compass $who) $tv)", [p]) == []
    assert answering_proofs(q, q, [p, bat]) == [bat]
    assert not answering_proofs(q, q, ["(: x (Not (Gave ada bat lee)) (STV 1 1))"])


def test_scoped_projection_cannot_certify_unqualified_proposition():
    q = "(: $p (Reduces treatment $outcome) $tv)"
    candidate = "(: $p (ReducesIn treatment $outcome $pop) $tv)"
    proof = "(: a (ReducesIn treatment risk children) (STV 1 1))"
    mapping = dict(query_head="Reduces", source_head="ReducesIn", source_positions=[0, 1], source_arity=3)
    assert answering_proofs(q, candidate, [proof], [mapping]) == []


def test_a_variable_can_bind_a_ground_compound_with_repeated_occurrences():
    query = "(: $p (Compares $group $group) $tv)"
    good = "(: a (Compares (Group a b) (Group a b)) (STV 1 1))"
    wrong = "(: b (Compares (Group a b) (Group b a)) (STV 1 1))"
    open_term = "(: c (Compares (Group $x b) (Group $x b)) (STV 1 1))"
    assert answering_proofs(query, query, [good, wrong, open_term]) == [good]
