"""Check the returned conclusion against both the attempted and the original form."""
from core.statement_validation import parse_expression


def _statement(text):
    try:
        node = parse_expression(str(text))
    except ValueError:
        return None
    return node if isinstance(node, list) and len(node) == 4 and node[0] == ":" else None


def _ground(value):
    if isinstance(value, list):
        return bool(value) and all(_ground(part) for part in value)
    return isinstance(value, str) and not value.startswith(("$", "?"))


def _matches(pattern, value, bindings):
    if isinstance(pattern, str) and pattern.startswith(("$", "?")):
        return _ground(value) and bindings.setdefault(pattern, value) == value
    if isinstance(value, list):
        return (isinstance(pattern, list) and len(pattern) == len(value) and
                all(_matches(p, v, bindings) for p, v in zip(pattern, value)))
    if not isinstance(pattern, str) or value.startswith(("$", "?")):
        return False
    return pattern == value


def answering_proofs(original, candidate, proofs, mappings=()):
    requested, attempted = _statement(original), _statement(candidate)
    if not requested or not attempted:
        return []
    answers = []
    for proof in proofs:
        trace = _statement(proof)
        if not trace or not _matches(attempted[2], trace[2], {}):
            continue
        root = trace[2]
        if _matches(requested[2], root, {}):
            answers.append(proof)
            continue
        for mapping in mappings:
            # An additional population slot must not become an unqualified assertion.
            if (not isinstance(root, list) or not isinstance(requested[2], list)
                    or mapping["query_head"] != requested[2][0] or mapping["source_head"] != root[0]
                    or len(root) != len(requested[2]) or len(root) != mapping["source_arity"] + 1):
                continue
            positions = mapping["source_positions"]
            if sorted(positions) != list(range(len(root) - 1)):
                continue
            projected = [mapping["query_head"], *(root[i + 1] for i in positions)]
            if _matches(requested[2], projected, {}):
                answers.append(proof)
                break
    return answers
