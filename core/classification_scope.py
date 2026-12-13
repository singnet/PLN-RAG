"""Occurrence-local warrants for rehearsing a binary classification.

Metadata is a projection of evidence, never a decision. All character offsets are
half-open in one retrieved batch. There is no cross-document or answer cache.
"""

from collections import defaultdict
import re

from core.senf.source_adapter import sentence_spans
from core.symbol_normalization import pluralize
from core.statement_validation import parse_expression

EXTENT = r"(?:mostly|predominantly|mainly|largely|primarily|partly)"
LIMIT = r"(?:most|some|many|few|sampled|enrolled|selected|observed|these|those|this)"
MODAL = r"(?:may|might|could|would)"
SEP = r"[\s-]+"


def phrase(symbol):
    words = symbol.split("_")
    last = words[-1]
    endings = {last, pluralize(last)}
    return SEP.join(
        [
            *map(re.escape, words[:-1]),
            "(?:" + "|".join(map(re.escape, sorted(endings))) + ")",
        ]
    )


def offsets(text, start, end):
    return {"start": start, "end": end, "quote": text[start:end]}


def project_bindings(document, records):
    """Explicit ordinary metadata suitable for either parser's text records."""
    bindings = []
    for record in records:
        if record.get("document_id", document) != document:
            continue
        senf = record["senf"]
        text = record["nl"]
        entities = {e["entity_id"]: e["canonical_symbol"] for e in senf["entities"]}
        mentions = {m["mention_id"]: m for m in senf["mentions"]}
        units = {u["source_unit_id"]: u for u in senf["source_units"]}
        atoms = {a: parse_expression(a) for a in record["pln"]}
        for f in senf["frames"]:
            roles = sorted(f["roles"], key=lambda role: role["position"])
            if [r["position"] for r in roles] != [0, 1] or f["clause_role"] != "fact":
                continue
            args = []
            for role in roles:
                v = role["filler"]
                symbol = entities.get(
                    v.get("entity_id"), v.get("canonical_symbol", v.get("value"))
                )
                m = mentions.get(v.get("mention_id"))
                args.append(
                    dict(
                        role=role["name"],
                        symbol=symbol,
                        entity_id=v.get("entity_id"),
                        mention_id=v.get("mention_id"),
                        mention=m,
                    )
                )
            context = f.get("context") or {}
            for atom, expr in atoms.items():
                if expr[1] == f["source_atom_id"] and expr[2][0] == f["predicate_head"]:
                    bindings.append(
                        dict(
                            document=document,
                            atom=atom,
                            text=text,
                            roles=args,
                            frame_id=f["frame_id"],
                            unit=units.get(context.get("source_unit_id")),
                            frame_span=f.get("frame_span"),
                            clause_span=f.get("clause_span"),
                            branch=context.get("branch_id"),
                            polarity=f["polarity"],
                            modality=f["modality"],
                            constraints=[
                                c
                                for c in senf["constraints"]
                                if c.get("frame_id") == f["frame_id"]
                            ],
                        )
                    )
    return bindings


def _reading(verdict, scope, strength, reason, evidence=(), modifier=None):
    return dict(
        verdict=verdict,
        scope=scope,
        source_strength=strength,
        reason=reason,
        evidence=list(evidence),
        modifier_target=modifier,
    )


