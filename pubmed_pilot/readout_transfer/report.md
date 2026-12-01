# Frozen SENF readout transfer on six unseen PubMed papers

**Defer the repaired readout for the next matched PLN or rehearsal-rendering pilot.** The two revisions returned identical records on both normal Qdrant paths. Each exposed 15 correct source-supported bindings out of 21 targets and 15 out of the 16 targets judged recoverable from accepted facts. There were zero gains and zero regressions. Neither stratum met the frozen condition of improvements on two distinct papers. The execution produced no new adjustment records on which to estimate the precision of the added mappings.

## Outcomes

Cells give correct / wrong / unresolved. A target is one family–covariate binding or one stage–endpoint–estimate binding for the sealed contrast.

| Stratum and denominator | Targets | Previous | Repaired |
|---|---:|---:|---:|
| Model family, all source targets | 14 | 13 / 0 / 1 | 13 / 0 / 1 |
| Model family, recoverable | 13 | 13 / 0 / 0 | 13 / 0 / 0 |
| Adjustment stage, all source targets | 7 | 2 / 0 / 5 | 2 / 0 / 5 |
| Adjustment stage, recoverable | 3 | 2 / 0 / 1 | 2 / 0 / 1 |
| Both, all source targets | 21 | 15 / 0 / 6 | 15 / 0 / 6 |
| Both, recoverable | 16 | 15 / 0 / 1 | 15 / 0 / 1 |

| PMID | Source targets | Recoverable | Previous | Repaired | What a consumer can retrieve |
|---|---:|---:|---:|---:|---|
| 41285125 | 5 | 5 | 5 / 0 / 0 | 5 / 0 / 0 | All five nature-exposure model adjustments have the same owner. Physical activity lacks a direct excerpt, but its owner entity links to the methods frame quoting the full list. |
| 40749780 | 8 | 8 | 8 / 0 / 0 | 8 / 0 / 0 | Seven fixed covariates and later age at natural menopause belong to the Cox family. The later frame shares the entity linked to the complete two-stage sentence and the time-varying covariate fact. |
| 41148145 | 1 | 0 | 0 / 0 / 1 | 0 / 0 / 1 | Other known non-dietary risk/protective factors were represented at study scope. A separate fact says the study used logistic regression. The accepted graph leaves the model-family adjustment unasserted. |
| 33983438 | 2 | 1 | 0 / 0 / 2 | 0 / 0 / 2 | The HR 1.28 fact has the study as owner, with no edge to the initial adjustment model. HR 1.16 shares the further-model entity with the two added factors. Its excerpt says “the HR” and omits the antecedent identifying breast-cancer mortality. |
| 37898163 | 3 | 0 | 0 / 0 / 3 | 0 / 0 / 3 | HOMA-IR and the fat-mass adjustments survived qualitatively. The point estimates 0.66, 0.74 and 0.80 were absent from raw generation and accepted facts. |
| 34675015 | 2 | 2 | 2 / 0 / 0 | 2 / 0 / 0 | Initial HR 1.38 and comorbidity-adjusted HR 0.85 share model entities with their respective MeasuredOutcome frames. Both carry the complete sentence for 1-year all-cause mortality in non-Western versus Danish-born men after ischaemic stroke. |

Both arms had **0 wrong endpoint joins, 0 stage swaps and 0 unsupported family assignments among the 21 target decisions**. The additional readout emitted zero supported and zero unresolved candidate records across 19 batches. There were zero additional assertions outside the target set from the repair. Five targets first failed at a missing accepted fact or relationship; one first failed at insufficient linked source evidence; zero first failed solely at connecting stored facts that already had sufficient linked evidence. The 13 successful family targets came from two adjustment lists. The two successful stage targets came from one comparison in one paper.

Two qualifications affect interpretation.

