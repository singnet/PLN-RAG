# Bounded revision of the optional Kimi examples

**Keep the inherited prompt as the default.** On five fresh papers the revision retrieved 49 of 58 source bindings, the inherited program 50, and the previous examples 30. The revision matched the inherited program on all eight stage-specific hazard ratios. It explicitly represented a collective owner on both family papers, but improved on the inherited program on only one. The other paper already had a recoverable family and the revision fragmented one covariate. The frozen requirement for a recurring owner-binding benefit was unmet.

## What was tested

At extraction revision `80191c18702a44341848a002995c539e53bfe384`, the opt-in program replaces the earlier stage pair and appends one stratification pair. The neutral example uses `initial_model` for HR 0.82 and the crude version uses `unadjusted_model` for the same endpoint and comparison. Both give 0.78 to the later age-adjusted model. In the second pair, sex moves between `StratifiedBy` and `AdjustedFor` while age remains an adjustment. The original 12 demonstrations, both collective/individual examples and both class/member examples are identical to their originals. The inherited, previous and revised programs have 12, 18 and 20 demonstrations.

All three fresh arms used Kimi K3, the pinned DSPy decoder, four source units per batch, the 2,000-character cap, the opt-in analysis-scope hint, the existing acceptance code, count registry, sentence linker, and inherited readout. The collective extraction hint was off. Each paper-arm had its own generated context. Both normal Qdrant read paths were checked for identical results. Model temperature and output cap used the historical defaults. The evidence checker made no calls. The previous six papers were excluded from fresh screening.

### Development verification

| Inspected PMID | Did the revision correct or preserve the distinction? | First appearance and downstream outcome |
|---|---|---|
| 35392499 | **No.** The recurrent-ACE HRs 2.92 and 4.44 still have an unsupported `unadjusted_model`. The source first names adjustment for the subsequent 2.90 and 4.10 estimates. | Both erroneous initial claims were emitted by Kimi, accepted and retrieved. The inherited run had retained both initial values without asserting that they were crude. |
| 38697154 | **Partial.** HR 1.16 and HR 1.05 received distinct owners. The later model correctly stratifies by curative treatment and adjusts for diagnosis route. The first model also carries the later route/stratification properties, so the two exact adjustment stages still cannot safely be read back. | The separate owners and role labels first appeared in raw generation and survived retrieval. The earlier model has an explicit overall-survival edge. The later model has weaker endpoint evidence. |
| 40759939 | **Yes, 3/3.** Age, sex and time since death all attach directly to `linear_and_logistic_regression` and that analysis is linked to the mental-health associations. | All three bindings were present raw, accepted and retrieved. This reproduces the inspected family effect on the same paper. |

The final interpretation/funding batch of PMID 38697154 failed OpenRouter DNS. The pre-freeze review recorded the four completed batches, including all numerical results and methods, and their retrieved frames. Recovery reproduced those same four generations and accepted atom lists exactly, then bought only the missing fifth batch. Its raw, accepted and retrieved assertions repeat the later stratification and adjustment correctly. The completed development run has 12 successful model responses across three papers at $0.7413. [Pre-freeze traces](development/prefreeze-paired-traces.json) · [Recovery audit](development/recovery-audit.json)

## Fresh comparison

The study rule and stopping point were recorded before screening. The final three programs, acquisition settings, source corpus, source-only inventory and scoring criteria were sealed at 12:04:06 UTC on 1 December 2026, before fresh extraction. Every included paper is a complete abstract. The 18-paper cap for an **unspecified initial HR followed by a numerical adjusted HR for the same contrast and endpoint** yielded no eligible paper. Some sources supplied only a subsequent p-value. Others explicitly identified the initial adjustment. The remaining streams yielded two independent collective families, one numbered-model control, one explicit crude/adjusted comparison, and one study with adjustment and stratification. All five had targets. No replacement was made after capture.

