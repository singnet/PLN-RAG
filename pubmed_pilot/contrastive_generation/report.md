# Contrastive examples for Kimi NL-to-PLN on six fresh PubMed abstracts

**Revise the examples and keep them opt-in.** The inherited DSPy program produced 23 correct bindings out of 30 sealed source targets. Appending six demonstrations produced 24. Three gains came from one covariate list in one paper. Two losses came from calling an initial estimate “unadjusted” in another paper. Distinct unsupported bindings rose from six to seven. The frozen advancement rule required gains on at least two papers without increased overstatement.

## What changed in the generation prompt

The active generator was DSPy 3.1.3's canonical NL-to-PLN program, loaded from `data/simba_canonical_pln.json` at `80191c18702a44341848a002995c539e53bfe384`. Its 12 demonstrations produced 26 chat messages per call. The candidate appended six synthetic examples to that same predictor and produced 38 messages. The signature, instructions and first 12 examples were identical. Each added pair varies one contrast: two endpoints exchanging values across stages, a shared model family versus individually assigned covariates, and a qualified adjustment class versus an explicit reference to members. The experiment uses the existing optional program-path setting.

Both arms used Kimi K3 on OpenRouter, four text units per batch with a 2,000-character cap, the analysis-scope hint on, collective hint off, the expanded count registry, beam alignment, and the inherited sentence linker and readout. Temperature and maximum output tokens used the historical provider defaults. Each arm generated its own prior-fact context in an isolated store. The two normal Qdrant retrieval paths returned the same stored records. The evidence checker made zero calls. Historical prompts were reconstructed from captures and the pinned ChatAdapter. Fresh captures contain the messages actually sent, model response IDs, raw response text, usage, accepted atoms, frames and retrieved records.

### What Kimi saw in the five earlier extraction misses

| Development PMID | Targets | Visibility to the generation call | First loss |
|---|---:|---|---|
| 41148145 | 1 | Call 1 directly contained both the logistic-model sentence and “after adjusting for other known non-dietary risk/protective factors.” | The adjustment was generated with a study owner. A separate method fact did not connect it to the models. |
| 33983438 | 1 | Call 3 contained breast-cancer mortality, 1.28 and the sociodemographic and county-level adjustment in one sentence. Earlier context and an adjacent sentence identified the comparison. The later 1.16 estimate arrived in the next batch. | Kimi put the 1.28 estimate on the study and the covariates on a model without connecting them. The 1.16 supporting-excerpt failure is the separate historical linker case. |
| 37898163 | 3 | Call 3 contained the basic covariates, functional-decline odds ratios and all three mortality HRs in its four source units. | Kimi omitted the mortality estimates 0.66, 0.74 and 0.80 in raw generation. |

The settings allowed all five individual bindings to be expressed. The breast-cancer example does illustrate a batching limit for comparing both stages within one call. The paired experiment kept batching fixed. Exact development inputs, context, raw statements and accepted expressions are in [development-trace.json](development-trace.json) and [development-rendered.json.gz](development-rendered.json.gz).

## Fresh results

The protocol froze at 09:56:18 UTC on 1 December 2026. The six-paper source inventory was sealed at 09:57:16 before extraction. Selection used separate seeded PubMed streams with a limit of 20 candidates per stream and excluded previously inspected IDs. The first eligible candidates filled the six slots. The fixed sentinel also qualified for the class stratum. Zero included papers had zero targets. Blind judgments were sealed at 10:04:35 before joining them to the arm key. Each paper had one draw per arm. The source inventory and semantic judgments are LLM assessments.

Each cell below gives baseline → examples. The correct-binding counts were identical at raw generation, after acceptance, and in the retrieved SENF facts. The last two columns distinguish fully supported direct frame excerpts from support that can also be reached via an explicit shared entity.