def _at(text, unit, subject, prop, loc):
    """Compose a noun-phrase modifier or predicate with this particular NP."""
    start, end = loc
    lo, hi = unit
    # Do not cross an independent clause boundary when attaching the complement.
    left = re.split(r"[;.!?]|\b(?:but|whereas)\b", text[lo:start], flags=re.I)[-1]
    right = re.split(r"[;.!?]|\b(?:but|whereas)\b", text[end:hi], flags=re.I)[0]
    y = phrase(prop)
    # A relational class with the same nominal head can lexicalize its
    # attribute as a PP ("members with ATTRIBUTE" -> ATTRIBUTE members).
    parts = prop.split("_")
    attribute = (
        phrase("_".join(parts[:-1]))
        if len(parts) > 1 and parts[-1] == subject.split("_")[-1]
        else y
    )
    span = offsets(text, start, end)

    def read(match, verdict, scope, strength, reason, target=None):
        evidence = [span, offsets(text, end + match.start(), end + match.end())]
        if target:
            target = offsets(text, end + match.start(target), end + match.end(target))
        return _reading(verdict, scope, strength, reason, evidence, target)

    pred = rf"\s+(?:(?P<modal>{MODAL})\s+(?P<modal_neg>not\s+)?be|is|are|was|were)\s+(?P<neg>not\s+)?(?:by definition\s+)?(?:an?\s+)?(?P<extent>{EXTENT}\s+)?(?P<target>{y})\b"
    m = re.match(pred, right, re.I)
    if m:
        remainder = right[m.end() :].strip()
        if remainder and re.match(
            r"(?!in\b|among\b|by\b|and\b|with\b)\w", remainder, re.I
        ):
            return read(
                m,
                "abstain",
                "unknown",
                "unknown",
                "candidate class is only a prefix of the complement",
                "target",
            )
        if text[lo:hi].rstrip().endswith("?"):
            return read(
                m,
                "abstain",
                "question",
                "not asserted",
                "interrogative predication",
                "target",
            )
        if re.search(r"\b(?:if|whether|assuming)\s+(?:an? |the )?$", left, re.I):
            return read(
                m,
                "withhold",
                "hypothetical",
                "conditional",
                "antecedent of conditional",
                "target",
            )
        if re.match(r"\s+(?:in|among)\b", right[m.end() :], re.I):
            return read(
                m,
                "withhold",
                "cohort",
                "observation",
                "domain-limited predication",
                "target",
            )
        limited = re.search(rf"\b{LIMIT}\s+$", left, re.I)
        if m["neg"] or m["modal"]:
            strength = (
                "tentative negation"
                if m["modal_neg"]
                else ("negated" if m["neg"] else "tentative")
            )
            return read(
                m,
                "withhold",
                "predication",
                strength,
                "classification predicate is qualified",
                "target",
            )
        if re.match(r"\s+(was|were)\b", right, re.I) and not limited:
            return read(
                m,
                "withhold",
                "observed subject",
                "observation",
                "past observation does not define a general type",
                "target",
            )
        if limited or m["extent"]:
            scope = (
                "individual"
                if limited and limited[0].strip().lower() == "this"
                else "subgroup"
            )
            result = read(
                m,
                "withhold",
                scope,
                "observation",
                "restricted subject or predicate extent",
                "target",
            )
            if limited:
                result["evidence"].append(
                    offsets(text, start - len(left) + limited.start(), start)
                )
            return result
        return read(
            m, "admit", "type", "asserted", "affirmative type predication", "target"
        )

    cohort = rf"\s+(?:in (?:this|the|our) (?:sample|cohort|study)\s+)?(?:with|had|having|were|was|are)\s+(?:(?P<extent>{EXTENT})\s+)?(?P<target>{attribute})\b"
    m = re.match(cohort, right, re.I)
    if m:
        result = read(
            m,
            "withhold",
            "cohort",
            "observation",
            "sample description or restrictive complement on subject",
            "target",
        )
        if m["extent"]:
            result["extent_span"] = offsets(
                text, end + m.start("extent"), end + m.end("extent")
            )
        domain = re.search(
            r"\b(?:(?:were|was)\s+)?(?:assessed|tested|measured|studied)\s+(?:in|among)\s+$",
            left,
            re.I,
        )
        if domain:
            result["evidence"].append(
                offsets(text, start - len(left) + domain.start(), start)
            )
        return result
    m = re.match(
        rf"\s*,\s*(?:an?\s+)(?:(?:[a-z]+ed)\s+)?(?P<target>{y})\b", right, re.I
    )
    if m:
        if re.match(r"\s+[A-Za-z]", right[m.end() :]):
            return read(
                m,
                "abstain",
                "unknown",
                "unknown",
                "incomplete appositive noun phrase",
                "target",
            )
        return read(
            m,
            "admit",
            "type",
            "asserted",
            "appositive modifies this noun phrase",
            "target",
        )
    m = re.match(
        rf"\s+as\s+(?:an?\s+)?(?P<target>{y})\b(?P<restriction>\s+in\b)?", right, re.I
    )
    if m:
        if m["restriction"]:
            # A nominal title "X as Y in Z" has no finite copula. The PP can
            # restrict the role or the investigation. Keep the incumbent
            # policy for this fragment; never certify the unrestricted type.
            return read(
                m,
                "defer",
                "role or study domain",
                "unresolved attachment",
                "postnominal PP has competing role and topic attachments",
                "target",
            )
        return read(
            m, "admit", "type", "asserted", "explicit role predication", "target"
        )

    # Counted category followed immediately by the coordinated named pair.
    # Match both singular/plural heads and require the class head on one name.
    pair = re.search(
        r"(?P<a>[A-Z][\w -]*?\s*\([\w-]+\))\s+and\s+(?P<b>[A-Z][\w -]*?\s*\([\w-]+\))\s+(?:were|are)\b",
        text[lo:hi],
    )
    if pair and any(
        lo + pair.start(k) <= start < end <= lo + pair.end(k) for k in ("a", "b")
    ):
        earlier = [(a, b) for a, b in sentence_spans(text) if b <= lo]
        if earlier:
            a, b = earlier[-1]
            category = re.search(
                rf"\btwo\s+(?:[a-z]+ly [a-z]+ed\s+)?(?P<t>{y})\b", text[a:b], re.I
            )
            if category and re.search(rf"\b{phrase(parts[-1])}\b", pair[0], re.I):
                return _reading(
                    "admit",
                    "named pair",
                    "asserted",
                    "counted category and coordinated names with matching head",
                    [
                        span,
                        offsets(text, a + category.start(), a + category.end()),
                        offsets(text, a + category.start("t"), a + category.end("t")),
                        offsets(text, lo + pair.start(), lo + pair.end()),
                    ],
                )
        if re.search(rf"\b{phrase(parts[-1])}\b", pair[0], re.I):
            return _reading(
                "abstain",
                "named pair",
                "unknown",
                "coordinated pair lacks its counted class description",
                [span, offsets(text, lo + pair.start(), lo + pair.end())],
            )
    # Direct naming / acronym expansion and an explicitly worded nominal head.
    expansion = re.search(rf"\b{y}\s*\(\s*{phrase(subject)}\s*\)", text[lo:hi], re.I)
    if expansion and lo + expansion.start() <= start < end <= lo + expansion.end():
        return _reading(
            "admit",
            "named entity",
            "asserted",
            "class name expands the bound abbreviation",
            [span, offsets(text, lo + expansion.start(), lo + expansion.end())],
        )
    if subject.endswith("_" + prop) and re.search(rf"\b{y}\b", span["quote"], re.I):
        return _reading(
            "admit", "type", "asserted", "overt nominal head in subject phrase", [span]
        )
    # The bound NP is a candidate for a type-reading but its proposed class
    # has no syntactic witness (including a type predicated of another NP).
    if re.search(
        r"\b(?:assessed|tested|measured|studied)\s+(?:in|among)\s+$", left, re.I
    ):
        return _reading(
            "abstain",
            "cohort",
            "unknown",
            "sampled subject lacks asserted property",
            [span],
        )
    if re.match(
        r"\s+(?:(?:is|are|may be|might be)\s+(?:an?\s+)|(?:was|were)\s+(?:measured|assessed|tested)\b)",
        right,
        re.I,
    ):
        return _reading(
            "abstain",
            "unknown",
            "unknown",
            "no supported attachment to this occurrence",
            [span],
        )
    clauses = re.split(r"\b(?:yet|whereas|but)\b", text[lo:hi], flags=re.I)
    if len(clauses) > 1 and any(
        re.search(rf"\b{y}\b", c, re.I)
        for c in clauses
        if not re.search(rf"\b{phrase(subject)}\b", c, re.I)
    ):
        return _reading(
            "abstain",
            "unknown",
            "unknown",
            "proposed class is in a separate contrasted clause",
            [span, offsets(text, lo, hi)],
        )
    return _reading(
        "defer",
        "outside fragment",
        "unevaluated",
        "no scoped class construction on this occurrence",
        [span],
    )


