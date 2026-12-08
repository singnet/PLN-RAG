"""Source-warranted adjustment ownership. No completion across sentences or models."""
from dataclasses import dataclass, replace
from hashlib import sha256
import re

from core.senf.source_adapter import COMPOUND_ADJUSTMENT, INCREMENT_RESULT, sentence_spans
from core.senf.types import EntityRef, Role, SourceSpan

HEAD = "AnalysisAdjustment"
ROLES = ("AnalysisID", "ReportingAnalysis", "Covariate")
_DIRECT = re.compile(
    r"^(?:(?:methods|results):\s*)?(?:the )?"
    r"(?P<owner>model\s+[\divx]+|(?:linear|logistic|cox|poisson) regression model|we|this study)"
    r"\s+(?:(?:was|is)\s+)?(?:(?:additionally|further|also)\s+)?adjusted for\s+(?P<items>.+?)\.?$", re.I)
# A trailing statistic or sample size is not a covariate.
_STATISTIC = re.compile(r"\s*\([^()]*[=<>%][^()]*\)")
_ITEM = re.compile(r"[A-Za-z][\w-]*(?: [A-Za-z][\w-]*){0,4}$")
_CLAUSE = re.compile(r"\b(that|which|who|was|were|and then|but|while|whereas|found|showed|had|"
                     r"reported|risk of|compared|observed|whether|did|might|may|could|not)\b", re.I)


def _digest(s):
    return sha256(s.encode()).hexdigest()[:24]


def _symbol(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


@dataclass(frozen=True)
class Assignment:
    owner: str
    covariate: str
    start: int
    end: int
    quote: str

    def identifier(self, key):
        return "own_" + _digest("|".join((key, self.owner, self.covariate, self.quote)))

    def atom(self, document_key):
        key = f"analysis_{document_key}_{_digest(self.owner)}"
        return f"(: {self.identifier(key)} ({HEAD} {key} {self.owner} {self.covariate}) (STV 1 1))"


def _items(s):
    s = _STATISTIC.sub("", s)
    if _CLAUSE.search(s):
        return []
    items = re.split(r",\s*(?:and\s+)?|\s+and\s+", s.strip().rstrip("."), flags=re.I)
    return [_symbol(x) for x in items] if all(_ITEM.fullmatch(x) for x in items) else []


def _clauses(sentence):
    # Confidence intervals and p-values often contain semicolons inside parentheses.
    start = depth = 0
    for pos, char in enumerate(sentence):
        if char == "(":
            depth += 1
        elif char == ")" and depth:
            depth -= 1
        elif char == ";" and depth == 0:
            yield start, sentence[start:pos]
            start = pos + 1
    yield start, sentence[start:]


def assignments(text):
    for start, end in sentence_spans(text):
        sentence = text[start:end]
        # A second estimate after a semicolon is a separate assertion.
        for left, clause in _clauses(sentence):
            value = clause.strip()
            if not value or re.search(r"\b(?:if|whether|may|might|not|would|could|hypothesized)\b|\?", value, re.I):
                continue
            offset = start + left + len(clause) - len(clause.lstrip())
            owner, members = "", []
            direct = _DIRECT.fullmatch(value)
            compound = COMPOUND_ADJUSTMENT.search(value)
            if direct:
                owner = direct["owner"].lower()
                if owner in ("we", "this study"):
                    owner = "this study"
                members = _items(direct["items"])
            elif compound:
                subject = re.match(r"^(?:RESULTS:\s*)?([\w-]+(?: and [\w-]+)?) (?:was|were) associated\b",
                                   value, re.I)
                if subject:
                    owner = f"{compound[3]} analysis comparing {subject[1]} with {compound[4]}"
                    members = [compound[1], compound[2]]
            else:
                match = re.search(r",\s*adjusted for (.+?)(?:\s*\((?:HR|RR|OR|95%)[, =].*)?\.?$", value, re.I)
                increment = INCREMENT_RESULT.search(value[:match.start()+1]) if match else None
                if increment:
                    # An abbreviation repeats its expansion in the owner ("pap spap").
                    per = re.sub(r"\s*\([^()]*\)", "", increment[2])
                    owner = f"{increment[1]} analysis per {per} {increment[3] or ''}"
                    members = _items(match[1])
            for member in dict.fromkeys(members):
                yield Assignment(_symbol(owner), _symbol(member), offset, offset+len(value), value)


def add_assignments(text, document, statements):
    atoms = [a.atom(_digest(document)) for a in assignments(text)]
    statements.extend(a for a in dict.fromkeys(atoms) if a not in statements)


def attach_evidence(senf, text):
    """Resolve accepted occurrences back to the witnessed clause, including on recall."""
    entities = {e.entity_id:e.canonical_symbol for e in senf.entities}
    found = list(assignments(text))
    for f in senf.frames:
        if f.predicate_head != HEAD or f.clause_role != "fact" or not f.polarity or len(f.roles) != 3:
            continue
        vals = [entities.get(r.filler.entity_id) if isinstance(r.filler, EntityRef) else None for r in f.roles]
        key, owner, cov = vals
        if not key or not owner or not re.fullmatch(r"analysis_[0-9a-f]{24}_" + _digest(owner), key):
            continue
        matches = [a for a in found if (a.owner,a.covariate)==(owner,cov) and a.identifier(key)==f.source_atom_id]
        if len(matches) != 1:
            continue
        a = matches[0]
        unit = next((u for u in senf.source_units if u.char_span.start <= a.start and a.end <= u.char_span.end), None)
        if unit and f.context:
            f.roles = [Role(name, r.filler, r.position) for name,r in zip(ROLES,f.roles)]
            f.context = replace(f.context, source_unit_id=unit.source_unit_id)
            f.frame_span = f.clause_span = SourceSpan(a.start,a.end)


def frame_assignment(f, record):
    """Decode witnessed positive roles from a validated stored payload."""
    if f['predicate_head'] != HEAD or not f['polarity'] or f['modality'] or f['clause_role'] != 'fact':
        return None
    if tuple(r['name'] for r in f['roles']) != ROLES or not f['frame_span']:
        return None
    entities = {e['entity_id']: e['canonical_symbol'] for e in record['entities']}
    return tuple(entities[r['filler']['entity_id']] for r in f['roles'])


def render(owner, covariate):
    return f"{owner.replace('_', ' ')} adjusted for {covariate.replace('_', ' ')}."