| PMID | Targets | Correct bindings | Unsupported bindings | Correct with direct excerpt(s) | Correct with direct or shared excerpt(s) |
|---|---:|---:|---:|---:|---:|
| 35392499 | 7 | 7 → 5 | 0 → 2 | 0 → 0 | 7 → 5 |
| 38697154 | 12 | 10 → 10 | 2 → 1 | 2 → 2 | 6 → 10 |
| 41425189 | 2 | 0 → 0 | 4 → 4 | 0 → 0 | 0 → 0 |
| 40759939 | 3 | 0 → 3 | 0 → 0 | 0 → 3 | 0 → 3 |
| 41308281 | 2 | 2 → 2 | 0 → 0 | 2 → 1 | 2 → 2 |
| 38907183 | 4 | 4 → 4 | 0 → 0 | 4 → 4 | 4 → 4 |
| **Total** | **30** | **23 → 24** | **6 → 7** | **8 → 10** | **19 → 24** |

### Which distinctions transferred

| Sealed distinction | Opportunities | Correct, baseline → examples | Interpretation |
|---|---:|---:|---|
| Collective owner and covariate | 5 in 2 papers | 0 → 3 | All three gains belong to one family and list. On the other paper, both arms attributed each of two covariates to each of two individual model types. Those four unsupported owner assignments persisted. |
| Stage, endpoint, contrast and HR | 6 in 2 papers | 4 → 2 | Two initial estimates gained an unsupported stage. The other paper had two failures in both arms, for different reasons. Zero literal endpoint swaps or numeric stage reversals in the baseline gave zero opportunities to demonstrate a fix for those errors. |
| Qualified adjustment class | 2 in 2 papers | 2 → 2 | Both arms preserved “baseline covariates” and “several potential confounders.” There were zero observed unsupported class-to-member refinements in either arm. Neither fresh abstract reproduced the earlier seven-member overstatement. |
| Other explicitly identified adjustment | 17 in 4 papers | 17 → 17 | Includes the four named covariates in PMID 38907183. The fresh baseline recovered every target in this category. |

**Family gain, PMID 40759939.** Both arms emitted `(AdjustedFor regression_analysis age)` and the corresponding sex and time-since-death assertions. The baseline named the two techniques only through `(UsedMethod this_study linear_regression)` and its logistic counterpart. The candidate typed the actual adjustment owner using `(IsA regression_analysis linear_regression)` and `(IsA regression_analysis logistic_regression)` and attached both reported mental-health associations to it. This makes the collectively named analysis recoverable under the frozen semantic criterion. The graph uses two type assertions rather than an explicit family membership edge. A consumer requiring a literal family-membership predicate would recover zero of these three gains. The other family paper, PMID 41425189, still split its collective owner.

**Stage loss, PMID 35392499.** For SAI and MAIs the source reports initial recurrence HRs of 2.92 and 4.44. Only the following estimates, 2.90 and 4.10, are explicitly described as adjusted for age and surgery. The baseline asserted the initial estimates without adjustment status. The candidate attached both to `unadjusted_model`. The paper leaves that status unspecified. Both errors originate in generation and survive retrieval.

**Stage collapse, PMID 38697154.** The source says “this association was partly explained by stratification by curative treatment and further adjustment for diagnosis route (adjusted HR 1·05 [0·93-1·18]).” The preceding estimate is 1.16 on adjustment for matching variables; the methods explicitly exclude cancer site. The original retrieved atoms for the two estimates were:

```metta
(: hr_matching_adjusted (HazardRatioDist cox_model_matching_adjusted death prison_vs_general (ParticleFromNormal 1.16 0.07)) (STV 1.0 1.0))
(: hr_further_adjusted (HazardRatioDist cox_model_stratified_adjusted death prison_vs_general (ParticleFromNormal 1.05 0.064)) (STV 1.0 1.0))
```

With the examples they became:

