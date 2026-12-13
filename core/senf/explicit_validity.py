"""Source-grounded admission of copular states with explicit inclusive ISO date bounds."""
from dataclasses import asdict, dataclass, replace
from datetime import date
from hashlib import sha256
import re

from core.senf.temporal import unwrap_contextual_query, wrap_contextual_statement
from core.senf.types import Context
from core.statement_validation import parse_expression, render_expression

DATE = r"\d{4}-\d{2}-\d{2}"
RANGE = re.compile(rf" from ({DATE}) (?:through|to) ({DATE})(?:,? inclusive)?[.!]?$", re.I)
DAY = re.compile(rf"\bon ({DATE})\b", re.I)


@dataclass(frozen=True)
class Attachment:
    unit: str
    atom: str
    quote: str
    claim_span: tuple[int, int]
    bounds_span: tuple[int, int]
    start: str
    end: str

    @property
    def interval(self):
        return 'valid_' + sha256(f'{self.start}/{self.end}'.encode()).hexdigest()[:20]

    def valid(self):
        try:
            return date.fromisoformat(self.start) <= date.fromisoformat(self.end)
        except ValueError:
            return False


def _phrase(atom):
    inner = unwrap_contextual_query(atom).query
    body = parse_expression(inner)[2]
    if not isinstance(body, list) or not all(isinstance(t, str) for t in body):
        return None
    if len(body) == 2:
        pred, subject = body
        state = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", pred)
    elif len(body) == 3 and body[0] in ('IsA', 'HasProperty'):
        _, subject, state = body
    else:
        return None
    return re.compile(r"(?:the |a |an )?" + re.escape(subject.replace('_', ' '))
                        + r" (?:is|was) (?:a |an )?" + re.escape(state.replace('_', ' ')), re.I)


def unqualified_occurrence(units, atom):
    phrase = _phrase(atom)
    return bool(phrase and any(phrase.fullmatch(u.text.rstrip(".!")) for u in units))


def attachments(units, atom):
    phrase = _phrase(atom)
    if phrase is None:
        return []
    found = []
    for unit in units:
        r = RANGE.search(unit.text)
        if not r or not phrase.fullmatch(unit.text[:r.start()]):
            continue
        pos = unit.char_span[0]
        found.append(Attachment(unit.source_unit_id, atom, unit.text,
                                (pos, pos + r.start()), (pos + r.start(1), pos + r.end(2)),
                                r[1], r[2]))
    return found


def supported_occurrences(units, atoms):
    """An unrestricted duplicate in the same source needs its own occurrence."""
    scoped = set()
    for atom in atoms:
        inner = unwrap_contextual_query(atom).query
        if inner != atom:
            scoped.add(render_expression(parse_expression(inner)[2]))
    if not scoped:
        return atoms
    return [
        atom for atom in atoms
        if render_expression(parse_expression(atom)[2]) not in scoped
        or unqualified_occurrence(units, atom)
    ]


def scoped_atoms(units, atoms):
    """Retain the original STV. Materialize bounds as ordinary serializable relations."""
    out = []
    for atom in supported_occurrences(units, atoms):
        hits = attachments(units, atom)
        if not hits or unwrap_contextual_query(atom).query != atom:
            out.append(atom)
            continue
        if unqualified_occurrence(units, atom):
            out.append(atom)
        for hit in hits:
            if hit.valid():
                out.append(f'(: {hit.interval} (ValidityInterval {hit.interval} {hit.start} {hit.end}) (STV 1 1))')
                out.append(wrap_contextual_statement(atom, Context(hit.unit, validity_interval_id=hit.interval)))
    return list(dict.fromkeys(out))


def day_in_question(question):
    days = DAY.findall(question)
    if (len(days) == 1 and len(re.findall(DATE, question)) == 1
            and not re.search(r"\bnot on\b", question, re.I)):
        try:
            return date.fromisoformat(days[0])
        except ValueError:
            pass
    return None


def validity_inputs(records, question):
    """Return a fresh filtered theory and occurrence evidence, including pre-feature records."""
    day = day_in_question(question)
    output, log = [], []
    for record in records:
        kept = []
        for atom in supported_occurrences(record.source_units, record.source_atoms):
            hits = attachments(record.source_units, atom)
            if not hits:
                kept.append(atom)
                continue
            ctx = unwrap_contextual_query(atom).context
            supported = not ctx.validity_interval_id and unqualified_occurrence(record.source_units, atom)
            for h in hits:
                stored = next((i for i in record.validity_intervals if i.interval_id == ctx.validity_interval_id), None)
                compatible = not ctx.validity_interval_id or (
                    stored and (stored.start, stored.end) == (h.start, h.end)
                )
                allowed = bool(compatible and day and h.valid() and h.start <= day.isoformat() <= h.end)
                supported |= allowed
                log.append(dict(**asdict(h), document_record=record.sentence_id, day=str(day) if day else None,
                                allowed=allowed, stored_interval=ctx.validity_interval_id,
                                reason='within_bounds' if allowed else 'unresolved_or_outside_bounds'))
            if supported:
                kept.append(atom)
        output.append(replace(record, source_atoms=kept))
    return output, log


def dependent_query(records, queries, bounded_atoms):
    """Follow rule heads from a scoped premise to the requested conclusion."""
    heads = set()
    rules = []
    for record in records:
        for atom in record.source_atoms:
            inner = unwrap_contextual_query(atom)
            body = parse_expression(inner.query)[2]
            if inner.query != atom or atom in bounded_atoms:
                heads.add(body[0])
            if body[0] == 'Implication' and len(body) == 3:
                rules.append((body[1][1:], body[2][1:]))
    previous = set()
    while heads != previous:
        previous = heads.copy()
        for premises, conclusions in rules:
            if any(isinstance(p, list) and p and p[0] in heads for p in premises):
                heads.update(c[0] for c in conclusions if isinstance(c, list) and c)
    return any(parse_expression(unwrap_contextual_query(q).query)[2][0] in heads for q in queries)
