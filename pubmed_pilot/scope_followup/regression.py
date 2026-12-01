"""Replay count evidence against stored atoms, and compare two PLN fact decoders."""
from copy import deepcopy
import json
from pathlib import Path
import sys

D = Path(__file__).resolve().parent
P = D.parent
sys.path.insert(0, "/app")
from core.senf.extractor import SENFExtractor
from core.senf.exemplars import score_exemplars
from core.senf.types import senf_to_payload, senf_from_payload
from core.statement_validation import parse_expression, render_expression
from pettachainer.pettachainer import PeTTaChainer


def read(path):
    return json.loads(path.read_text())


def save(name, obj):
    (D / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def excerpt(frame, record):
    span = frame["clause_span"]
    if span is None:
        return None
    unit = next(u for u in record["source_units"] if u["source_unit_id"] == frame["context"]["source_unit_id"])
    assert span == unit["char_span"]
    passage = frame["source_text"][span["start"]:span["end"]]
    assert passage == unit["text"]
    return passage


def counts():
    targets = read(P / "analysis_scope/linker-backlog.json")
    changes = []
    audited = 0
    for pmid in sorted({t["pmid"] for t in targets}):
        root = P / "count_provenance/capture" / pmid
        batches = read(root / read(root / "complete.json")["attempt"] / "ingest.json")["batches"]
        for i, batch in enumerate(batches, 1):
            old = batch["senf"]
            if not old:
                continue
            # Historical capture used the count baseline. Keep its actual role dictionary.
            assert set(old["source_atoms"]) <= {" ".join(a.split()) for a in batch["accepted_atoms"]}
            senf = SENFExtractor(role_registry="pubmed_count_base").extract(
                old["sentence_id"], " ".join(batch["text_units"]), old["source_atoms"])
            new = senf_to_payload(score_exemplars(senf))
            assert senf_from_payload(new) is not None
            restored = deepcopy(new)
            for j, (before, after) in enumerate(zip(old["frames"], new["frames"], strict=True), 1):
                audited += 1
                if before == after:
                    continue
                issue = f"LINK-{pmid}-F{i}.{j}"
                target = next(t for t in targets if t["issue"] == issue)
                passage = excerpt(after, new)
                assert excerpt(before, old) == target["stored_excerpt"]
                assert all(s["quote"] in passage for s in target["supporting_sources"])
                assert set(target["accepted_atoms"]) <= set(batch["accepted_atoms"])
                r = restored["frames"][j - 1]
                for field in ("clause_span", "frame_span"):
                    r[field] = before[field]
                r["context"]["source_unit_id"] = before["context"]["source_unit_id"]
                changes.append(dict(**{**target, "status":"closed by inspected replay"}, supporting_excerpt=passage,
                                    roles=after["roles"], unit_id=after["context"]["source_unit_id"], span=after["clause_span"]))
            assert old == restored
    assert {r["issue"] for r in changes} == {r["issue"] for r in targets}
    save("count-regressions.json", dict(frames_compared=audited, closed=changes,
                                        extraction_open=read(P / "analysis_scope/extraction-backlog.json")))


def reasoning():
    packet = read(P / "analysis_scope/audit/36014818.json")
    rule = "(: analysis_adjustment_rule (Implication (Premises (AdjustedFor $analysis $covariate)) (Conclusions (ReportsAdjustment $analysis $covariate))) (STV 1 1))"
    queries = [("supplementary_analysis", "body_mass_index", True),
               ("adjusted_linear_regression_analysis", "body_mass_index", False),
               ("adjusted_linear_regression_analysis", "sociodemographic_characteristic", True)]
    results = {}
    for arm in ("typed_triple", "senf"):
        engine = PeTTaChainer()
        premises = []
        for fid, f in packet["frames"].items():
            if f["clause"] != "fact" or f["predicate"] != "AdjustedFor" or not f["polarity"] or f["modality"]:
                continue
            ref, = f["atoms"]
            atom = packet["atoms"][ref]
            _, name, term, truth = parse_expression(atom)
            if arm == "typed_triple":
                relation, head, tail = term
            else:
                roles = dict(zip(f["roles"], f["fillers"], strict=True))
                relation, head, tail = f["predicate"], roles["AnalysisSource"], roles["Covariate"]
            fact = render_expression([":", name, [relation, head, tail], truth])
            assert fact == atom
            engine.add_atom(fact)
            premises.append(dict(frame=fid, fact=fact, excerpt=f["excerpt"]))
        engine.add_atom(rule)
        outcomes = []
        for analysis, covariate, expected in queries:
            query = f"(: $proof (ReportsAdjustment {analysis} {covariate}) $tv)"
            proofs = [str(x) for x in (engine.query(query, timeout_sec=10) or [])]
            outcomes.append(dict(query=query, expected=expected, proof=bool(proofs), traces=proofs))
        results[arm] = dict(premises=premises, outcomes=outcomes)
    assert results["typed_triple"]["premises"] == results["senf"]["premises"]
    save("matched-pln.json", dict(pmid="36014818", rule=rule, arms=results))
    assert all(row["proof"] == row["expected"] for r in results.values() for row in r["outcomes"])


if __name__ == "__main__":
    counts()
    reasoning()
