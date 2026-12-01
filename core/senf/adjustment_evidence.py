"""Conservative source forms for collective models and staged hazard estimates.

Offsets are Unicode code points in the original document. Candidate text is
always resolved back to that document, including when a preceding sentence
supplies the endpoint. Unsupported source constructions produce no binding.
"""
import re

HR = re.compile(r"(?:\[HR\]|\bHR\b)\s*[,=:]?\s*(\d+(?:\.\d+)?)\b", re.I)
ADJUST = re.compile(r"\b(?:adjusted for|adjusting for|adjustment for|adjustment of the model to include)\s+", re.I)
CONTINUATION = re.compile(r"^(?:However, this association|These results remained)\b", re.I)


def sentences(document):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", document) if s.strip()]


def region(document, quotes):
    spans = []
    for quote in quotes:
        start = document.find(quote)
        if start < 0 or not quote:
            return {"status": "missing", "spans": []}
        if document.find(quote, start + 1) >= 0:
            return {"status": "ambiguous", "spans": []}
        if spans and start < spans[-1]["end"]:
            return {"status": "ambiguous", "spans": []}
        spans.append({"start": start, "end": start + len(quote), "text": quote})
    return {"status": "supported" if spans else "missing", "spans": spans}


def _anchor(document, unit, start, end):
    offset = document.index(unit)
    return {"start": offset + start, "end": offset + end, "text": unit[start:end]}


def words(text):
    return re.sub(r"[-_]", " ", text.lower())


def phrase(symbol, text):
    return bool(re.search(r"\b" + re.escape(words(symbol)) + r"s?\b", words(text)))


def _choose(document, matches):
    if len(matches) != 1:
        return {"status": "ambiguous" if matches else "missing", "spans": []}
    quotes, details = matches[0]
    parsed = region(document, quotes)
    return {**details, **parsed} if parsed["status"] == "supported" else parsed


def family_evidence(document, owner, members, covariate):
    """Require the plural owner, a direct adjustment, and named member contrasts."""
    units = sentences(document)
    matches = []
    for i, unit in enumerate(units):
        cue = ADJUST.search(unit)
        if not cue:
            continue
        subject = re.search(r"\b" + re.escape(words(owner)) + r"s\b", words(unit[:cue.start()]))
        if not subject:
            continue
        intervening = unit[subject.end():cue.start()].strip()
        # Bound the dependency to a direct modifier or the same methods clause.
        if intervening and not re.fullmatch(r"were used to [^,;:]+,", intervening, re.I):
            continue
        adjustment = unit[cue.end():].rstrip(".")
        # Lists can share a final head, e.g. "demographic, cultural, and ... covariates".
        if re.search(r"\b(?:except|excluding|without|not)\b", adjustment, re.I):
            continue
        if not phrase(covariate, adjustment):
            modifier, _, head = words(covariate).rpartition(" ")
            if not (modifier and re.fullmatch(r"[\w ,\-]+", adjustment)
                    and re.search(r"(?:^|,\s*(?:and )?)" + re.escape(modifier) + r",", words(adjustment))
                    and words(adjustment).endswith(head + "s")):
                continue
        owner_words = unit[subject.start():subject.end()]
        member_words = [words(m).split() for m in members]
        # Recover the shared suffix of two coordinated names. For named
        # interaction terms, "model" belongs to the preceding "models using".
        if len(member_words) != 2:
            continue
        a, b = member_words
        tail = []
        while a and b and a[-1] == b[-1]:
            tail.insert(0, a.pop())
            b.pop()
        if not a or not b or not tail:
            continue
        for j in range(i, min(i + 2, len(units))):
            suffix = tail if j == i else tail[:-1] if tail[-1] == "model" else tail
            if j != i and not re.search(r"\bmodels using\b", units[j], re.I):
                continue
            options = [" ".join(left) + r" (?:and|or|versus) " + " ".join(right + suffix)
                       for left, right in ((a, b), (b, a))]
            found = re.search(r"\b(?:" + "|".join(options) + r")s?\b", words(units[j]))
            if found:
                matches.append((units[i:j+1], {"owner_words": owner_words,
                                               "member_words": units[j][found.start():found.end()],
                                               "adjustment_words": adjustment,
                                               "anchors": {
                                                   "owner": _anchor(document, unit, *subject.span()),
                                                   "members": _anchor(document, units[j], *found.span()),
                                                   "adjustment": _anchor(document, unit, cue.end(),
                                                                         cue.end() + len(adjustment))}}))
    return _choose(document, matches)


def _direct_members(adjustment, covariates):
    text = re.sub(r"\bof any\b", "of", words(adjustment))
    # In a coordinated modifier list, repeat the shared head for each member.
    # Only a single hyphenated shared modifier is movable. Keep the source
    # wording intact in the readout, including its coordination.
    shared = re.fullmatch(r"(\w+) and (\w+) (\w+-\w+) ([\w ]+)", adjustment.lower())
    if shared:
        text += " " + " and ".join(f"{words(shared[3])} {m} {shared[4]}" for m in shared.groups()[:2])
    return [cov for cov in covariates if phrase(cov, text)]


