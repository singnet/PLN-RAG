"""Frozen relation families for cross-predicate alignment.

Two predicate heads match when their relation word falls in the same family,
their remaining content words agree, and their voice agrees. Prepositions and
auxiliaries carry no relation identity ("LinkedTo" ~ "AssociatedWith"). Passive
"...By" heads reverse argument direction and never match an active head.
"""
from functools import lru_cache
from pathlib import Path
import re

_FUNCTION = frozenset({
    "to", "with", "for", "of", "in", "on", "from", "between", "into", "at", "than",
    "is", "are", "be", "has", "have", "the", "a", "an",
})
_MODALS = frozenset({"may", "can", "could", "might", "should", "would", "must"})


@lru_cache(maxsize=1)
def _families() -> dict[str, str]:
    path = Path(__file__).with_name("relation_families.tsv")
    lemma_family: dict[str, str] = {}
    for line in path.read_text(encoding="ascii").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        family, *lemmas = line.split("\t")
        for lemma in lemmas:
            if lemma in lemma_family:
                raise ValueError(f"lemma {lemma!r} is in two families")
            lemma_family[lemma] = family
    return lemma_family


def tokens(head: str) -> tuple[str, ...]:
    if not re.fullmatch(r"[A-Za-z][A-Za-z_0-9]*", head):
        return ()
    pieces = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", head)
    pieces = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", pieces)
    return tuple(pieces.lower().replace("_", " ").split())


def _lemma(word: str) -> str:
    known = _families()
    if word in known:
        return word
    candidates = []
    if word.endswith("ies"):
        candidates.append(word[:-3] + "y")
    if word.endswith("ied"):
        candidates.append(word[:-3] + "y")
    if word.endswith("es"):
        candidates.append(word[:-2])
    if word.endswith("s"):
        candidates.append(word[:-1])
    if word.endswith("ed"):
        candidates += [word[:-2], word[:-1]]
        if len(word) > 4 and word[-3] == word[-4]:
            candidates.append(word[:-3])
    if word.endswith("ing"):
        candidates += [word[:-3], word[:-3] + "e"]
        if len(word) > 5 and word[-4] == word[-5]:
            candidates.append(word[:-4])
    for candidate in candidates:
        if candidate in known:
            return candidate
    return word


def signature(head: str, extra_scope: bool = False) -> tuple:
    """(family, residual content words, passive) or () when no family applies."""
    words = list(tokens(head))
    if extra_scope:
        if not words or words[-1] != "in":
            return ()
        words = words[:-1]
    if not words or words[0] in _MODALS:
        return ()
    passive = "by" in words
    # A trailing "in" marks an extra population argument; it is significant
    # unless the caller is explicitly matching that scoped form.
    scoped_marker = ["in"] if words[-1] == "in" else []
    core = words[:-1] if scoped_marker else words
    content = [w for w in core if w not in _FUNCTION and w != "by"] + scoped_marker
    families = _families()
    for index, word in enumerate(content):
        lemma = _lemma(word)
        if lemma in families:
            residual = tuple(_lemma(w) for i, w in enumerate(content) if i != index)
            return families[lemma], residual, passive
    return ()


def same_family(query_head: str, source_head: str, extra_scope: bool = False) -> bool:
    if query_head == source_head:
        return True
    left, right = signature(query_head), signature(source_head, extra_scope=extra_scope)
    return bool(left) and left == right
