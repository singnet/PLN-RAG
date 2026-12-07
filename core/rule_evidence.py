"""Conservative source warrants for rules introduced by NL-to-PLN ingestion."""
import re

from core.statement_validation import parse_expression
from core.symbol_normalization import singularize


def words(text):
    return [singularize(w.lower()) for w in re.findall(r"[A-Za-z0-9]+", text.replace("_", " "))]


def rule_warrant(rule, source):
    """License only a simple explicitly universal class-to-relation statement."""
    unknown = dict(status="unverified", modality="unknown", genericity="unknown", passage=None)
    if len(rule) != 3 or any(not isinstance(x, list) or len(x) != 2 for x in rule[1:]):
        return unknown
    premise, conclusion = rule[1][1], rule[2][1]
    if not (isinstance(premise, list) and isinstance(conclusion, list)
            and len(premise) == len(conclusion) == 3
            and all(isinstance(x, str) for x in [*premise, *conclusion])
            and premise[0] == "IsA" and premise[1].startswith(("$", "?"))
            and premise[1] == conclusion[1] and not conclusion[2].startswith(("$", "?"))):
        return unknown
    subject, verb, obj = words(premise[2]), words(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", conclusion[0])), words(conclusion[2])
    if not subject or not verb or not obj:
        return unknown
    explicit = []
    for match in re.finditer(r"[^.!?;\n]+(?:[.!?;]|$)", source):
        passage = match.group().strip()
        tokens = words(passage)
        if not tokens or passage.endswith("?"):
            continue
        body = " " + " ".join(tokens) + " "
        # Scope is local to this candidate sentence. More complex syntax
        # remains unverified, even if it shares several words with the rule.
        if all(" " + " ".join(part) + " " in body for part in (subject, verb, obj)):
            hedge = re.search(r"\b(can|could|may|might|suggests?|possibly|potentially)\b", passage, re.I)
            if hedge:
                return dict(status="hedged", modality="possible", genericity="unestablished",
                            cue=hedge[0], passage=passage)
        if tokens[0] in ("all", "each", "every") and tokens[1:] == subject + verb + obj:
            explicit.append(passage)
    return (dict(status="explicit_generic", modality="asserted", genericity="universal",
                 passage=explicit[0]) if explicit else unknown)


def evidence_metadata(atoms, text):
    entries = []
    for atom in atoms:
        _, name, body, _ = parse_expression(atom)
        is_rule = isinstance(body, list) and body[0] == "Implication"
        warrant = rule_warrant(body, text) if is_rule else dict(status="fact")
        entries.append(dict(id=name, atom=atom, **warrant))
    return dict(proof_atom_ids=[e['id'] for e in entries], proof_warrants=entries)


def provenance_ids(tree):
    if isinstance(tree, str):
        return {tree}
    # These are proof constructors in head position. A leaf with the
    # same spelling still needs its own provenance.
    if tree and isinstance(tree[0], str) and tree[0] in {
        "merge/revision", "conjunction", "disjunction", "negated"
    }:
        tree = tree[1:]
    return set().union(*(provenance_ids(node) for node in tree)) if tree else set()


def inspect_proofs(proofs, lookup):
    """Return direct proofs first. Unknown or hedged derivations remain in the audit."""
    direct, derived, log = [], [], []
    for proof in proofs:
        node = parse_expression(str(proof))
        if isinstance(node[1], str):
            direct.append(proof)
            continue
        ids = provenance_ids(node[1])
        records = lookup(sorted(ids))
        reasons = []
        for name in sorted(ids):
            matches = {e['atom']: e for e in records if e['id'] == name}
            statuses = {e['status'] for e in records if e['id'] == name}
            if len(matches) != 1 or not statuses or not statuses <= {"fact", "explicit_generic"}:
                reasons.append(dict(id=name, statuses=sorted(statuses), evidence=[
                    e for e in records if e['id'] == name]))
        log.append(dict(proof=str(proof), admitted=bool(ids) and not reasons, issues=reasons))
        if ids and not reasons:
            derived.append(proof)
    return (direct or derived), log