The cells below give **inherited / previous examples / revision**. Exact bindings and excerpt support are separate LLM-assessed measures. A reachable excerpt comes from a direct witness frame or a frame sharing an explicit SENF entity with it.

| PMID | Source targets | Correct at raw generation | Correct after acceptance | Correct at retrieval | Correct with reachable excerpt | Unsupported at retrieval |
|---|---:|---:|---:|---:|---:|---:|
| 38110904 · arthroplasty | 5 | 5 / 5 / 4 | 5 / 5 / 4 | 5 / 5 / 4 | 5 / 5 / 4 | 0 / 0 / 3 |
| 37338427 · stressors and BP | 5 | 4 / 3 / 3 | 4 / 3 / 3 | 4 / 3 / 3 | 2 / 3 / 3 | 0 / 0 / 0 |
| 37126347 · dialysis | 35 | 34 / 15 / 34 | 34 / 15 / 34 | 34 / 15 / 34 | 26 / 10 / 21 | 9 / 12 / 9 |
| 31977011 · AF registry | 7 | 7 / 6 / 7 | 7 / 6 / 7 | 7 / 1 / 7 | 7 / 1 / 6 | 0 / 0 / 0 |
| 24707840 · narrow angle | 6 | 0 / 6 / 1 | 0 / 6 / 1 | 0 / 6 / 1 | 0 / 5 / 0 | 0 / 0 / 0 |
| **Total** | **58** | **50 / 35 / 49** | **50 / 35 / 49** | **50 / 30 / 49** | **40 / 24 / 34** | **9 / 12 / 12** |

Direct excerpts alone supported 25, 14 and 23 correct targets respectively. The inherited program's nine unsupported bindings occurred on one paper. The previous program's twelve occurred on one. The revision's twelve occurred on two.

| Retrieved distinction | Targets | Inherited | Previous | Revision |
|---|---:|---:|---:|---:|
| Collective owner with specified covariate | 6 on 2 papers | 5 | 6 | 5 |
| Separately identified numbered-model covariate | 28 on 1 paper | 28 | 9 | 28 |
| Other analysis-specific adjustments | 13 on 3 papers | 8 | 7 | 6 |
| Stratification method and variable | 2 on 2 papers | 1 | 2 | 2 |
| Explicitly crude HR | 1 on 1 paper | 1 | 0 | 1 |
| Adjusted HR with the correct model and endpoint | 7 on 2 papers | 7 | 6 | 7 |
| Complete qualified class including its exception | 1 on 1 paper | 0 | 0 | 0 |

**Paired target changes.** Against inherited, previous gained 7 and lost 27; revision gained 2 and lost 3. Against previous, revision gained 25 and lost 6. The 19 recovered dialysis covariate assignments compare the same two third-stage models in a single paper. They contribute one independent observation about distinguishing model-specific owners. The [paired table](fresh/paired.tsv) lists the individual gained and lost target IDs for all three comparisons, by paper, distinction and pipeline stage.

