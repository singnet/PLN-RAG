# Does SENF keep a covariate on the analysis that used it?

**One of six fresh papers passed all three checks.** In PMID 36014818, SENF explicitly assigned BMI to the supplementary regression, cited the sentence reporting that adjustment, and left the main regression’s BMI adjustment unsupported. This paper supplies a paired positive and comparator for a matched PLN test.

## Results by paper

Each row is one source-supported contrast in one paper. The citation column scores the stored excerpt independently of the symbolic arguments. “Unsupported” means the store contains no affirmative assignment to the comparator. Only two comparators carry an explicit unadjusted designation. [Sealed passages and comparator evidence](inventory.json) · [Per-study scores](study.tsv) · [Frames, accepted atoms and excerpts](witnesses.json)

| PMID | Covariate and contrast | How the accepted representation binds it | Supporting sentence | Comparator status |
|---|---|---|---|---|
| 36014818 | BMI, supplementary vs main regression | Direct fact on supplementary analysis | Correct on the scoped frame | Unsupported on main |
| 37932789 | Smoking, model 2 vs BMI-only model 1 | Smoking and both model identities omitted | No frame to cite | Unsupported through omission |
| 35932548 | Psychiatric comorbidities, final vs intermediate Cox model | Distinct adjustment-set labels on HR 1.27 and HR 1.50. The target is embedded in the final estimate’s label | Wrong sentence about baseline sleep disorder prevalence | Unsupported on intermediate estimate |
| 35818308 | Energy intake, model 2 vs model 1 | Direct fact on model 2. The only covariate inheritance rule points from model 1 to model 2 | Frame has no sentence span | Unsupported on model 1 |
| 36670541 | Age, adjusted vs unadjusted caries analysis | Direct fact has the paper as its first argument. The results identify the analyses separately | Adjustment sentence credited for the adjusted/unadjusted contrast. It names age but does not identify the caries result on its own | Comparator designated unadjusted |
| 38219085 | Maternal age, adjusted vs unadjusted linear regression | Direct fact has the paper as its first argument. Separate model facts do not attach maternal age to either model | Correct sentence explicitly contrasts both models | Comparator designated unadjusted |

**Symbolic scope.** Both analyses were identifiable in 5/6 papers. Two papers had a direct, analysis-specific `AdjustedFor/2` fact. Including the estimate-specific adjustment label gives 3/6 distinguishable positive bindings. The composite label in PMID 35932548 does not expose psychiatric comorbidity as a separate filler for a binary adjustment query. No paper contained an affirmative wrong-comparator assignment. Three of these six absences accompanied a distinguishable positive, two accompanied a paper-wide positive, and one accompanied complete omission.

**Evidence links.** The independent citation evaluator credited 3/6 papers, or 3/5 with a target record. Two of those three stored an age adjustment on the paper. PMID 36670541 is a weaker citation than PMID 38219085 because only the latter sentence explicitly contrasts both models. Requiring the supporting excerpt on a frame that also resolves the analysis gives 1/6 papers, or 1/3 of the identifiable positive bindings. These are LLM-assessed source-fidelity results on a sample deliberately enriched for contrasts.

**Where meaning changed.** In both age cases, raw generation already used a study symbol for the analysis. For smoking, the model received the sentence listing both models, generated nine statements in that batch, and all nine reached acceptance. They omitted the adjustment. The energy frame retained the correct analysis but had no supporting span. The Cox result retained the contrast in a composite symbol and linked to the wrong sentence. Generation, representation and linking therefore have different regression cases. [Raw and accepted atoms, frame arguments and resolved links](audit/)

## Decision before PLN

Use the same accepted claims from PMID 36014818 in the next matched test. Ask whether a rule can derive the BMI-adjustment conclusion for the supplementary regression while leaving the main-regression BMI query unproved. Include a positive control for a covariate actually assigned to the main regression, such as sociodemographic characteristics. Compare both representations under the same rule and report all three queries. Successful scope preservation by SENF alone would establish no advantage over a projection that retains the same arguments. The present experiment ends at the stored frames.

## Audit and reproducibility

Card 3 supplied the development anchor. All four repaired links resolve to the regression sentence, and all four first arguments remain `this_study`. The fresh screen excluded the 44 previously inspected PMIDs. Of ten abstracts screened in the frozen order, six contained an eligible contrast. Codex recorded the source targets before capture. Kimi K3 then processed each included abstract once with the original four-unit program, 2,000-character cap and beam settings on revision `f4afdadc9463675efde3938dbf359c3bc0fe0321`. Offline replay reproduced all 23 payloads, containing 372 frames. These counts describe six selected papers and one generation per batch. [Card 3 anchor](card3-anchor.json) · [Protocol](protocol.md) · [Selection and screening decisions](screening.json) · [Frozen implementation](design-freeze.json) · [Source inventory seal](inventory-seal.json) · [Capture](capture/)

Separate stateless Kimi requests scored symbolic scope and stored excerpts. Codex checked the assignments against the accepted atoms. Two flags changed on trace review. A generic Cox method never names the target comorbidity. A one-way rule carrying model 1 covariates into model 2 cannot carry energy back into model 1. These reviews changed the count of distinguishable positive bindings with a clear comparator from one to three. The complete-pass count was one under both readings. The original evaluator responses and the decisions are retained. Run `python3 -B pubmed_pilot/analysis_scope/report.py` from the workspace root to reproduce both tables offline. [Evaluator freeze](scoring-freeze.json) · [Original judgments](judgments.json) · [Original table](raw-study.tsv) · [Trace review](trace-review.json) · [Reviewed totals](totals.json)

## Existing count issues

Four open linker cases already have the accepted count. Three are in PMID 35382779 (94 patients, 41 FS-LASIK eyes, 53 SMILE eyes) and one in PMID 33586840 (768 participants). Each backlog record identifies the incorrect excerpt and the supporting passage. Two separate extraction cases in PMID 33586840 concern 384 hairdressers and 384 controls. Generation retained the 768 total and omitted both subgroup counts. These six historical issues are tracked independently of the six new scope contrasts. [Linker backlog](linker-backlog.json) · [Extraction backlog](extraction-backlog.json)