- In PMID 33983438 the graph recovers the HR 1.16 stage via the five-argument MortalityHazardRatio. Its local quote establishes both added classes and the value. A methods excerpt in another batch identifies the paper's HR endpoint, but lacks an explicit link to this particular result. Under a looser paper-level evidence rule this target could be credited to both arms, raising coverage to 16/21 overall and 16/16 recoverable. The paired difference stays zero.
- Wrong evidence links remain visible even when a numerical target is unresolved. In PMID 37898163, two functional-decline attenuation frames point to the mortality sentence and two mortality attenuation frames point to the functional-decline sentence. These are four inherited cross-endpoint evidence links in each arm. In PMID 34675015, the out-of-target point-estimate frames for 1.76, 1.30 and 0.36 also cite the sentence for the 1.38/0.85 comparison. In PMID 40749780, an extra study-level adjustment for age at last follow-up cites the covariate roster. This is an inherited unsupported adjustment at broader scope, outside the sealed family list.

## Why the repair added no bindings

The two successful family papers use a common model type with no separately named members. Their accepted adjustment frames and shared model excerpts already establish collective scope. The new family mapping requires membership evidence before emitting a record. The third family paper lost the model owner during extraction. These papers give no fresh opportunity to assess the precision of a new explicit multi-member family record.

The mortality papers with numeric facts used MortalityHazardRatio/5 or AdjustedMortalityHazardRatio/5, sometimes with a separate MeasuredOutcome/2. The frozen new stage mapper accepts two forms of HazardRatio/3. The independent recoverability audit counts the alternate expressions. The two complete stroke bindings already worked through ordinary frames. The breast-cancer example identifies a candidate for further development of evidence selection and mapping. Five-argument predicate support alone would still leave its cross-sentence endpoint evidence to resolve.

## Selection, integrity and reproduction

The extraction base was `80191c18702a44341848a002995c539e53bfe384`. Both repair modules and their supporting implementation files matched the November 30 freeze manifest. The four inspected development papers and prior pilot/search IDs were excluded. The frozen original family search returned zero non-excluded candidates. Before generation, a separately sealed family query retained the same eligibility criteria, three-paper stop and 30-paper screening cap. The first eligible family papers were ranks 1, 2 and 7 in the supplement. Stage papers were ranks 1, 3 and 4 in the original search. The six whole abstracts and 21 expected targets with exact supporting offsets were sealed at 09:36:16 UTC on December 1, 2026. Scoring was an unblinded Codex assessment of the accepted facts and stored evidence.

Each paper had one capture attempt. All 19 batches completed. The experiment used 19 Kimi responses, with provider-reported cost of $1.465625494. Both deterministic replay arms and the audit-only checker used zero model calls. The collective extraction hint stayed off. Independent vector search and actual-root branch retrieval returned identical records for every paper and arm. The complete v7 payload, text and accepted facts matched across arms and passed normal recall revalidation. This preserved **332 accepted atoms, 367 frames and 938 role assignments**, including unrelated frames. A fixed vector retrieved every batch in each isolated collection, so the comparison does not measure search ranking.

Reproduce from the workspace root with the pinned image and the local Qdrant network running.

```bash
bash pubmed_pilot/readout_transfer/replay.sh previous > /tmp/senf-previous.jsonl
bash pubmed_pilot/readout_transfer/replay.sh repaired > /tmp/senf-repaired.jsonl
cmp /tmp/senf-previous.jsonl pubmed_pilot/readout_transfer/previous.jsonl
cmp /tmp/senf-repaired.jsonl pubmed_pilot/readout_transfer/repaired.jsonl
python3 -B pubmed_pilot/readout_transfer/verify.py
python3 -B pubmed_pilot/readout_transfer/score.py
```

[Protocol](protocol.md) · [Supplemental search freeze](supplement-freeze.json) · [Sealed source targets](inventory.json) · [Target-by-target scores](per-target.tsv) · [Quoted support, original atoms and frame roles per target](scored-targets.json) · [Retrieval hashes and collateral counts](comparison.json) · [Capture and scoring method](method.md)
