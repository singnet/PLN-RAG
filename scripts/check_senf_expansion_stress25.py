"""Run the general-query regression gate on an existing and a proposed SENF registry."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmark_grading import ArtifactSchemaError
from config import Settings
from core.senf.role_registry import load_registry
from core.statement_validation import parse_expression
from scripts.compare_query_policies import _ingest_signature, _proof_conclusions, _rows_by_id

ARM = "canonical_senf_pln"
SUITE = ROOT / "data/benchmarks/stress25_v1.json"
GOLD = ROOT / "data/benchmarks/stress25_v1_gold.json"
SUITE_SHA = "bf806e4317deb05ec499adf8280ac4e20903d7da8cf619fe585f11fe23b49e11"
GOLD_SHA = "4aabb1f387a21518611adbc679627ce7a282793d78567cc8ee06744bb4ddd34f"
SETTINGS = {
    "SENF_ROLE_EXPANSION_ENABLED": "false",
    "ANSWER_GENERATION_ENABLED": "false", "SENF_FEATURE_PROVIDER": "none",
    "SENF_WEAVE_ENGINE": "beam", "SENF_EMIT_BRIDGE_ATOMS": "false",
    "SENF_COUNTERFACTUAL_ENABLED": "false", "QUERY_EXECUTION_POLICY": "ranked_first_proof",
    "SENF_USE_VECTOR_CONTEXT": "true", "SENF_EXEMPLAR_ENABLED": "true",
    "SENF_ROLE_REGISTRY_HISTORY": "[]", "QUERY_FALLBACK_ENABLED": "true",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validated_rows(report, ids, tape_sha, registry_sha):
    check(report["valid"] is True and not report["validity_warnings"], "Invalid benchmark report")
    check(report["suite"] == "stress25_v1" and report["mode"] == "isolated"
          and report["active_parsers"] == [ARM] and report["case_count"] == len(ids),
          "Wrong benchmark, mode, parser or case count")
    tape = report["generation_tape"]
    check(tape["mode"] == "replay" and tape["sha256"] == tape_sha, "Unexpected generation tape")
    runs = tape["parser_runs"]
    check(len(runs) == len(ids) and {r["case_id"] for r in runs} == set(ids), "Incomplete tape replay")
    for run in runs:
        check(run["parser"] == ARM and run["calls"] > 0 and run["context_mismatches"] == 0
              and run["repeated_calls"] == 0 and not run["unconsumed_calls"]
              and not run["feature_calls"] and not run["unconsumed_feature_calls"],
              f"Generation drift on {run['case_id']}")
    check(sum(r["calls"] for r in runs) == tape["captured_calls"], "Tape call count mismatch")
    rows = _rows_by_id(report["parsers"][ARM], ARM)
    check(set(rows) == set(ids), "Incomplete or unexpected set of cases")
    for case_id, row in rows.items():
        check(not row.get("error") and type(row["answer_correct"]) is bool
              and type(row["proof_found"]) is bool and row["role_registry_sha256"] == registry_sha,
              f"Ungraded case, case error or wrong loaded registry on {case_id}")
        e2e = row["end_to_end"]
        check(e2e["ingest"] and all(r["status"] == "success" and not r["error"] for r in e2e["ingest"])
              and e2e["query"].get("senf") and e2e["query"]["query_status"] != "error",
              f"Ingest or SENF query failure on {case_id}")
    return rows


def occurrences(expr, signatures):
    if not isinstance(expr, list) or not expr:
        return 0
    hit = isinstance(expr[0], str) and (expr[0], len(expr) - 1) in signatures
    return int(hit) + sum(occurrences(child, signatures) for child in expr[1:])


def compare(baseline, candidate, ids, signatures):
    cases = {}
    for key in ids:
        old, new = baseline[key], candidate[key]
        check(old["case"] == new["case"], f"Different inputs for {key}")
        old_query, new_query = [r["end_to_end"]["query"] for r in (old, new)]
        exposure = {}
        for arm, row in (("baseline", old), ("candidate", new)):
            bodies = [parse_expression(a)[2] for part in row["end_to_end"]["ingest"] for a in part["atoms"]]
            exposure[arm] = {f"{head}/{arity}": sum(occurrences(body, {(head, arity)}) for body in bodies)
                             for head, arity in sorted(signatures)}
        cases[key] = {
            "answer_before": old["answer_correct"], "answer_after": new["answer_correct"],
            "proof_before": old["proof_found"], "proof_after": new["proof_found"],
            "expected_proof": old["case"]["expected_proof"],
            "score_before": old["answer_score"], "score_after": new["answer_score"],
            "query_before": old_query["executed_query"], "query_after": new_query["executed_query"],
            "conclusions_before": _proof_conclusions(old), "conclusions_after": _proof_conclusions(new),
            "ingest_changed": _ingest_signature(old) != _ingest_signature(new),
            "new_signature_occurrences_in_baseline_ingest": sum(exposure["baseline"].values()),
            "signature_occurrences_in_accepted_ingest": exposure,
        }
    previously_correct = [k for k, c in cases.items() if c["answer_before"]]
    losses = [k for k in previously_correct if not cases[k]["answer_after"]]
    gains = [k for k, c in cases.items() if c["answer_after"] and not c["answer_before"]]
    proof_regressions = [k for k, c in cases.items() if c["expected_proof"] is not None
                         and c["proof_before"] == c["expected_proof"] and c["proof_after"] != c["expected_proof"]]
    return {
        "decision": "regression" if losses or proof_regressions else ("pass" if previously_correct else "inconclusive"),
        "baseline_correct": previously_correct, "retained": [k for k in previously_correct if k not in losses],
        "lost_answers": losses, "gained_answers": gains, "gold_proof_regressions": proof_regressions,
        "changed_executed_queries": [k for k, c in cases.items() if c["query_before"] != c["query_after"]],
        "changed_proof_conclusions": [k for k, c in cases.items() if c["conclusions_before"] != c["conclusions_after"]],
        "cases": cases,
    }


def replay_environment(model):
    # Resolve deployment-specific service endpoints before isolating benchmark settings.
    local = Settings(openai_api_key="offline")
    app_keys = {name.upper() for name in Settings.model_fields}
    env = {k: v for k, v in os.environ.items() if k.upper() not in app_keys}
    return {**env, **SETTINGS, "PLNRAG_BENCHMARK_IGNORE_DOTENV": "1",
            "QDRANT_URL": local.qdrant_url, "OLLAMA_URL": local.ollama_url,
            "OLLAMA_MODEL": local.ollama_model, "OPENAI_MODEL": model, "OPENAI_API_KEY": "offline"}


def run_arm(label, registry, args, env):
    folder = args.output / label
    folder.mkdir()
    # Both processes inherit the same environment. The registered file is the experimental treatment.
    subprocess.run([sys.executable, "benchmark_parsers.py", "--suite-file", str(SUITE),
                    "--gold-file", str(GOLD), "--mode", "isolated", "--parsers", ARM,
                    "--replay-generation-tape", str(args.tape), "--expected-generation-tape-sha256", args.tape_sha256,
                    "--output-dir", str(folder), "--progress"], cwd=ROOT,
                   env={**env, "SENF_ROLE_REGISTRY_PATH": str(registry or "")}, check=True)
    path, = folder.glob("parser_benchmark_*.json")
    return path, json.loads(path.read_text())


def registry_delta(candidate, baseline, baseline_hash):
    if candidate.proposal:
        check(candidate.proposal.base_registry_sha256 == baseline_hash, "Supply the exact baseline registry used to draft this expansion")
    entries = {(entry.predicate, entry.arity): entry for entry in candidate.entries}
    if baseline:
        for entry in baseline.entries:
            key = (entry.predicate, entry.arity)
            check(entries.pop(key, None) == entry, f"Expansion removes or redefines {key}")
    check(bool(entries), "Candidate must add at least one signature")
    return set(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--baseline", type=Path, help="currently active registry file; omit for inherited roles")
    parser.add_argument("--tape", required=True, type=Path, help="compatible local frozen generation tape")
    parser.add_argument("--tape-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path, help="new directory for reports and decision.json")
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.tape = args.tape.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        check(digest(SUITE) == SUITE_SHA and digest(GOLD) == GOLD_SHA, "Stress25 suite or gold changed")
        check(digest(args.tape) == args.tape_sha256, "Tape hash mismatch")
        ids = [row["case_id"] for row in json.loads(SUITE.read_text())["cases"]]
        check(len(ids) == len(set(ids)) == 25, "Expected all 25 Stress25 cases")
        candidate, new_hash = load_registry(args.candidate)
        old_hash = None
        baseline = None
        if args.baseline:
            baseline, old_hash = load_registry(args.baseline)
        signatures = registry_delta(candidate, baseline, old_hash)
        # Pin the exact files for both arms before executing either one.
        for name, path, expected in (("candidate", args.candidate, new_hash), ("baseline", args.baseline, old_hash)):
            if path:
                snapshot = args.output / (name + "-registry.json")
                snapshot.write_bytes(path.read_bytes())
                check(digest(snapshot) == expected, "Registry changed during snapshot")
                setattr(args, name, snapshot)
        model = json.loads(args.tape.read_text())["metadata"]["openai_model"]
        env = replay_environment(model)
        raw = {}
        indexed = {}
        for label, sha in (("baseline", old_hash), ("candidate", new_hash)):
            path, report = run_arm(label, getattr(args, label), args, env)
            indexed[label] = validated_rows(report, ids, args.tape_sha256, sha)
            raw[label] = {"path": str(path.relative_to(args.output)), "sha256": digest(path),
                          "registry_sha256": sha, "generation_calls_replayed": report["generation_tape"]["captured_calls"]}
        result = compare(indexed["baseline"], indexed["candidate"], ids, signatures)
        result.update(added_signatures=sorted(signatures), reports=raw, suite_sha256=SUITE_SHA,
                      gold_sha256=GOLD_SHA, tape_sha256=args.tape_sha256, tape_model=model,
                      settings=SETTINGS)
    except (OSError, ValueError, KeyError, TypeError, ArtifactSchemaError, subprocess.CalledProcessError) as exc:
        result = {"decision": "inconclusive", "reason": str(exc)}
    write(args.output / "decision.json", result)
    print(result["decision"], args.output / "decision.json")
    return {"pass": 0, "regression": 1, "inconclusive": 2}[result["decision"]]


if __name__ == "__main__":
    raise SystemExit(main())
