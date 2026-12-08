"""Deterministic source-text evidence for SENF frames.

Kimi atoms drop hedges, population qualifiers and analysis-covariate ownership.
This module reads those distinctions from the source sentence itself, so the
SENF record can carry them even when the atom does not. Everything here is a
pure function of the source text (and, for anchoring, of the atoms), so a
recalled record re-extracts to the same result.
"""
import hashlib
import re
import unicodedata
from dataclasses import dataclass
from typing import Optional

from core.symbol_normalization import canonical_symbol, singularize

HEDGE_RE = re.compile(
    r"\b(may|might|could|can|suggests?|suggested|suggesting|possibl[ey]|potential(?:ly)?|"
    r"likely|unlikely|unclear|appears? to|seems? to|whether|hypothesi[sz]e[sd]?)\b",
    re.I,
)
# "possible/potential confounders" names a class of covariates; it does not hedge the claim.
ATTRIBUTIVE_RE = re.compile(
    r"(?:\w+\s+)?(?:confound\w*|covariates?|(?:risk\s+)?factors?|variables?|predictors?|determinants?)\b",
    re.I,
)
QUALIFIER_RE = re.compile(
    r"\b(mostly|predominantly|mainly|largely|primarily|the majority of|majority of)\s+"
    r"((?:[A-Za-z0-9][\w\-/]*\s+){0,3}[A-Za-z0-9][\w\-/]*)",
    re.I,
)
ADJUSTMENT_RE = re.compile(
    r"\b(?:adjusted for|adjusting for|after adjustment for|adjustment for|"
    r"after adjusting for|after adjusting|controlling for|controlled for)\s+(?P<list>[^;:()]+(?:\([^()]*\)[^;:()]*)*)",
    re.I,
)
# A list ends at the first clause boundary that cannot belong to a covariate name.
LIST_END_RE = re.compile(
    r"(?:,\s*(?:the|this|these|a|an|we|our|it|which|while|and the|was|were|persons?|participants?|patients?)\b"
    r"|\s+(?:was|were|is|are|remained|showed|had|did|diminish(?:ed|es)|attenuated|eliminated|abolished|explained|"
    r"(?:in|de)creased|reduced|changed|in a|in an|in one|(?:assessed|evaluated|examined|estimated|predicted) (?:the |whether |associations? |risk |mortality|survival)|to estimate|and weighted|,? respectively)\b"
    r"|\s*\((?:HR|OR|RR|aOR|aHR|95%|p\s*[=<]|[^()]*[=<>])|\.(?!\d)|[;:])",
    re.I,
)
ANALYSIS_RE = re.compile(
    r"\b((?:(?:multivariable|multivariate|univariable|univariate|adjusted|unadjusted|crude|time-dependent|"
    r"piecewise|linear|logistic|cox|poisson|mixed|generalized|generalised|structural equation|proportional hazards?|"
    r"regression|hierarchical|conditional|competing[- ]risks?)\s+){0,4}"
    r"(?:model(?:l?ing)?s?|analys[ie]s|regressions?|hazards models?))\b",
    re.I,
)
ABBREVIATION_RE = re.compile(r"((?:[A-Za-z][\w\-]*\s+){0,5}[A-Za-z][\w\-]*)\s*\(([A-Za-z][A-Za-z0-9\-]{1,12})\)")
_PREPOSITIONS = {"of", "in", "for", "with", "and", "the", "a", "an", "to", "on", "by"}


@dataclass(frozen=True)
class SourceUnitEvidence:
    start: int
    end: int
    text: str
    hedge: Optional[str]
    qualifiers: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class AdjustmentFact:
    owner: str
    covariate: str
    start: int
    end: int
    sentence: str


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """Sentence boundaries that ignore decimals and parenthesised abbreviations."""
    spans, start = [], 0
    for match in re.finditer(r"[.!?](?=\s+[A-Z(\[]|\s*$)|\n+", text):
        end = match.end()
        if text[start:end].strip():
            spans.append((start, end))
        start = end
        while start < len(text) and text[start].isspace():
            start += 1
    if text[start:].strip():
        spans.append((start, len(text)))
    return spans


def unit_evidence(text: str) -> list[SourceUnitEvidence]:
    units = []
    for start, end in sentence_spans(text):
        sentence = text[start:end]
        hedge = next((m for m in HEDGE_RE.finditer(sentence)
                      if not (m.group(1).lower().startswith(("possibl", "potential"))
                              and ATTRIBUTIVE_RE.match(sentence, m.end() + 1))), None)
        qualifiers = tuple(
            (m.group(1).lower(), m.group(2)) for m in QUALIFIER_RE.finditer(sentence)
        )
        units.append(SourceUnitEvidence(
            start, end, sentence, hedge.group(1).lower() if hedge else None, qualifiers,
        ))
    return units


