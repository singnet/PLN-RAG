"""Verb-sense overlap for ordered relation names. Trailing modifiers retain their meaning."""
from functools import lru_cache
from pathlib import Path
import re


RETRIEVAL_THRESHOLD = 0.5


@lru_cache(maxsize=1)
def _verb_senses():
    path = Path(__file__).with_name("lexicon") / "wordnet31-verbs.tsv"
    with path.open(encoding="ascii") as data:
        return {word: frozenset(ids.split()) for line in data if not line.startswith("#")
                for word, ids in [line.rstrip().split("\t")]}


def _present_lemma(word):
    senses = _verb_senses()
    if word in senses:
        return word
    # Only active present-tense inflection. Passive or past forms can change
    # direction. Multiple dictionary-supported base forms are ambiguous.
    options = set()
    for ending, replacement in (("ies", "y"), ("es", ""), ("s", "")):
        if word.endswith(ending):
            candidate = word[:-len(ending)] + replacement
            if candidate in senses:
                options.add(candidate)
    return options.pop() if len(options) == 1 else None


@lru_cache(maxsize=8192)
def tokens(head):
    if not re.fullmatch(r"[A-Za-z][A-Za-z_0-9]*", head):
        return ()
    pieces = re.sub(r"([A-Z])([A-Z][a-z])", r"\1 \2", head)
    pieces = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", pieces)
    return tuple(pieces.lower().replace("_", " ").split())


@lru_cache(maxsize=16384)
def similarity(query, source, extra_scope=False):
    q, s = tokens(query), tokens(source)
    if extra_scope:
        if not s or s[-1] != "in":
            return 0.0
        s = s[:-1]
    if not q or not s or q[1:] != s[1:]:
        return 0.0
    a, b = _present_lemma(q[0]), _present_lemma(s[0])
    if not a or not b:
        return 0.0
    left, right = _verb_senses()[a], _verb_senses()[b]
    return len(left & right) / len(left | right)