def _adjustment(prefix):
    cues = list(ADJUST.finditer(prefix))
    if not cues:
        return None
    cue = cues[-1]
    if re.search(r"\b(?:never|not|without)\s+(?:being\s+)?$", prefix[:cue.start()], re.I):
        return None
    # The next independent clause describes the outcome, outside the covariate list.
    adjustment = re.split(r",\s*(?:individuals|participants|patients|subjects)\b|\(", prefix[cue.end():],
                    maxsplit=1, flags=re.I)[0].strip(" ,")
    if re.search(r"\b(?:except|excluding|without|not)\b|;", adjustment, re.I):
        return None
    return adjustment


def _endpoint_forms(endpoint, units):
    """Permit a slash-composite abbreviation only with a source definition."""
    parts = words(endpoint).split()
    forms = {words(endpoint): None}
    for i in range(2, len(parts)):
        name = " ".join(parts[:i])
        acronym = "".join(p[0] for p in parts[:i]).upper()
        definition = re.compile(r"\b" + re.escape(name) + r" \(" + acronym + r"\)", re.I)
        for unit in units:
            if definition.search(unit):
                forms[acronym.lower() + "/" + " ".join(parts[i:])] = unit
                break
    return forms


def _endpoint(prefix, forms):
    label = re.search(r"(?:\(|;)\s*([\w /-]+):\s*$", prefix)
    if label:
        return words(label[1].strip())
    for form in forms:
        if re.search(r"\b" + re.escape(form) + r"\s*\((?:hazard ratio\s*)?$", words(prefix)):
            return form
    return None


def stage_evidence(document, endpoint, value, covariates):
    matches = []
    units = sentences(document)
    forms = _endpoint_forms(endpoint, units)
    for i, unit in enumerate(units):
        estimates = list(HR.finditer(unit))
        for k, hr in enumerate(estimates):
            if hr[1] != value:
                continue
            before = unit[:hr.start()]
            local = unit[estimates[k-1].end() if k else 0:hr.start()]
            previous = units[i-1] if i and CONTINUATION.match(unit) else ""
            quotes = [previous, unit] if previous else [unit]
            label = _endpoint(local, forms)
            source_form = label
            if label and label not in forms:
                earlier_labels = [_endpoint(previous[:m.start()], forms) for m in HR.finditer(previous)]
                # The abbreviated endpoint in a continuation must have an expanded
                # antecedent at an earlier point estimate, with exactly one HR
                # site for the standalone abbreviation (exclude slash composites).
                sites = re.findall(r"(?<![/\w])" + re.escape(label) +
                                   r"\s*\((?:hazard ratio\s*)?(?:\[HR\]|HR\b)", words(previous), re.I)
                if not (words(endpoint) in earlier_labels and words(endpoint).endswith(" " + label)
                        and len(sites) == 1):
                    continue
                source_form = words(endpoint)
            elif not label:
                if previous:
                    previous_labels = {_endpoint(previous[:m.start()], forms) for m in HR.finditer(previous)}
                    previous_labels.discard(None)
                    if len(previous_labels) != 1:
                        continue
                    antecedents = list(HR.finditer(previous))
                    # A second estimate can carry the endpoint forward only via
                    # an explicit relative clause. A competing endpoint blocks it.
                    if len(antecedents) > 1 and not (len(antecedents) == 2 and
                            re.search(r"\), which remained[^();]+(?:\([^()]*?)?$",
                                      previous[antecedents[0].end():antecedents[1].start()], re.I)):
                        continue
                    source_form = previous_labels.pop()
                elif re.search(r"\bwhich remained\b", local, re.I):
                    source_form = _endpoint(unit[:estimates[0].start()], forms)
                if source_form not in forms:
                    continue
            if forms.get(source_form) and forms[source_form] not in quotes:
                quotes = [forms[source_form], *quotes]
            if k and not ADJUST.search(local) and not re.search(r"\b(?:or|and) the composite of\b|;[^;]+:\s*$", local, re.I):
                continue
            adjustment = _adjustment(before)
            if not adjustment:
                continue
            direct = _direct_members(adjustment, covariates)
            if not direct:
                continue
            prior_members = []
            if previous and re.search(r"\b(?:further|additional) adjustment\b", before, re.I):
                prior_words = _adjustment(previous)
                if prior_words:
                    prior_members = _direct_members(prior_words, covariates)
            if set(covariates) != set(direct + prior_members):
                continue
            start = before.rindex(adjustment)
            anchors = {"estimate": _anchor(document, unit, *hr.span()),
                       "adjustment": _anchor(document, unit, start, start + len(adjustment))}
            matches.append((quotes, {"estimate_words": hr[0], "adjustment_words": adjustment, "anchors": anchors,
                                     "direct_covariates": direct, "endpoint_label": label or source_form}))
    return _choose(document, matches)
