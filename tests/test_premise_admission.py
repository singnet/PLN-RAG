from types import SimpleNamespace

from parsers.canonical_pln_parser import CanonicalPLNParser


def test_premises_are_never_promoted_to_assertions(monkeypatch):
    parser = object.__new__(CanonicalPLNParser)
    rule = "(: rule (Implication (Premises (Reflects $object light) (AtLocation statue studio)) (Conclusions (Bright $object))) (STV 0.7 0.8))"
    asserted = "(: observation (Reflects mirror light) (STV 0.7 0.6))"
    monkeypatch.setattr(parser, "_generate", lambda *_: SimpleNamespace(statements=[rule, asserted], queries=[]))
    result = parser.parse_batch(["The object of discussion was a statue. A mirror reflects light."], [])
    assert result.statements == [rule, asserted]
