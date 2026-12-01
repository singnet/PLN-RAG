"""Regenerate case-level scores and verify the capture, source and proof manifests offline."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from score import D, packet, read, sha

P = D.parent


def write(name, data):
    (D / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def summarize():
    for name, digest in read(D / "freeze.json")["files"].items():
        assert sha(P.parent / name) == digest, name
    for name, digest in read(D / "seal.json")["hashes"].items():
        assert sha(D / name) == digest, name
    inventory = {r["pmid"]:r for r in read(D / "inventory.json")}
    judgments = read(D / "judgments.json")
    review = read(D / "trace-review.json") if (D / "trace-review.json").exists() else {}
    rows = []
    totals = defaultdict(lambda: defaultdict(int))
    captures = []
    for result in judgments:
        p, arm = result["pmid"], result["arm"]
        root = D / "fresh" / arm / p
        attempt = root / read(root / "complete.json")["attempt"]
        trace = read(attempt / "ingest.json")
        tape = read(attempt / "generation.json")
        assert trace["complete"] and trace["text_sha256"] == inventory[p]["text_sha256"]
        assert tape["metadata"]["text_sha256"] == trace["text_sha256"]
        frames, links = packet(root)
        corrections = review.get(p + "/" + arm, {})
        fields = {**result["semantic"], **corrections.get("semantic", {})}
        flags = ["correct", "generic", "wrong", "other"]
        ids = set(i for k in flags for i in fields[k])
        assert ids <= frames.keys()
        cited = {j["id"] for j in result["links"] if j["support"]}
        for key, value in corrections.get("citation", {}).items():
            if value:
                cited.add(key)
            else:
                cited.discard(key)
        assert all(links[i] for i in cited)
        group = "limited passage" if inventory[p]["input"] == "passage" else inventory[p]["scope"]
        row = dict(pmid=p, group=group, arm=arm, positive=int(bool(fields["correct"])),
                   wrong_analysis=int(bool(fields["wrong"])), omitted=int(not ids),
                   generic_only=int(bool(fields["generic"]) and not fields["correct"]),
                   unsupported_covariate_frames=len(corrections.get("unsupported_covariate_frames", [])),
                   sentence_support=int(bool(cited & ids)), bound_and_supported=int(bool(cited & set(fields["correct"]))))
        totals[group + "/" + arm]["targets"] += 1
        for key, value in list(row.items())[3:]:
            totals[group + "/" + arm][key] += value
        rows.append(row)
        captures.append(dict(pmid=p, arm=arm, batch_count=len(trace["batches"]), frames=len(frames),
                             missing_payloads=sum(not b.get("senf") for b in trace["batches"]),
                             attempts=len(list(root.glob("*/ingest.json"))), capture_sha256=sha(attempt / "ingest.json"),
                             generation_sha256=sha(attempt / "generation.json")))
    assert len(rows) == 2 * len(inventory) == len({(r["pmid"],r["arm"]) for r in rows})
    for p in inventory:
        def batches(arm):
            root = D / "fresh" / arm / p
            return [b["text_units"] for b in read(root / read(root / "complete.json")["attempt"] / "ingest.json")["batches"]]
        assert batches("baseline") == batches("candidate")
    a,b = (read(D / "fresh" / arm / "protocol.json") for arm in ("baseline","candidate"))
    assert not a["settings"]["senf_analysis_scope_hints"] and b["settings"]["senf_analysis_scope_hints"]
    a["settings"]["senf_analysis_scope_hints"] = True
    assert a == b
    assert len(read(D / "count-regressions.json")["closed"]) == 4
    assert len(read(D / "count-regressions.json")["extraction_open"]) == 2
    assert all([q["proof"] for q in v["outcomes"]] == [True, False, True] for v in read(D / "matched-pln.json")["arms"].values())
    with (D / "study.tsv").open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    write("totals.json", totals)
    write("capture-audit.json", captures)


if __name__ == "__main__":
    summarize()
