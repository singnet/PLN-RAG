# Analysis-specific extraction, count-link replay and matched PLN

**Keep the analysis hint opt-in.** On four fresh abstracts with a documented contrast, the candidate bound the selected covariate to the correct analysis in 4/4 papers, up from 2/4. One of the gains recovered an omitted adjustment and one resolved a paper-wide argument. The whole-abstract paper-level control exposed a regression in covariate specificity. The evidence supports further development with that control before adopting the hint as the default.

## Fresh LLM-assessed source fidelity

Each denominator counts one prespecified target in one paper. “Sentence support” requires at least one stored excerpt that supports the target at source specificity. It can succeed even when the frame's analysis argument is generic. “Bound and supported” requires both on the same frame. Omission means the registered target is absent at every scope. A record with a generic owner and the right covariate is a binding miss, and is counted separately from omission.

| Fresh inputs and outcome | Current extraction | Candidate |
|---|---:|---:|
| Analysis contrasts with correct positive binding | 2/4 | 4/4 |
| Affirmative wrong-analysis assignments | 0/4 | 0/4 |
| Target adjustment omitted | 1/4 | 0/4 |
| Target retained only at paper level | 1/4 | 0/4 |
| Target with a supporting sentence | 3/4 | 3/4 |
| Target bound and supported on the same frame | 2/4 | 3/4 |
| Whole-abstract paper-level control, faithful binding / wrong owner / exact target omitted / sentence supported | 1 / 0 / 0 / 1 of 1 | 0 / 0 / 1 / 0 of 1 |
| Supplementary passage-only paper-level control, same four measures | 1 / 0 / 0 / 1 of 1 | 1 / 0 / 0 / 1 of 1 |

| PMID | Target | Current extraction | Candidate |
|---|---|---|---|
| 39423936 | Age in model 2 vs unadjusted model 1 | Model 2 and supporting sentence | Model 2 and supporting sentence. Also emits a study-level age fact from the broad covariate list |
| 37744485 | Age in the age-only regression vs unadjusted regression | The estimate with coefficient 1.843 carries the age-adjusted model label and cites its sentence | Explicit age adjustment on the correct model. Its frame has no sentence span. The later age-plus-comorbidity model also legitimately includes age |
| 35670958 | BMI in model 2 vs model 1 | Omits BMI adjustment. The PNT–BMI correlation describes a different relation | Explicit model-2 BMI adjustment and correct sentence |
| 37943555 | Demographics in the adjusted logistic analysis | Study-level argument and correct sentence | The uniquely adjusted analysis carries demographics and cites the sentence. The symbol is `adjusted_analysis`; logistic regression is identified separately |
| 39227021 | Significant baseline covariates, paper-wide | Preserves and cites the source's covariate class, linked to baseline characteristics | Keeps study as owner, omits the class assertion, and asserts seven individual covariates without sufficient source evidence that each entered adjustment. All seven adjustment frames lack a sentence span |
| 36441007 | Age, reported results collectively, isolated sentence | Preserves broad results owner and sentence | Preserves broad results owner and sentence |

On the whole-abstract control, zero wrong-owner assignments coexists with seven unsupported refinements of the *covariate*. The source says the authors adjusted for significant baseline covariates and separately lists characteristics that differed between groups. The raw evaluator credited the seven atoms because SENF asserted them. Trace review applied the sealed source criterion to correct that judgment. The source inventory, raw judgments, corrections and per-study table are available for inspection. [Inventory](inventory.json) · [Raw judgments and cited frames](judgments.json) · [Trace review](trace-review.json) · [Per-study counts](study.tsv)

## Development and freeze