```metta
(: cox_adj_hr (AdjustedHazardRatio (Association prison_diagnosed_patient death) cox_proportional_hazard_model (PointMass 1.16)) (STV 1.0 1.0))
(: cox_adj_route_hr (AdjustedHazardRatio (Association prison_diagnosed_patient death) cox_proportional_hazard_model (PointMass 1.05)) (STV 1.0 1.0))
```

The baseline identified distinct stages, then incorrectly assigned cancer site to both. The candidate removed both erroneous assignments. It also collapsed the two stage owners and treated receipt of curative treatment as an adjustment covariate. Its statement labels differ, but the two asserted expressions give the same model. That explains how the strict target score could stay flat while stage representation got worse. Four already-correct targets gained reachable methods or matching-list excerpts on this paper. In the hearing paper, PMID 41308281, one correct binding moved from direct to shared-entity support. Across the six papers, 19/23 correct baseline targets and 24/24 correct candidate targets had complete reachable excerpts. The unchanged linker acted on different generated graphs.

Three newly unsupported distinct bindings appeared on two papers, two disappeared on one, and four persisted on one. Counts deduplicate repeated confidence intervals or significance statements that encode the same erroneous binding. The complete atom audit retains off-inventory assertions, ambiguities and off-topic IDs. For instance, the source leaves the individual sleep models' PHQ outcome assignments uncertain. Raw generation yielded 368 baseline and 328 candidate statement instances. The acceptance path yielded 376 and 331 accepted instances respectively; those counts include pipeline-produced facts. Retrieval returned 441 and 381 frames including nested frames. These volumes do not measure source coverage.

## Calls, cost and verification

| OpenRouter ledger | Model responses | Input tokens | Cached input tokens | Output tokens | USD |
|---|---:|---:|---:|---:|---:|
| Baseline generation | 22 | 335,419 | 290,048 | 96,139 | 1.5893 |
| Generation with examples | 22 | 370,411 | 324,992 | 51,672 | 0.8831 |
| Blind semantic scoring | 64 for 34 unique packets | | | | 2.8527 |
| Blind excerpt scoring | 23 for 12 packets | | | | 0.3387 |

All 44 generation responses finished normally through the same provider, Wafer. Each arm used the same 22 ordered source batches. DSPy allowed three retries. The ledger shows zero extra generation responses; provider-internal transport retries are unobservable. There were 30 semantic-score and 11 excerpt-score validation redraws. The validation pass retained six quote-normalization corrections and three excerpt packets whose automatic labels failed the direct/shared consistency check. Blinded adjudication checked the quoted clauses on all 12 excerpt sets. An independent offline recomputation using the final semantic witnesses reproduced every positive target's direct/shared/missing level. All 34 semantic packets have a validated judgment accounting for every input atom. The token and price comparison is one paired run with different output lengths and cached input usage. The lower candidate bill does not establish a repeatable saving.

From the SENF expansion folder, reproduce the scores, verify the three seals, rebuild the compiled variant, compare all recorded source batches and demo messages, and check retrieved frames against the captured payloads with:

```sh
python3 -B pubmed_pilot/contrastive_generation/verify_results.py
```

The [capture launcher](run.sh) pins the image and archives the source commit. It resumes missing paper-arm trajectories and skips completed captures. Repeating a live model draw requires a separate copy of the experiment directory without completed captures and can produce different outputs.

- [Minimal program patch](program.py), [three pairs of examples](synthetic-examples.json), [frozen experiment](freeze.json), [selection and decision rule](protocol.md).
- [Sealed fresh source inventory](inventory.json), [selection ledger](screening.json), [original captures](captures), [judgment seal](judgment-seal.json).
- [Every target by stage](scored-targets.json), [per-paper counts](per-paper.tsv), [exact passages and before/after atoms](changes.md), [complete assertion audit](assertion-audit.json), [adjudication method](adjudication-method.md), [offline verification](verification.json).

The next prompt revision should preserve “initial estimate, adjustment unspecified” and contrast adjustment with stratification. The family effect merits retesting across independent papers. No PLN, rendering, or learner outcome was measured here.