def _occurrences(text, subject, prop, binding):
    units = sentence_spans(text)
    m = None
    if binding:
        unit = binding["unit"]
        if unit:
            s = unit["char_span"]
            if (
                not s
                or not 0 <= s["start"] < s["end"] <= len(text)
                or text[s["start"] : s["end"]] != unit["text"]
            ):
                return [_reading("abstain", "unknown", "unknown", "stale unit span")]
            units = [(s["start"], s["end"])]
        role, kind = binding["roles"]
        if [role["symbol"], kind["symbol"]] != [subject, prop]:
            return [
                _reading("abstain", "unknown", "unknown", "inconsistent role symbols")
            ]
        if binding["polarity"] is False or binding["branch"] not in (
            None,
            "actual_root",
        ):
            return [
                _reading(
                    "withhold",
                    "frame",
                    "negated" if not binding["polarity"] else "hypothetical",
                    "frame polarity or branch",
                )
            ]
        for slot in (role, kind):
            mention = slot["mention"]
            if slot["mention_id"] and (
                not mention
                or mention["entity_id"] != slot["entity_id"]
                or mention["canonical_symbol"] != slot["symbol"]
            ):
                return [
                    _reading("abstain", "unknown", "unknown", "invalid role occurrence")
                ]
            if mention and mention.get("char_span"):
                left, right = mention["char_span"]["start"], mention["char_span"]["end"]
                if (
                    not 0 <= left < right <= len(text)
                    or text[left:right] != mention["surface"]
                ):
                    return [
                        _reading(
                            "abstain", "unknown", "unknown", "invalid mention offsets"
                        )
                    ]
        m = role["mention"]
    candidates = []
    for lo, hi in units:
        if m and m.get("char_span"):
            s = m["char_span"]
            if (
                m["entity_id"] != role["entity_id"]
                or m["canonical_symbol"] != subject
                or not lo <= s["start"] < s["end"] <= hi
                or text[s["start"] : s["end"]] != m["surface"]
            ):
                continue
            spans = [(s["start"], s["end"])]
        else:
            spans = [
                (lo + v.start(), lo + v.end())
                for v in re.finditer(rf"\b{phrase(subject)}\b", text[lo:hi], re.I)
            ]
        for loc in spans:
            reading = _at(text, (lo, hi), subject, prop, loc)
            if (
                binding
                and reading["verdict"] == "admit"
                and (
                    binding["modality"]
                    or any(
                        c.get("kind") in {"quantifier", "modality"}
                        for c in binding["constraints"]
                    )
                )
            ):
                reading = _reading(
                    "abstain",
                    "ambiguous frame attachment",
                    "unresolved",
                    "affirmative reading conflicts with a stored qualification",
                    reading["evidence"],
                    reading["modifier_target"],
                )
            target = reading["modifier_target"]
            if (
                binding
                and target
                and kind["mention"]
                and kind["mention"].get("char_span")
            ):
                bound = kind["mention"]["char_span"]
                if target["end"] <= bound["start"] or bound["end"] <= target["start"]:
                    reading = _reading(
                        "abstain",
                        "unknown",
                        "unknown",
                        "class role points to another occurrence",
                        [target, offsets(text, bound["start"], bound["end"])],
                    )
            candidates.append(reading)
    if candidates:
        return candidates
    if (m and m.get("char_span")) or not text.strip():
        return [
            _reading(
                "abstain",
                "unknown",
                "unknown",
                "missing or invalid occurrence evidence",
            )
        ]
    # A role without an offset cannot witness a scoped type. If an extent
    # operator takes the proposed property as its complement, unresolved
    # attachment blocks the generic assertion, including an ungrounded alias.
    attribute = (
        prop.rsplit("_", 1)[0] if prop.endswith("_" + subject.split("_")[-1]) else prop
    )
    for lo, hi in units:
        pattern = rf"\b{EXTENT}\s+(?P<target>{phrase(attribute)})\b"
        candidate = re.search(pattern, text[lo:hi], re.I)
        if candidate:
            token = offsets(text, lo + candidate.start(), lo + candidate.end())
            return [
                _reading(
                    "abstain",
                    "unknown",
                    "unknown",
                    "unbound subject of a qualified property",
                    [token],
                )
            ]
    return [
        _reading(
            "defer",
            "outside fragment",
            "unevaluated",
            "no scoped predication identified",
        )
    ]