The inherited extractor attached age to the paper in PMIDs 36670541 and 38219085 and omitted smoking in 37932789. An opt-in SENF ingestion prompt asks for one adjustment per explicitly listed covariate with its stated owner. The initial hint recovered model-2 smoking and maternal age in the adjusted model, but left the caries study’s age adjustment on the paper. In that paper the contrast between adjusted and unadjusted analyses occurs in a later batch. The frozen change supplies a document-level naming cue when the paper explicitly describes that contrast and the current batch mentions adjustment. It leaves each generation responsible for claims in its current passage.

The frozen candidate recovered all three inspected bindings with a supporting sentence. It also kept age on the study in the synthetic control. These four findings are development results. [Development traces](development-review.json) · [Frozen protocol](protocol.md) · [Revision and configuration hashes](freeze.json)

The frozen local implementation is `nsdt/senf-analysis-extraction` at `80191c18702a44341848a002995c539e53bfe384`, based on `f4afdadc9463675efde3938dbf359c3bc0fe0321`. Both fresh arms used the common count-link repair, with identical configuration except for `SENF_ANALYSIS_SCOPE_HINTS`. Each saw the same ordered source batches, in an isolated store with its own generated context. One Kimi K3 extraction per input and arm yielded 12 captures, 40 batches and 611 persisted frames. All batches had readable frame payloads. Separate stateless Kimi requests assessed binding and citations with arm labels blinded. Codex checked the target-bearing frames, including alternate signatures. These paired observations do not estimate performance across PubMed or across repeated model draws. [Capture audit](capture-audit.json) · [Source seal](seal.json)

The prespecified screen yielded four contrasts and one whole-abstract paper-wide control after 24 primary and 20 supplemental abstracts. The first supplementary search returned no IDs because PubMed did not index its quoted phrases. The indexed-word retry was recorded before fresh extraction. The passage from PMID 36441007 is an additional control in which the input itself contains no finer attribution. The rest of that paper identifies a specific analysis, so it is reported outside the whole-abstract counts. [Screening decisions](screening.json) · [Search correction](control-search-note.md)

## Count-link regressions

All four historical linker cases are closed by replay. The stored version and the repaired version were compared on identical accepted atoms with the original registry. Across 95 frames in these two papers, only the four designated frames changed, and their only changes were provenance fields. Each repaired clause span resolves exactly to the source unit containing the evidence.

| PMID | Accepted count | Verified passage evidence |
|---|---|---|
| 35382779 | 94 patients | Enrollment sentence gives the overall patient count |
| 35382779 | 41 FS-LASIK eyes | Same sentence contains the printed form `41eyes` followed by the FS-LASIK group |
| 35382779 | 53 SMILE eyes | Same sentence names 53 eyes in the SMILE group |
| 33586840 | 768 participants | Methods sentence names 768 study subjects |

The two missing groups of 384 hairdressers and 384 controls in PMID 33586840 remain open under extraction. Replay preserved its existing total and did not create subgroup facts. These are inspected regression results. [Before-and-after evidence and open extraction items](count-regressions.json)

## Matched PLN check

Both arms used the same three accepted adjustment facts from PMID 36014818, including their truth values. The typed-triple decoder used argument order and the SENF decoder used the named AnalysisSource and Covariate slots. The script checked that both produced identical premises, then ran a fresh PeTTaChainer for each arm with the same rule from `AdjustedFor(analysis, covariate)` to `ReportsAdjustment(analysis, covariate)`.

| Query | Typed triple | SENF |
|---|---|---|
| Supplementary regression, BMI | Proof | Proof |
| Main regression, BMI | No proof | No proof |
| Main regression, sociodemographic characteristics | Proof | Proof |

The positive main-regression control confirms that the reasoner could address that analysis. The unproved BMI query is an absence of proof under these premises. The recorded result is **parity on this case**. [Premises, rule and proof traces](matched-pln.json)

The frozen revision passed 221 extractor, parser, service transaction and persistence tests. Run `python3 -B pubmed_pilot/scope_followup/summarize.py` at the workspace root to regenerate the per-study counts from saved data and verify matching inputs and configuration.