def abbreviations(text: str) -> dict[str, str]:
    """Map an explicitly defined short form to the words that precede it."""
    found: dict[str, str] = {}
    for match in ABBREVIATION_RE.finditer(text):
        words, short = match.group(1).split(), match.group(2)
        letters = [c.lower() for c in short if c.isalpha()]
        # Take the shortest trailing word run whose initials spell the short form.
        for size in range(1, len(words) + 1):
            tail = words[-size:]
            initials = "".join(w[0].lower() for w in tail)
            if initials == "".join(letters) or (size == 1 and tail[0].lower().startswith("".join(letters))):
                found.setdefault(short.lower(), " ".join(tail))
                break
    return found


def _symbol_pattern(symbol: str) -> Optional[re.Pattern]:
    parts = [p for p in symbol.split("_") if p]
    if not parts:
        return None
    return re.compile(
        r"\b" + r"[\s\-_/]+".join(re.escape(p) + r"(?:e?s)?" for p in parts) + r"\b", re.I
    )


def symbol_occurs(symbol: str, sentence: str, abbrevs: dict[str, str]) -> bool:
    pattern = _symbol_pattern(symbol)
    if pattern and pattern.search(sentence):
        return True
    # Generated compounds reorder source words ("patients with mostly advanced
    # cancer" -> advanced_cancer_patient). Require every content word.
    parts = {singularize(p) for p in symbol.split("_") if p} - _PREPOSITIONS
    words = {singularize(w.lower()) for w in re.findall(r"[A-Za-z0-9]+", _ascii(sentence))}
    if len(parts) >= 2 and parts <= words:
        return True
    expansion = abbrevs.get(symbol.lower())
    if expansion and re.search(r"\b" + re.escape(expansion) + r"\b", sentence, re.I):
        return True
    for short, long in abbrevs.items():
        if canonical_symbol(long) == symbol and re.search(r"\b" + re.escape(short) + r"\b", sentence, re.I):
            return True
    return False


def anchor_unit(symbols: list[str], units: list[SourceUnitEvidence], abbrevs: dict[str, str]) -> Optional[int]:
    """The unique sentence that contains every grounded filler, else None."""
    if not symbols:
        return None
    hits = [i for i, unit in enumerate(units) if all(symbol_occurs(s, unit.text, abbrevs) for s in symbols)]
    return hits[0] if len(hits) == 1 else None


def qualifier_for(symbol: str, unit: SourceUnitEvidence, abbrevs: dict[str, str]) -> Optional[str]:
    """A qualifier applies when its scope phrase names (part of) the symbol."""
    for cue, scope in unit.qualifiers:
        scope_words = {singularize(w.lower()) for w in re.findall(r"[A-Za-z0-9]+", scope)} - _PREPOSITIONS
        symbol_words = {singularize(w) for w in symbol.split("_") if w} - _PREPOSITIONS
        if scope_words and symbol_words and len(scope_words & symbol_words) >= min(2, len(symbol_words)):
            return "most" if "major" in cue else cue
    return None


def _hedges(symbols, unit, abbrevs) -> bool:
    """"whether" opens an indirect question ("To determine whether X, a cohort study was
    conducted"); it hedges only facts stated inside its own clause. Other cues hedge the sentence."""
    if unit.hedge != "whether":
        return True
    for cue in re.finditer(r"\bwhether\b", unit.text, re.I):
        left = max(unit.text.rfind(c, 0, cue.start()) for c in ",;:")
        right = min([i for i in (unit.text.find(c, cue.end()) for c in ",;:") if i >= 0] or [len(unit.text)])
        clause = unit.text[left + 1:right]
        if all(symbol_occurs(symbol, clause, abbrevs) for symbol in symbols):
            return True
    return False


def source_qualifications(symbols, unit, abbrevs):
    """Modality and population cue licensed by an anchored source sentence."""
    carried = unit.hedge and any(unit.hedge in symbol.split("_") for symbol in symbols)
    modality = "possible" if unit.hedge and not carried and _hedges(symbols, unit, abbrevs) else None
    quantifier = next((cue for symbol in symbols
                       if (cue := qualifier_for(symbol, unit, abbrevs))), None)
    return modality, quantifier


def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


