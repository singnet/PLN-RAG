"""Resolve display wording in the source without altering stored atoms or roles."""
import re

from core.symbol_normalization import canonical_symbol


def filler_surface(record, frame, role, symbol):
    source = record["nl"]
    filler = role["filler"]
    mentions = record["senf"]["mentions"]
    if filler["type"] == "entity_ref":
        for mention in mentions:
            if (mention["mention_id"] == filler["mention_id"] and
                    mention["entity_id"] == filler["entity_id"] and mention["char_span"]):
                a, b = (mention["char_span"][key] for key in ("start", "end"))
                if source[a:b] == mention["surface"]:
                    return source[a:b]
    if filler["type"] == "kind_ref":
        # Older payloads contain "indice". Match only a contiguous phrase
        # within a source unit and preserve the actual source characters.
        target = symbol.removesuffix("_indice") + "_index" if symbol.endswith("_indice") else symbol
        width = len(target.split("_"))
        found = set()
        # A unique wording in this record can be used for display. It does
        # not establish that the surrounding sentence entails this relation.
        for unit in record["senf"]["source_units"]:
            words = list(re.finditer(r"\b[\w-]+\b", unit["text"]))
            for i in range(len(words) - width + 1):
                phrase = unit["text"][words[i].start():words[i + width - 1].end()]
                if canonical_symbol(phrase) == target:
                    found.add(phrase)
        if len(found) == 1:
            return found.pop()
    return symbol.replace("_", " ")
