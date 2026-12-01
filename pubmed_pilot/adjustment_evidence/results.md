# Offline source-evidence check for AdjustedFor

**Retain this check as an audit sidecar.** On three diagnostic papers it identified unsupported refinements and over-broad owners, and found full-abstract support for two valid age adjustments with missing stored spans. The six-paper result depends strongly on the owner policy of one paper. This run gives no fresh-paper estimate of performance.

The reference was the frozen opt-in hint at `80191c1`. Codex read whole abstracts offline and supplied passage annotations and terminology matches. The frozen Python check joined these to ground `AdjustedFor/2` claims from the union of raw and accepted outputs. It required a source-supported owner and named member or qualified class. Each admit and flag carries verbatim, offset-checked source evidence. For a flag the quotation shows the limit of what the paper establishes. A passage can license a cross-sentence binding through an explicit reference. The check distinguishes a recorded ambiguity about the analysis from an unsupported owner and an unmatched or underspecified claim. The scorer consulted earlier judgments only after sealing the new decisions. No external model was called. No SENF code, capture, or previous judgment was modified.

## Diagnostic papers

| PMID | Result | What the source establishes |
|---|---|---|
| 39227021 | 7/7 individual refinements flagged. All seven frames lacked a span. | “We adjusted for significant covariates as assessed in baseline characteristics.” The separate list begins “Groups were different in baseline characteristics including age, race/ethnicity, parity, BMI, insurance status, comorbidity risk, and attendance at postpartum exam.” The abstract never identifies the seven as adjustment members. The qualified class was absent from raw generation. This run filtered candidates only and earned no recovery credit. |
| 39423936 | 8/8 paper-wide adjustments flagged. All seven explicit model-member claims admitted, including model-2 age. | “the covariates were age, ethnicity, Townsend deprivation index, physical activity, multimorbidity count, total energy intake, body fat percentage and the month of assessment.” The roster spans existed on the eight broad frames. The actual adjustment passage says “Model 1 was unadjusted; model 2 adjusted for age, ethnicity, deprivation index and month of assessment”. The eight flags include age. The separate model-2 age frame cites the model sentence. Three inheritance rules with variables are recorded outside the ground-claim count. |
| 37744485 | Both age claims admitted from the abstract despite missing stored spans (F2.5, F2.6). The comorbidity claim also passed and had a supporting span (F2.7). | “In the age-adjusted linear regression model” identifies the first owner. “In the model adjusted for age and comorbidities” identifies the other. A stored-span requirement would have discarded two of three valid claims. |

## Retrospective results

All 44 distinct ground claims had stored frames. The comparison uses the archived primary LLM-assessed source judgments. Metrics count an abstention separately even when the archive labels the underlying event supported.

| PMID | Claims | Supported admitted | Unsupported flagged | Unsupported admitted | Supported flagged | Unresolved |
|---|---:|---:|---:|---:|---:|---:|
| 37644416 | 6 | 6 | 0 | 0 | 0 | 0 |
| 39198601 | 10 | 10 | 0 | 0 | 0 | 0 |
| 38394287 | 2 | 2 | 0 | 0 | 0 | 0 |
| 39284225 | 1 | 1 | 0 | 0 | 0 | 0 |
| 39433104 | 6 | 5 | 0 | 0 | 0 | 1 |
| 40059996 (disputed owner) | 19 | 1 | 18 | 0 | 0 | 0 |
| **Total** | **44** | **25** | **18** | **0** | **0** | **1** |

**PMID 40059996 supplies all 18 retrospective flags.** “The relationship between TTS and self-reported number of depressive symptoms was adjusted for individual, family, and neighborhood characteristics” locates the list on the main relationship. Separately, “further sensitivity analyses ... controlled for sleep duration” (two excerpts from the same sentence) identifies a second owner. The check admitted sensitivity-analysis sleep duration. The 18 flagged atoms all used `this_study`. The previous secondary reviewer allowed paper-level ownership as shorthand. Under the prespecified analysis-specific interpretation these are broader-owner errors. The paper names both analyses, so the dispute concerns how precisely an atom must identify the owner. No case in these nine papers required deferral for genuinely ambiguous source ownership.

**PMID 39433104 accounts for the abstention.** “However, in a subanalysis of procedures in males since 2017 with additional adjustments, slTSA had a lower revision rate than stTSA (P = .010).” The source supports an adjustment event for the male subanalysis, consistent with the archived judgment. The filler `additional_adjustment` supplies neither a named variable nor a qualified class. The frozen check returned unresolved. The quoted context is attached in the scored ledger.

**The linker gives a different answer from the evidence check.** Of 25 admitted claims, 16 contained a complete witness in a stored excerpt, six lacked an excerpt, and three had an excerpt that did not contain the entire witness. In PMID 39198601 the cardiovascular estimate first adjusts for age and the next sentence explicitly reports “additional adjustments for sex, smoking status, and BMI”. Reading both sentences establishes the owner across the boundary. Of 18 flagged claims, 16 had an excerpt and two lacked one. In PMID 39284225 the check admitted the already emitted qualified class “relevant confounders” on the multinomial logistic regression. It generated no new classes.

[Diagnostic claims and excerpts](development.json) · [Separate generation omission](omission.json) · [Frozen protocol and hashes](freeze.json) · [Review procedure](protocol.md) · [Retrospective passages and terminology](audit-cards.json) · [Sealed decisions](audit-seal.json) · [Claim-level comparison and quotes](scored-claims.json) · [Per-paper counts](by-paper.tsv)

To verify historical input hashes and replay both checks offline, run `python3 -B pubmed_pilot/adjustment_evidence/score.py` from the workspace root. The command regenerates the two scored sidecar files.
