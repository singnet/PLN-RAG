"""Verify completed development captures and summarize structural counts."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent / "PLN-RAG"
sys.path.insert(0, str(REPO))

from benchmark_replay import content_hash
from core.senf.types import senf_from_payload


def read(path):
    return json.loads(path.read_text())


def require(ok, location):
    if not ok:
        raise ValueError(f"Capture integrity check failed: {location}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run_directory", nargs="?", type=Path,
                     default=ROOT / "runs" / "baseline-dev")
    cli.add_argument("--source-revision", help="Verify recorded file hashes against a committed snapshot")
    args = cli.parse_args()
    out = args.run_directory
    corpus = ROOT / "corpus.jsonl"
    proto = read(out / "protocol.json")
    require(sha256(corpus.read_bytes()).hexdigest() == proto["corpus_sha256"], corpus)
    for name, expected in proto["source_sha256"].items():
        source = (subprocess.check_output(["git", "-C", str(REPO), "show",
                                          f"{args.source_revision}:{name}"])
                  if args.source_revision else (REPO / name).read_bytes())
        require(sha256(source).hexdigest() == expected, name)
    rows = [json.loads(line) for line in corpus.read_text().splitlines()]
    with (ROOT / "manifest.tsv").open() as stream:
        manifest = list(csv.DictReader(stream, delimiter="\t"))
    require(len(rows) == len(manifest) and all(
        all(row[k] == v for k, v in selection.items())
        for row, selection in zip(rows, manifest)
    ), "corpus and manifest")
    dev = {r["pmid"]: r for r in rows if r["split"] == "development"}
    papers = {}
    signatures = Counter()
    paper_ids = defaultdict(set)
    totals = Counter()
    require({p.name for p in out.iterdir() if p.is_dir()} <= set(dev), "unexpected paper directory")
    for pmid, row in dev.items():
        marker = out / pmid / "complete.json"
        if not marker.exists():
            continue
        attempt = marker.parent / read(marker)["attempt"]
        trace = read(attempt / "ingest.json")
        tape = read(attempt / "generation.json")
        calls = tape["calls"]
        require(trace["complete"] and trace["split"] == "development" and
                pmid == trace["pmid"] == tape["metadata"]["pmid"] and
                row["text_sha256"] == sha256(row["text"].encode()).hexdigest() ==
                trace["text_sha256"] == tape["metadata"]["text_sha256"], pmid)
        require(all(c["case_id"] == pmid and c["phase"] == "ingest"
                    and c["parser"] == "canonical_senf_pln" and c["call_index"] == i
                    and content_hash(c["context"]) == c["context_sha256"]
                    for i, c in enumerate(calls)), f"{pmid} tape")
        counts = Counter(calls=len(calls), batches=len(trace["batches"]),
                         generated_atoms=sum(len(c["statements"]) for c in calls))
        cursor = 0
        accepted = []
        for b in trace["batches"]:
            require(b["generation_start"] == cursor and
                    cursor < b["generation_stop"] <= len(calls), f"{pmid} call boundaries")
            cursor = b["generation_stop"]
            if "responses" in b:
                responses = b["responses"]
                counts["batches_with_billing_metadata"] += int(bool(responses))
                counts["responses_observed"] += len(responses)
                for response in responses:
                    cost = response["provider_cost_usd"]
                    if cost is not None:
                        counts["responses_with_provider_cost"] += 1
                        counts["sum_known_provider_cost_usd"] += cost
            accepted.extend(b["accepted_atoms"])
            counts["parser_atoms"] += len(b["parser_atoms"])
            payload = b["senf"]
            if payload is None:
                counts["batches_without_payload"] += 1
                continue
            require(senf_from_payload(payload) is not None, f"{pmid} SENF decode")
            counts["payloads"] += 1
            for frame in payload["frames"]:
                counts["frames"] += 1
                roles = frame["roles"]
                if any(re.fullmatch(r"Arg\d+", r["name"]) for r in roles):
                    counts["positional_frames"] += 1
                    signature = (frame["predicate_head"], len(roles))
                    signatures[signature] += 1
                    paper_ids[signature].add(pmid)
        require(cursor == len(calls) and accepted == trace["result"]["atoms"] and
                counts["batches"] == trace["result"]["parser_calls"], f"{pmid} ingest reconciliation")
        counts["accepted_atoms"] = len(accepted)
        counts["rejected_atoms"] = trace["result"]["rejected_count"]
        counts["ingest_seconds"] = round(trace["elapsed_seconds"], 2)
        papers[pmid] = dict(counts)
        totals.update(counts)
    print(json.dumps({"verified": len(papers), "expected": len(dev), "totals": totals,
                      "positional_predicates": [{"predicate": h, "arity": a, "frames": n,
                                                 "papers": len(paper_ids[h, a])}
                                                for (h, a), n in signatures.most_common()],
                      "papers": papers}, indent=2))


if __name__ == "__main__":
    main()
