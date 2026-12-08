"""Project positively asserted comparisons of explicitly adjusted statistics onto typed owners."""
import re

from core.statement_validation import parse_expression


# Read only the explicit modifier on a statistic. A bare statistic gives no
# adjustment, and similar estimates do not imply identical adjustment sets.
STATISTICS = {"odd_ratio": "odds ratio", "odds_ratio": "odds ratio",
              "hazard_ratio": "hazard ratio", "risk_ratio": "risk ratio"}
SYMBOL = re.compile(r"[a-z][a-z0-9_]*\Z")


def comparison(atom):
    expr = parse_expression(atom)
    if len(expr) != 4 or not isinstance(expr[2], list):
        return None
    body = expr[2]
    if len(body) < 4 or body[0] != "SimilarAcross":
        return None
    if not all(isinstance(symbol, str) and SYMBOL.fullmatch(symbol) for symbol in body[1:]):
        return None
    stat, *owners = body[1:]
    modifier, sep, measure = stat.partition("_adjusted_")
    if not modifier or not sep or measure not in STATISTICS or len(set(owners)) != len(owners):
        return None
    return expr[1], body, modifier, STATISTICS[measure]


def project_comparisons(atoms, premises, admit, chainer, rule, prove):
    """Both the comparison membership and the model type are PeTTa premises."""
    typed = {}
    for p in premises:
        h, *args = p["body"]
        if h == "IsA" and len(args) == 2 and all(isinstance(v, str) for v in args):
            if args[1] == "model" or args[1].endswith("_model"):
                if not p["quantifier"]:
                    typed.setdefault(args[0], []).append((args[1], p["atom"]))
    emitted_rules = set()
    for atom in atoms:
        parsed = comparison(atom)
        if not parsed:
            continue
        sid, body, modifier, measure = parsed
        if not admit(atom, sid, body):
            continue
        _, stat, *owners = body
        kinds = {kind for owner in owners for kind, _ in typed.get(owner, ())}
        if not kinds:
            continue
        chainer.add_atom(atom)
        premises.append(dict(atom=atom, body=body, quantifier=None, frame=None,
                             admission="positive adjusted statistic comparison"))
        for position, owner in enumerate(owners):
            variables = [f"$m{i}" for i in range(len(owners))]
            var = variables[position]
            head = f"ReportsAdjustedStatistic {stat} "
            for kind in sorted(kinds):
                name = f"compare_{stat}_{len(owners)}_{position}_{kind}"
                if name not in emitted_rules:
                    before = f"(SimilarAcross {stat} {' '.join(variables)}) (IsA {var} {kind})"
                    rule(name, before, f"({head}{var})")
                    emitted_rules.add(name)
            for _, type_atom in typed.get(owner, ()):
                label = owner.replace("_", " ")
                article = "an" if modifier[0] in "aeiou" else "a"
                sentence = f"{label[0].upper()}{label[1:]} reported {article} {modifier.replace('_', ' ')}-adjusted {measure}."
                prove(f"({head}{owner})", "derived", sentence, [atom, type_atom])