- **PMID 38110904.** All three arms preserve the collective linear/logistic owner. Inherited already represents all five source covariates. Revision splits “HOOS, JR/KOOS, JR” into claims about HOOS, JR/KOOS and JR. That costs one source target and introduces three unsupported variable identities. Previous retains the source measure. There were zero inherited family omissions on this paper.
- **PMID 37338427.** Both optional arms attach “relevant covariates” to the linear/logistic family. Inherited omitted this binding. Both optional arms place the later cardiovascular and psychosocial risk-factor adjustments at study scope. Inherited attaches those two to a fully adjusted model. The revision gains one family target and loses two later-stage adjustment targets. A paper-wide report of the adjustments is compatible with the abstract but cannot identify the analysis.
- **PMID 37126347.** The source uses “model 3” for two different analyses. Inherited and revision assign the clinical-event HRs and mineral-target ORs to distinct third-model owners. Previous uses one owner for both. That collapses 19 exact covariate-owner bindings and makes calcium, phosphorus and intact parathyroid hormone available to the wrong analysis. All three arms preserve the six endpoint- and stage-numbered HRs. All three give nine ancillary ORs a general vascular calcification progression endpoint; the numerical findings state coronary artery calcification progression. These nine extra-inventory errors are counted once each. Under a permissive scoring rule accepting the broader endpoint, unsupported totals would be 0 / 3 / 3, with the decision unchanged. A baseline-calcification exclusion alone did not recover the complete qualified class.
- **PMID 31977011.** Inherited and revision retrieve the explicitly unadjusted 1.91 and multivariate Cox 1.81 stroke/systemic-embolism HRs. Previous captured the 1.91 and four adjustments but recorded no SENF payload for the batch containing them, despite 17 accepted atoms. Its 1.81 used a generic adjusted label without a link to the named Cox model. Its Kaplan–Meier quartile stratification survived in a different batch. This accounts for the five-target drop between acceptance and retrieval.
- **PMID 24707840.** The source assigns sex both roles in different analyses. Revision emits study-level stratification by sex and the observed BMI association in women, a one-target gain over inherited. The supporting stratification sentence is missing from that witness set. Its five adjustment claims stay at study or section scope. Previous emits a results-adjusted model as well as a separate sex-stratified analysis, giving five additional exact adjustment targets over revision. Its stratification frame cites the adjustment sentence, so it too lacks supporting stratification text. A named results-adjusted model is sufficient for this stage-level score. A requirement for an explicit model-to-BMI-association edge would be stricter.

There were **zero fresh opportunities** to correct an inherited false “unadjusted” label on a genuinely unspecified initial estimate, zero inherited HR-stage misses, zero inherited numbered-model covariate misses, and zero observed inherited assertions converting a stratification-only variable into an adjustment covariate. There was one inherited omission of the stratification method and one of a collective-family binding. The finding for unspecified initial estimates therefore remains the failed development regression.

## Calls and reproducibility

| Fresh generator | Whole-paper draws | Model responses | Prompt tokens | Cached prompt tokens | Completion tokens | Provider USD |
|---|---:|---:|---:|---:|---:|---:|
| Inherited | 5 | 18 | 270,917 | 204,800 | 76,088 | 1.4813 |
| Previous examples | 5 | 18 | 302,971 | 235,520 | 64,617 | 1.2877 |
| Revision | 5 | 18 | 301,465 | 237,568 | 75,844 | 1.4890 |

All 54 responses finished normally. There were zero extra observed generation responses. Invisible provider retries are unmeasured. The number of input tokens reflects both the fixed examples and each arm's own generated context. Blinded semantic scoring used 16 metered responses for 15 trajectories ($0.7824); excerpt scoring used 17 responses for 14 nonempty packets ($0.2370). Unsuccessful sandbox DNS attempts produced no model response. One excerpt packet exhausted automatic validation on direct/shared labels; the same source-clause audit was applied to all 15, including its exact stored text. [Blind review decisions](fresh/review-notes.md) · [Judgment seal](fresh/judgments-seal.json)

From the SENF expansion folder, rerun the offline checks and paired scoring:

```sh
python3 -B pubmed_pilot/contrastive_revision/check_local.py
```

The [program builder](revise.py) and [four changed demonstrations](examples.json) reproduce the opt-in patch. The [protocol](protocol.md), [frozen configurations](fresh/seal.json), [source inventory](fresh/inventory.json), [captures](fresh/captures), [per-paper table](fresh/per-paper.tsv), [exact source, atom and excerpt witnesses](fresh/evidence.json), [unsupported assertion traces](fresh/errors.json) and [per-paper usage](fresh/usage.json) are saved. The [capture launcher](run.sh) skips completed trajectories.

One draw per program and paper limits attribution. Under the frozen rule the family benefit occurred on one eligible paper, the numbered-model result reached parity with inherited, and fresh stage accuracy also reached parity. This experiment provides no basis to promote the prompt for NSDT rehearsal.