def decide(document, atom, records, metadata=()):
    _, _, (_, subject, prop), tv = parse_expression(atom)
    views = []
    for record in records:
        if atom not in record["pln"] or record.get("document_id", document) != document:
            continue
        text = record["nl"]
        bindings = [
            b
            for b in metadata
            if b["document"] == document and b["text"] == text and b["atom"] == atom
        ]
        for binding in bindings or [None]:
            readings = _occurrences(text, subject, prop, binding)
            views.append(dict(binding=binding, text=text, readings=readings))
    verdicts = {r["verdict"] for v in views for r in v["readings"]}
    # A mention elsewhere with no candidate construction is not contrary
    # evidence. Competing qualified and affirmative readings still abstain.
    if len(verdicts) > 1:
        verdicts.discard("defer")
    verdict = next(iter(verdicts)) if len(verdicts) == 1 else "abstain"
    reason = "consistent occurrence readings"
    if verdict == "defer":
        reason = "outside attachment grammar; apply incumbent selector"
    elif len(verdicts) != 1:
        reason = "ambiguous attachment or missing record"
    return dict(
        document=document,
        claim=atom,
        original_tv=tv,
        verdict=verdict,
        occurrences=views,
        reason=reason,
    )


def premise_decisions(document, atoms, classifications, text_records, metadata):
    """Decide before adding any atoms, including duplicates under another ID."""
    decisions = {}
    symbols = set()
    bodies = {}
    for atom in atoms:
        body = parse_expression(atom)[2]
        if (
            len(body) == 3
            and body[0] in classifications
            and all(isinstance(x, str) and "$" not in x for x in body[1:])
        ):
            bodies[atom] = tuple(body[1:])
            symbols.update(body[1:])
            decisions[atom] = decide(document, atom, text_records, metadata)
        elif len(body) == 3 and body[0] in classifications and "$" not in str(body):
            decisions[atom] = dict(
                document=document,
                claim=atom,
                original_tv=parse_expression(atom)[3],
                verdict="defer",
                occurrences=[],
                reason="structured argument outside nominal grammar",
            )

    # Only unify vocabulary variants when the local text spells out both
    # sides of a parenthetical definition. Never transport an admission.
    aliases = defaultdict(set)
    for record in text_records:
        if record.get("document_id", document) != document:
            continue
        text = record["nl"]
        for long in symbols:
            for m in re.finditer(
                rf"\b{phrase(long)}\s*\(\s*([A-Za-z][\w-]*)\s*\)", text, re.I
            ):
                short = m[1].lower()
                if short in symbols and short != long:
                    aliases[short].add(long)

    def key(symbol):
        candidates = aliases.get(symbol, set())
        return next(iter(candidates)) if len(candidates) == 1 else symbol

    blocked = defaultdict(list)
    for atom, (subject, prop) in bodies.items():
        if decisions[atom]["verdict"] in ("abstain", "withhold"):
            blocked[key(subject), key(prop)].append(atom)
    for atom, (subject, prop) in bodies.items():
        matches = blocked.get((key(subject), key(prop)))
        if matches and decisions[atom]["verdict"] == "defer":
            decisions[atom].update(
                verdict="abstain",
                reason="duplicate or alias lacks an independent warrant",
                competing_claims=matches,
            )
    return decisions