# Covariates that stand alone in a two-item list ("age and body-mass index").
# Any other lone first item is a modifier of the second item's head and
# replaces that item's first word ("systolic and diastolic blood pressure").
_STANDALONE_COVARIATES = {
    "age", "sex", "gender", "race", "ethnicity", "education", "income", "smoking",
    "alcohol", "obesity", "diabetes", "hypertension", "comorbidity", "comorbidities",
    "weight", "height", "year", "period", "region", "site", "centre", "center",
    "country", "stage", "grade", "treatment", "therapy", "surgery", "chemotherapy",
    "radiotherapy", "parity", "occupation", "employment", "insurance", "frailty",
    "depression", "anxiety", "sepsis", "anemia", "anaemia", "season", "ancestry",
}


def _standalone(word: str) -> bool:
    return (word.lower() in _STANDALONE_COVARIATES
            or word.isupper() or any(ch.isdigit() for ch in word))


def _split_covariates(raw: str) -> list[str]:
    raw = _ascii(re.sub(r"\([^()]*\)", " ", raw))
    # The element introduced by the final "and" closes the list; a further
    # comma-separated chunk is the subject of the main clause.
    final_and = list(re.finditer(r"(?:,\s*|\s+)and\s+", raw))
    if final_and:
        tail = raw[final_and[-1].end():]
        cut = tail.find(",")
        if cut >= 0:
            raw = raw[:final_and[-1].end() + cut]
    elif not re.search(r"&|\bor\b", raw):
        raw = raw.split(",")[0]
    items = [i for i in re.split(r",\s*(?:and\s+)?|\s+and\s+|\s*&\s*", raw) if i.strip()]
    if (len(items) == 2 and len(items[0].split()) == 1 and len(items[1].split()) > 1
            and not _standalone(items[0].strip())):
        items[0] = " ".join([items[0].strip(), *items[1].split()[1:]])
    covariates: list[str] = []
    for item in items:
        item = re.sub(r"\s+", " ", item).strip(" ,.")
        item = re.sub(r"^(?:the|their|patients'?|participants'?)\s+", "", item, flags=re.I)
        if not item or len(item.split()) > 7:
            continue
        # "cancer stage/type" names two covariates sharing a head.
        slash = re.fullmatch(r"(.*?)(\w+)/(\w+)", item)
        if slash and " " in item:
            prefix = slash.group(1)
            covariates.extend([prefix + slash.group(2), prefix + slash.group(3)])
        else:
            covariates.append(item)
    return covariates


def _owner(text: str, units: list[tuple[int, int]], index: int, adjust_at: int) -> str:
    """The analysis named in this sentence before the cue, else in the previous two."""
    start, end = units[index]
    sentence = text[start:end]
    before = [m for m in ANALYSIS_RE.finditer(sentence[:adjust_at - start])]
    after = [m for m in ANALYSIS_RE.finditer(sentence[adjust_at - start:])]
    candidates = list(reversed(before)) + after
    for back in (1, 2):
        if index - back >= 0:
            s, e = units[index - back]
            candidates += list(reversed(list(ANALYSIS_RE.finditer(text[s:e]))))
    for match in candidates:
        phrase = re.sub(r"\banalyses\b", "analysis", match.group(1).lower())
        phrase = re.sub(r"\b(model|regression|hazard)s\b", r"\1", phrase)
        if re.search(r"\b(univariable|univariate|unadjusted|crude)\b", phrase):
            # The adjusted result cannot belong to the unadjusted analysis.
            phrase = re.sub(r"\b(univariable|univariate|unadjusted|crude)\b", "adjusted", phrase)
        return canonical_symbol(re.sub(r"[\s\-]+", "_", phrase), lemmatize=False)
    return "adjusted_analysis"


# A comparative risk and a dose-change estimate can coexist without either
# analysis being named as a numbered model. Keep the source contrasts in the
# owner itself so a standalone rehearsal sentence identifies the estimate.
COMPOUND_ADJUSTMENT = re.compile(
    r"\b([a-z][a-z-]*)- and ([a-z][a-z-]*)-adjusted (mortality risk|risk of death)"
    r" compared (?:with|to) ([\w-]+)", re.I,
)
INCREMENT_RESULT = re.compile(
    r"\b(mortality risk|risk of death) per (.{1,110}?) (?:was|were) observed"
    r"(?: (from [^,;]{1,65}))?,\s*$", re.I,
)


def _questioned(sentence: str, at: int) -> bool:
    """An adjustment cue inside "whether ..." or "if ..." reports a question, not an analysis."""
    opener = None
    for opener in re.finditer(r"\b(?:whether|if)\b", sentence[:at], re.I):
        pass
    return bool(opener) and "," not in sentence[opener.end():at]


