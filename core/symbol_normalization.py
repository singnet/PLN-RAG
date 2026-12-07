import os
import re


# Existing stores and generation tapes can request their historical vocabulary.
NORMALIZATION_VERSION = int(os.environ.get("PLNRAG_SYMBOL_NORMALIZATION_VERSION", "3"))
if NORMALIZATION_VERSION not in (2, 3):
    raise ValueError("PLNRAG_SYMBOL_NORMALIZATION_VERSION must be 2 or 3")

_IRREGULAR = {"indices": "index", "mice": "mouse", "children": "child"}
_PROTECTED_NAMES = {"united_states": "united_states", "hba1c": "hba1c", "hb_a1c": "hba1c"}

# Singular nouns that already end in "s". The suffix rules below would strip that
# "s" and invent a non-word ("diabetes" -> "diabete", "lens" -> "len",
# "species" -> "specy"), which then fails to match any external vocabulary keyed
# on real words -- ConceptNet nodes and the SENF exemplar registry both are.
# Intra-KB matching is unaffected either way, since the mangling was at least
# deterministic; this exists so symbols stay joinable with the outside world.
_SINGULAR_ENDING_IN_S = frozenset(
    {
        "diabetes",
        "lens",
        "series",
        "species",
        "news",
        "herpes",
        "rabies",
        "measles",
        "feces",
        "bias",
        "atlas",
        "canvas",
        "physics",
        "mathematics",
        "statistics",
        "economics",
        "politics",
        "ethics",
        "premises",
    }
)


def singularize(word: str) -> str:
    if NORMALIZATION_VERSION == 3:
        if word == "kinetics":
            return word
        if word in _IRREGULAR:
            return _IRREGULAR[word]
    if len(word) <= 3:
        return word
    if word in _SINGULAR_ENDING_IN_S:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("ses") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def pluralize(word: str) -> str:
    if NORMALIZATION_VERSION == 3:
        for plural, singular in _IRREGULAR.items():
            if word == singular:
                return plural
    if word.endswith("y") and len(word) > 2:
        return word[:-1] + "ies"
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    return word + "s"


def canonical_symbol(token: str, lemmatize: bool = True, protect: bool = False) -> str:
    token = token.strip()
    if not token:
        return token
    if NORMALIZATION_VERSION == 3:
        protected = _PROTECTED_NAMES.get(re.sub(r"[\s_-]+", "_", token.lower()))
        if protected:
            return protected
    token = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", token)
    token = token.replace("-", "_")
    token = re.sub(r"[^A-Za-z0-9_]", "_", token)
    token = re.sub(r"_+", "_", token).strip("_")
    token = token.lower()
    if lemmatize and token and not protect:
        token = "_".join(singularize(part) for part in token.split("_") if part)
    return token


def normalize_text(text: str) -> str:
    text = text.lower().replace("-", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())
