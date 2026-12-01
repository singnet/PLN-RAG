"""Independently reconcile proof, rehearsal, training and store-off probe artifacts."""
import hashlib
import json
from pathlib import Path

D = Path(__file__).resolve().parent
T = D / "training"
def read(path):
    return json.loads(path.read_text())
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def signed(val):
    return f"{val:+.3f}"
def display(text):
    return "`" + text.strip() + "`"

def main():
    manifest = read(T/"input-manifest.json")
    for name, h in manifest["files"].items():
        assert digest(D/name)==h
    renders = read(D/"before-training.json")
    trace = read(D/"pln-trace.json")
    results = {}
    batches = {}
    for key, h in manifest["batches"].items():
        r = read(T/f"{key}-result.json")
        b = read(T/f"{key}-batch.json")
        assert h == r["update"]["kernel_input_sha256"] == b["batch_sha256"]
        assert r["update"]["adam_steps"]==1 and b["targets_per_update"]==4096
        assert r["frozen_reference"]==r["trainable_parameters"]==124439808
        assert r["reference_probe_invariant"] and len(r["trainable_by_name"])==r["changed_tensors"]==148
        assert all(len(row["token_ids"])==257 for row in b["rows"]) and len(b["rows"])==16
        results[key]=r
        batches[key]=b
    stroke="34675015"
    assert renders[stroke]["senf"]==renders[stroke]["typed_triple"]
    def proofs(arm):
        return [(q["query"],q["proofs"]) for q in trace[stroke][arm]["queries"]]
    assert proofs("senf")==proofs("typed_triple")
    assert sum(bool(q[1]) for q in proofs("senf"))==5
    def occurrences(batch,s):
        return [(idx,m["start"],m["end"]) for idx,r in enumerate(batch["rows"]) for m in r["complete_occurrences"] if m["sentence"]==s]
    def render_exposures(key,pm,arm):
        return len(occurrences(batches[key],renders[pm][arm][0]))
    sk="stroke-integration_control-0"
    control=results[sk]
    text=["# Stroke rehearsal through the Run-30 learner", "",
          "PMID 34675015 is an integration control. Both representations returned the same stage-specific proofs, rehearsal sentences and input token IDs. One full-parameter update verified the shared path. The two other papers test a change in rehearsal content.", "",
          "## Stroke trace", "",
          "The saved ischaemic stroke comparison concerns one-year all-cause mortality in non-Western men relative to Danish-born men. The initial model already included adjustment. The abstract identifies comorbidities as an additional adjustment and reports both confidence intervals.", "",
          "| Stage | Retrieved atom IDs | PeTTaChainer proof | Rendered HR (95% CI) | Complete copies in actual batch | First full copy, zero-based row and window token offsets |",
          "|---|---|---|---|---:|---|"]
    for i,(stage,ids,proof,value) in enumerate([
            ("Initial adjusted","hr1, mo1, ci1","rule_stage(hr1, mo1) and ci1","1.38 (0.92–2.08)"),
            ("Additional comorbidities","hr2, mo2, adj1, ci2","rule_adjusted(rule_stage(hr2, mo2), adj1) and ci2","0.85 (0.51–1.40)")]):
        copies=occurrences(batches[sk],renders[stroke]["senf"][i])
        row, start,end=copies[0]
        text.append(f"| {stage} | {ids} | {proof} | {value} | {len(copies)} | row {row}, [{start}, {end}) |")
    text.extend(["", "Both queries with exchanged stage estimates and both queries with reversed comparison groups returned no proof. Only the second model proved the comorbidity premise. All seven input atoms are in retrieved batch `6900bf80:s3`. Numeric PointMass values were unwrapped identically for PeTTaChainer. The renderer retained the saved precision for the confidence limits.", "",
                 *["> "+s+"\n" for s in renders[stroke]["senf"]],
                 "### Store-off stroke probes", "",
                 "The margin is the correct continuation’s mean log probability per token minus that of the other stage’s HR, in nats. A positive value favors the correct HR. Greedy text was generated for the token length of each scored answer.", "",
                 "| Requested estimate | Correct HR | Before margin | After margin | Greedy before | Greedy after |",
                 "|---|---:|---:|---:|---|---|"])
    for a,b in zip(control["before"],control["after"]):
        text.append(f'| {a["id"]} | {a["correct"]} | {signed(a["correct_minus_foil"])} | {signed(b["correct_minus_foil"])} | {display(a["greedy"])} | {display(b["greedy"])} |')
    text.extend(["","## Matched learner comparison on two source-linked intervals", "",
                 "Both projections preserve the accepted point estimate. In these two cases, neither exact confidence limit appears in the paper’s saved accepted atom strings. A narrow deterministic reader checks the directly linked clause, the relation or endpoint, the point estimate and the ordered limits before furnishing an extra premise. The same PeTTaChainer interval rule executes in both arms. The triple projection preserves all arguments and drops excerpt links. This intervention tests the availability and use of linked evidence. A triple implementation that retained and read the same links could supply the same premise.", "",
                 "| PMID | Point in both arms | Exact interval rehearsed from the SENF excerpt | Frame supplying evidence |",
                 "|---|---:|---|---|"])
    for pm in ("38907183","35818308"):
        ev,=trace[pm]["senf"]["excerpt_bindings"]
        assert ev["target"]==ev["via"] and renders[pm]["senf"]!=renders[pm]["typed_triple"]
        text.append(f'| {pm} | {ev["point"]} | {ev["lo"]}–{ev["hi"]} | `{ev["via"]}` |')
    text.extend(["","Each foil exchanges the lower and upper limits of the same study. The interval numbers do not appear in the probe prompts. Differences below are SENF minus typed triples in post-update correct-versus-foil margin. Both arms start at identical probe scores. The JSON results also give the absolute log probability, tokenization and greedy continuation for every answer.", "",
                 "| PMID and limit | Before margin | Triples after, seed 0 | SENF after, seed 0 | Difference | Triples after, seed 1 | SENF after, seed 1 | Difference |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|"])
    interval_greedy=[]
    for i in range(4):
        cells=[]
        for seed in (0,1):
            pair=[results[f"intervals-{a}-{seed}"] for a in ("typed_triple","senf")]
            assert pair[0]["before"]==pair[1]["before"]
            base=pair[0]["before"][i]
            x,y=[r["after"][i]["correct_minus_foil"] for r in pair]
            cells.extend([x,y,y-x])
            interval_greedy.extend(r["after"][i]["greedy"].strip()==base["correct"] for r in pair)
        text.append("| "+" | ".join([base["id"],signed(base["correct_minus_foil"]),*map(signed,cells)])+" |")
    text.extend(["",f"Greedy generation produced the exact requested limit on {sum(interval_greedy)}/{len(interval_greedy)} post-update probe readings across the two seeds and arms. Both arms preferred the correct limit on 2/4 questions in each seed, the same two as before training. In both studies the interval rehearsal increased preference for the lower endpoint even when asked for the upper endpoint. This gives no evidence of improved lower-versus-upper binding in this run. The seeds share the checkpoint and papers.", "",
                 "| Seed | Study | Complete point-only sentences in triples | Complete interval sentences in SENF |",
                 "|---:|---|---:|---:|"])
    for seed in (0,1):
        for pm in ("38907183","35818308"):
            n,m=(render_exposures(f"intervals-{arm}-{seed}",pm,arm) for arm in ("typed_triple","senf"))
            text.append(f"| {seed} | {pm} | {n} | {m} |")
    text.extend(["","Both arms used the same token budget, same pool draw indices and identical stated windows per seed. Longer interval sentences fit fewer complete repetitions into the numerical-result windows. Partial sentences at window boundaries also receive ordinary next-token supervision.", "",
                 "## Learner and scope", "",
                 "The executable historical Run-30 notebook selects `stated_derived` with `kind=full`. Each independent keeper started from official GPT-2 base at revision `607a30d783dfa663caf39e06633721c8d4cfcd7e`. The keeper fine-tuned all 124,439,808 parameters across 148 tensors, including the tied vocabulary embedding used for output logits. Its separate reference copy had 124,439,808 frozen parameters and identical probe scores before and after each update. All 148 keeper tensors changed in each run.", "",
                 f"Each traced update used Adam at 0.00003, gradient clipping at 1.0, a 96-EOS blank prefix, and 16 windows of 256 prediction targets (4,096 targets). Stroke training cross-entropy was {control['update']['mean_cross_entropy']:.4f} nats per target. Training ran on CPU in FP32 with two-row gradient accumulation and one optimizer step. The notebook's own verbalizer, next-token loss and probe functions ran from the pinned notebook. A literal rehearsal template preserved each scientific sentence, and a separately seeded window draw matched pool indices across arms. The experiment covers the verbal rehearsal update. Multi-night routing, daytime learning, dream distillation, delayed retention and transfer were outside this run.", "",
                 "These two interval contrasts were selected from inspected studies. They test whether a real difference in rehearsal reaches the optimizer. The store-off probes measure immediate response following one update.", "",
                 "## Reproduction", "",
                 "From the workspace root, run the following. The first command uses the local Qdrant Docker network with isolated collections. Both Qdrant readers enumerate the records using a fixed vector. This checks payload persistence and both read APIs. It does not test query ranking. The PeTTaChainer step uses the pinned container without network access.", "",
                 "```bash","bash pubmed_pilot/stroke_learner/run_retrieve.sh","bash pubmed_pilot/stroke_learner/run_pln.sh",
                 "python3 pubmed_pilot/stroke_learner/checkpoint.py",
                 "/home/bek/Desktop/projects/amharic-tts-dataset/.venv/bin/python pubmed_pilot/stroke_learner/learner.py",
                 "python3 pubmed_pilot/stroke_learner/summarize.py","```","",
                 "The learner runner checks the notebook SHA-256 and uses the local checkpoint offline. Set `RUN30_NOTEBOOK` if the historical notebook is stored outside the default Downloads folder. The manifest records PyTorch and Transformers versions. Each batch file includes all sampled token IDs, decoded rows, the blank prefix and complete-sentence positions. Each result file includes the hash of the batch passed into the notebook loss.", ""])
    for seed in (0,1):
        a,b=[batches[f"intervals-{arm}-{seed}"]["rows"] for arm in ("typed_triple","senf")]
        assert [r["pool_index"] for r in a]==[r["pool_index"] for r in b]
        assert all(x==y for x,y in zip(a,b) if x["pool"]=="stated")
    (D/"report.md").write_text("\n".join(text))
    outputs = list(T.glob("*.json")) + [D/name for name in ("before-training.json","pln-trace.json","retrieved.json","report.md","learner.py","reason.py","retrieve.py","checkpoint.py","run_retrieve.sh","run_pln.sh","summarize.py")]
    (D/"result-hashes.json").write_text(json.dumps({str(p.relative_to(D)):digest(p) for p in sorted(outputs)},indent=2)+"\n")
if __name__=="__main__":
    main()
