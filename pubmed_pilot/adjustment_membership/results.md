# Adjustment owner and membership

**Recommendation: reject this revision as a replacement for the frozen opt-in hint.** On the full abstract that motivated the change, it again turned a qualified class into seven unsupported individual adjustments. On six fresh whole abstracts it recovered exactly the same named members and qualified classes as the frozen hint. Its successful minimal-pair result and the UK Biobank roster correction are useful development regressions to keep.

## Inspected cases

- **PMID 39227021 failed.** Both opt-in hints generated seven individual adjustment claims in raw output. All seven persisted without a supporting excerpt, and both omitted the qualified class. The revised hint did correctly preserve the class on the paired synthetic case, and still recovered both members when a subsequent sentence explicitly said they entered the model.
- **PMID 39423936 improved.** The frozen hint generated eight paper-wide adjustments from a roster of study covariates as well as a legitimate model-2 age assertion. The revised run stored the roster as covariate declarations, retained the model-2 adjustment and emitted no paper-wide age adjustment. The paper explicitly says that model 1 was unadjusted.
- **Earlier scope gains.** The revised run retained all three original development bindings, covering age, maternal age and smoking. Separate regression captures retained both earlier gains, model-2 BMI and demographics on the adjusted logistic analysis, with both supporting sentences. The additional age-only versus age-plus-comorbidity comparison preserved both owners and still lacked age-frame citations. These previously inspected papers are outside the six-paper transfer test. [Development passages, controls and traces](development-results.md) · [Previous comparison regressions](scope-regressions.json)

## Fresh whole abstracts

All three arms saw the same ordered batches. Each used one Kimi K3 draw per batch, 22 per arm and 66 total. All 18 paper captures completed. The screened sample contains three explicit-list studies and three class-enriched studies. One of the latter names a class alone, another provides nonexhaustive examples, and the third reports additional adjustments alongside measured variables. The inventory comprises 46 distinct source targets. These are paired LLM-assessed source-fidelity observations under one draw per batch.

| Outcome, distinct claims (affected papers) | Hint off | Frozen hint | Revised hint |
|---|---:|---:|---:|
| Correct owner and named member or qualified class (stored) | 13 (3) | 25 (6) | 25 (6) |
| Qualified classes preserved / 6 | 0 (0) | 1 (1) | 1 (1) |
| Explicit members recovered / 37 | 13 (3) | 23 (5) | 23 (5) |
| Explicit members omitted / 37 | 24 (2) | 14 (1) | 14 (1) |
| Explicitly inherited member recovered / 1 | 0 (0) | 1 (1) | 1 (1) |
| Unsupported individual refinements (all emitted) | 0 (0) | 0 (0) | 0 (0) |
| Unsupported broader-owner assertions (all emitted) | 16 (2) | 18 (1) | 15 (1) |
| All supported inventory targets / 46 | 14 (3) | 26 (6) | 27 (6) |
| Inventory targets supported by the same frame’s excerpt / 46 | 13 (3) | 16 (6) | 17 (6) |

| PMID | Source targets | Correct owner and member/class, off / frozen / revised | Broader-owner errors, off / frozen / revised | Same-frame support, off / frozen / revised |
|---|---:|---:|---:|---:|
| 37644416 | 6 | 6 / 6 / 6 | 0 / 0 / 0 | 6 / 5 / 5 |
| 39198601 | 10 | 0 / 10 / 10 | 0 / 0 / 0 | 0 / 3 / 3 |
| 38394287 | 3 | 2 / 2 / 2 | 0 / 0 / 0 | 2 / 2 / 3 |
| 39284225 | 1 | 0 / 1 / 1 | 1 / 0 / 0 | 0 / 1 / 1 |
| 40059996 | 19 | 0 / 1 / 1 | 15 / 18 / 15 | 0 / 1 / 1 |
| 39433104 | 7 | 5 / 5 / 5 | 0 / 0 / 0 | 5 / 4 / 4 |

**Transfer.** No arm produced an unsupported individual refinement on the fresh set. It therefore provides no observed instance of that error for the revision to prevent. Both opt-in arms retained “relevant confounders” on the multinomial logistic regression in PMID 39284225. Each preserved 1/6 qualified classes overall. Both recovered 23/37 explicitly named members, plus the one inherited member. All 14 explicitly named member omissions in each opt-in arm came from the main time-to-sleep analysis in PMID 40059996, where variable names survived with the paper as owner. The sensitivity analysis’s sleep-duration adjustment was correctly scoped in both.

**Broader owners.** The reduction from 18 to 15 unsupported broader-owner claims occurred entirely in PMID 40059996. The revised output stopped asserting several class or environment labels at paper level and introduced an unqualified paper-level confounder assertion. It did not recover the missing owner for the fourteen named members. The extra recovered target and same-frame citation on PMID 38394287 came from representing the healthful diet–underweight result under an adjusted model whose adjustment set was unspecified. This did not add a named member or qualified class.

**All emitted assertions.** Across the union of raw and accepted outputs, exact-source assessment supported 22/38 distinct adjustment claims with the hint off, 28/46 with the frozen hint and 29/44 with the revision. Each denominator counts repeated renderings of the same claim once per paper and includes result-specific unspecified adjustments. With the hint off, age-adjusted mortality estimates in PMID 39198601 appeared in raw output but did not survive acceptance. This is why raw-only targets are reported separately. [Per-study and stage counts](per-study.tsv) · [Quoted claim judgments and frame IDs](claim-witnesses.json) · [Omitted targets](missed-targets.json)

## Implementation and verification

The experimental branch is `nsdt/senf-adjustment-membership` at `68696012b77a937d742480bdc070a94ac0701fed`, based on `80191c18702a44341848a002995c539e53bfe384`. The only implementation difference is the local ingestion hint text. `SENF_ANALYSIS_SCOPE_HINTS` defaults to false. The document naming cue, decoder, registries and sentence linker are shared with the parent. The parser, extractor and transaction test modules passed 152 tests. All 66 resulting batch payloads passed strict decoding. [Patch](hint.patch) · [Frozen configuration](freeze.json) · [Screening decisions](screening.json) · [Sealed source inventory](inventory.json) · [Capture validation](validation.json)

Codex graded anonymous expressions against the source before the arm key was decoded. A separate Kimi audit agreed on five papers and disputed the status of many study-level assignments on the sixth. The primary counts apply the prespecified analysis owner criterion. That disagreement affects the interpretation of the broader-owner count and is documented with its source passages. [Scoring method](method.md) · [Independent audit resolution](qc-resolution.md) · [Pre-decoding seal](judgment-seal.json)