def _adjustment_lists(text, spans, index):
    start, end = spans[index]
    sentence = text[start:end]
    for match in COMPOUND_ADJUSTMENT.finditer(sentence):
        # Require an explicit contrast subject in the same clause.
        subject = re.search(r"(?:^|[.;:]\s+)([\w-]+(?: and [\w-]+)?) (?:was|were) associated",
                            sentence[:match.start()], re.I)
        if subject:
            owner = f"{match[3]} analysis comparing {subject[1]} with {match[4]}"
            yield canonical_symbol(owner, lemmatize=False), [match[1], match[2]]
    for match in ADJUSTMENT_RE.finditer(sentence):
        if _questioned(sentence, match.start()):
            continue
        raw = LIST_END_RE.split(match["list"], maxsplit=1)[0]
        increment = INCREMENT_RESULT.search(sentence[:match.start()])
        if increment:
            description = " ".join(increment.group(2).split("(")[0].split())
            owner = canonical_symbol(
                f"{increment[1]} analysis per {description} {increment[3] or ''}",
                lemmatize=False,
            )
        else:
            owner = _owner(text, spans, index, start + match.start())
        yield owner, _split_covariates(raw)


def adjustment_facts(text: str) -> list[AdjustmentFact]:
    spans = sentence_spans(text)
    facts: list[AdjustmentFact] = []
    seen: set[tuple[str, str]] = set()
    for index, (start, end) in enumerate(spans):
        sentence = text[start:end]
        for owner, covariates in _adjustment_lists(text, spans, index):
            for covariate in covariates:
                symbol = canonical_symbol(re.sub(r"[\s\-/]+", "_", covariate))
                if not symbol or symbol == owner or (owner, symbol) in seen:
                    continue
                seen.add((owner, symbol))
                facts.append(AdjustmentFact(owner, symbol, start, end, sentence))
    return facts


def adjustment_atoms(text: str) -> list[str]:
    atoms = []
    for fact in adjustment_facts(text):
        body = f"(AdjustedFor {fact.owner} {fact.covariate})"
        name = "srcadj_" + hashlib.sha256(body.encode()).hexdigest()[:20]
        atoms.append(f"(: {name} {body} (STV 1.0 1.0))")
    return atoms


GENERIC_PREMISE_HEADS = frozenset({"IsA", "InstanceOf", "Type", "KindOf", "MemberOf"})


def rule_warrant(rule_atom: str, text: str) -> dict:
    """Classify a generated rule against its best-matching source sentence.

    A rule is *generic* when its premises only assert class membership; such a
    rule turns a property of a class into a property of each member. The rule
    is blocked when it is generic and its anchoring sentence is hedged: a
    possible effect of a class cannot establish an observed result for an
    instance. Everything else is admitted.
    """
    match = re.match(r"\(:\s+(\S+)\s+\(Implication\s+\(Premises\s+(.*?)\)\s+\(Conclusions\s+(.*?)\)\)\s+\(", rule_atom, re.S)
    if not match:
        return {"id": None, "status": "not_rule"}
    name, premises, conclusions = match.groups()
    premise_heads = re.findall(r"\(([A-Za-z][A-Za-z0-9_]*)", premises)
    generic = bool(premise_heads) and all(h in GENERIC_PREMISE_HEADS for h in premise_heads)
    words = set()
    for chunk in (premises, conclusions):
        for token in re.findall(r"[A-Za-z][A-Za-z0-9_]*", chunk):
            if token.startswith("$"):
                continue
            pieces = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", token).replace("_", " ").lower().split()
            words.update(singularize(p) for p in pieces if len(p) > 2 and p not in _PREPOSITIONS and p not in {"isa"})
    best, best_score = None, 0
    tie = False
    for unit in unit_evidence(text):
        unit_words = {singularize(w.lower()) for w in re.findall(r"[A-Za-z][A-Za-z0-9]*", unit.text)}
        score = len(words & unit_words)
        if score > best_score:
            best, best_score, tie = unit, score, False
        elif score == best_score and score:
            tie = True
    anchored = best if best_score >= 2 and not tie else None
    hedge = anchored.hedge if anchored else None
    status = "blocked" if generic and hedge else "admitted"
    return {
        "id": name,
        "status": status,
        "genericity": "generic" if generic else "conditional",
        "modality": "possible" if hedge else ("asserted" if anchored else "unanchored"),
        "cue": hedge,
        "passage": anchored.text if anchored else None,
    }
