"""Replay offline semantic annotations against ground assertions in read-only captures."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent
sys.path.insert(0, str(PILOT / "adjustment_membership"))
from blind import build

DEV = ["39227021", "39423936", "37744485"]


def read(path):
    return json.loads(path.read_text())


def source_inputs(stage):
    base = PILOT / ("scope_followup" if stage == "development" else "adjustment_membership")
    corpus = [json.loads(line) for line in (base / "fresh.jsonl").read_text().splitlines()]
    return [(s, base / "fresh" / ("candidate" if stage == "development" else "frozen") / s["pmid"])
            for s in corpus if stage != "development" or s["pmid"] in DEV]


def witnesses(source, notes):
    out = {}
    for key, passages in notes["passages"].items():
        assert passages
        out[key] = []
        for quote in passages:
            start = source.index(quote)
            assert quote and source.count(quote) == 1
            out[key].append(dict(quote=quote, start=start, end=start+len(quote)))
    return out


def decision(owner, value, card):
    # Each row represents one source reading. One or more passages may be required.
    for outcome, section in [("admit", "bindings"), ("unresolved", "ambiguous"), ("flag", "limits")]:
        for row in card.get(section, []):
            if (owner in row["owners"] and (value in row["values"] or "*" in row["values"])):
                if outcome == "admit":
                    assert "*" not in row["values"] and row["kind"] in ("member", "class")
                return outcome, row
    return "unresolved", {"reason":"no licensed binding or documented exclusion", "refs":[], "kind":"unresolved"}


def run(stage):
    cards = read(HERE / (stage + "-cards.json"))
    studies = {}
    for source, root in source_inputs(stage):
        pmid = source["pmid"]
        card = cards[pmid]
        evidence = witnesses(source["text"], card)
        groups, other = {}, []
        for item in build(root).values():
            term = item["term"]
            if "AdjustedFor" not in term:
                continue
            match = re.fullmatch(r"\(AdjustedFor ([^()\s$]+) ([^()\s$]+)\)", term)
            if not match:
                other.append(term)
                continue
            owner, value = [card.get(key, {}).get(v, v) for key, v in zip(("owner_aliases","value_aliases"), match.groups())]
            groups.setdefault((owner, value), []).append(item)
        results = []
        for (owner, value), items in sorted(groups.items()):
            outcome, row = decision(owner, value, card)
            quotes = [q for ref in row["refs"] for q in evidence[ref]]
            frames = {}
            for item in items:
                for fid, saved in item["frames"].items():
                    excerpt = saved["excerpt"]
                    frames[fid] = {**saved, "span_missing": excerpt is None,
                                   "supports_claim": bool(outcome == "admit" and excerpt and quotes and
                                                          all(q["quote"] in excerpt for q in quotes))}
            results.append(dict(owner=owner,value=value,decision=outcome,reason=row["reason"],kind=row["kind"],
                                passages=quotes,terms=[x["term"] for x in items],raw=any(x["raw"] for x in items),
                                accepted=any(x["accepted"] for x in items),frames=frames))
        studies[pmid] = dict(claims=results, outside_primary=other)
    assert set(cards) == set(studies)
    return studies


if __name__ == "__main__":
    stage = sys.argv[1]
    assert stage in ("development", "audit")
    print(json.dumps(run(stage), ensure_ascii=False, indent=2))
