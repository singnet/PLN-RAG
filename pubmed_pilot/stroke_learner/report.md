# Stroke rehearsal through the Run-30 learner

PMID 34675015 is an integration control. Both representations returned the same stage-specific proofs, rehearsal sentences and input token IDs. One full-parameter update verified the shared path. The two other papers test a change in rehearsal content.

## Stroke trace

The saved ischaemic stroke comparison concerns one-year all-cause mortality in non-Western men relative to Danish-born men. The initial model already included adjustment. The abstract identifies comorbidities as an additional adjustment and reports both confidence intervals.

| Stage | Retrieved atom IDs | PeTTaChainer proof | Rendered HR (95% CI) | Complete copies in actual batch | First full copy, zero-based row and window token offsets |
|---|---|---|---|---:|---|
| Initial adjusted | hr1, mo1, ci1 | rule_stage(hr1, mo1) and ci1 | 1.38 (0.92–2.08) | 12 | row 0, [64, 113) |
| Additional comorbidities | hr2, mo2, adj1, ci2 | rule_adjusted(rule_stage(hr2, mo2), adj1) and ci2 | 0.85 (0.51–1.40) | 12 | row 0, [11, 63) |

Both queries with exchanged stage estimates and both queries with reversed comparison groups returned no proof. Only the second model proved the comorbidity premise. All seven input atoms are in retrieved batch `6900bf80:s3`. Numeric PointMass values were unwrapped identically for PeTTaChainer. The renderer retained the saved precision for the confidence limits.

> Among men with ischaemic stroke, the hazard ratio for one-year all-cause mortality in non-Western versus Danish-born men was 1.38 in the initial adjusted model (95% CI 0.92 to 2.08).

> Among men with ischaemic stroke, the hazard ratio for one-year all-cause mortality in non-Western versus Danish-born men was 0.85 after additional adjustment for comorbidities (95% CI 0.51 to 1.40).

### Store-off stroke probes

The margin is the correct continuation’s mean log probability per token minus that of the other stage’s HR, in nats. A positive value favors the correct HR. Greedy text was generated for the token length of each scored answer.

| Requested estimate | Correct HR | Before margin | After margin | Greedy before | Greedy after |
|---|---:|---:|---:|---|---|
| initial | 1.38 | +0.020 | +0.177 | `1.5` | `calculated using the` |
| additional | 0.85 | -0.068 | -0.131 | `1.5` | `1.5` |

## Matched learner comparison on two source-linked intervals

Both projections preserve the accepted point estimate. In these two cases, neither exact confidence limit appears in the paper’s saved accepted atom strings. A narrow deterministic reader checks the directly linked clause, the relation or endpoint, the point estimate and the ordered limits before furnishing an extra premise. The same PeTTaChainer interval rule executes in both arms. The triple projection preserves all arguments and drops excerpt links. This intervention tests the availability and use of linked evidence. A triple implementation that retained and read the same links could supply the same premise.

| PMID | Point in both arms | Exact interval rehearsed from the SENF excerpt | Frame supplying evidence |
|---|---:|---|---|
| 38907183 | 0.86 | 0.76–0.98 | `f17f44a1:s3:f9` |
| 35818308 | 1.098 | 1.072–1.125 | `ed3031d4:s2:f3` |

Each foil exchanges the lower and upper limits of the same study. The interval numbers do not appear in the probe prompts. Differences below are SENF minus typed triples in post-update correct-versus-foil margin. Both arms start at identical probe scores. The JSON results also give the absolute log probability, tokenization and greedy continuation for every answer.

| PMID and limit | Before margin | Triples after, seed 0 | SENF after, seed 0 | Difference | Triples after, seed 1 | SENF after, seed 1 | Difference |
|---|---:|---:|---:|---:|---:|---:|---:|
| 38907183-lower | +0.036 | +0.005 | +0.008 | +0.002 | +0.006 | +0.014 | +0.008 |
| 38907183-upper | -0.021 | -0.003 | -0.005 | -0.001 | -0.005 | -0.011 | -0.006 |
| 35818308-lower | +0.545 | +0.551 | +0.570 | +0.019 | +0.588 | +0.608 | +0.020 |
| 35818308-upper | -0.501 | -0.523 | -0.540 | -0.017 | -0.558 | -0.575 | -0.017 |

Greedy generation produced the exact requested limit on 0/16 post-update probe readings across the two seeds and arms. Both arms preferred the correct limit on 2/4 questions in each seed, the same two as before training. In both studies the interval rehearsal increased preference for the lower endpoint even when asked for the upper endpoint. This gives no evidence of improved lower-versus-upper binding in this run. The seeds share the checkpoint and papers.

| Seed | Study | Complete point-only sentences in triples | Complete interval sentences in SENF |
|---:|---|---:|---:|
| 0 | 38907183 | 33 | 22 |
| 0 | 35818308 | 34 | 20 |
| 1 | 38907183 | 48 | 30 |
| 1 | 35818308 | 52 | 32 |

Both arms used the same token budget, same pool draw indices and identical stated windows per seed. Longer interval sentences fit fewer complete repetitions into the numerical-result windows. Partial sentences at window boundaries also receive ordinary next-token supervision.

## Learner and scope

The executable historical Run-30 notebook selects `stated_derived` with `kind=full`. Each independent keeper started from official GPT-2 base at revision `607a30d783dfa663caf39e06633721c8d4cfcd7e`. The keeper fine-tuned all 124,439,808 parameters across 148 tensors, including the tied vocabulary embedding used for output logits. Its separate reference copy had 124,439,808 frozen parameters and identical probe scores before and after each update. All 148 keeper tensors changed in each run.

Each traced update used Adam at 0.00003, gradient clipping at 1.0, a 96-EOS blank prefix, and 16 windows of 256 prediction targets (4,096 targets). Stroke training cross-entropy was 2.0902 nats per target. Training ran on CPU in FP32 with two-row gradient accumulation and one optimizer step. The notebook's own verbalizer, next-token loss and probe functions ran from the pinned notebook. A literal rehearsal template preserved each scientific sentence, and a separately seeded window draw matched pool indices across arms. The experiment covers the verbal rehearsal update. Multi-night routing, daytime learning, dream distillation, delayed retention and transfer were outside this run.

These two interval contrasts were selected from inspected studies. They test whether a real difference in rehearsal reaches the optimizer. The store-off probes measure immediate response following one update.

## Reproduction

From the workspace root, run the following. The first command uses the local Qdrant Docker network with isolated collections. Both Qdrant readers enumerate the records using a fixed vector. This checks payload persistence and both read APIs. It does not test query ranking. The PeTTaChainer step uses the pinned container without network access.

```bash
bash pubmed_pilot/stroke_learner/run_retrieve.sh
bash pubmed_pilot/stroke_learner/run_pln.sh
python3 pubmed_pilot/stroke_learner/checkpoint.py
/home/bek/Desktop/projects/amharic-tts-dataset/.venv/bin/python pubmed_pilot/stroke_learner/learner.py
python3 pubmed_pilot/stroke_learner/summarize.py
```

The learner runner checks the notebook SHA-256 and uses the local checkpoint offline. Set `RUN30_NOTEBOOK` if the historical notebook is stored outside the default Downloads folder. The manifest records PyTorch and Transformers versions. Each batch file includes all sampled token IDs, decoded rows, the blank prefix and complete-sentence positions. Each result file includes the hash of the batch passed into the notebook loss.
