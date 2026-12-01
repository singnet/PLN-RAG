# Card 3 results · Held-out adjustment roles

The original Codex entry correctly labeled the reporting source and adjustment variable in all four accepted binary adjustment atoms. All four came from one covariate list in one study. The two registries received identical inputs, and the scorer credited the same four paper-level adjustment claims in both. All four frames in both arms point to the wrong source sentence.

| Held-out PMID | Source targets | Accepted AdjustedFor/2 | LLM-assessed source-faithful claims A / B | Correct explicit role pairs A / B | Frames linked to the supporting sentence A / B |
|---|---:|---:|---:|---:|---:|
| 29358266 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 41464400 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 30315130 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 34271880 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 40209209 | 4 | 4 | 4 / 4 | 0 / 4 | 0 / 0 |
| 35151629 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 29176275 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 31834945 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| **8 evaluable studies** | **4** | **4** | **4 / 4** | **0 / 4** | **0 / 0** |

A is the inherited default and B adds the original entry. For every study, additional faithful claims, baseline source errors corrected, newly unsupported assertions, wrong explicit filler assignments, previously faithful claims lost and collateral changes were all zero. The frozen scorer found zero missing source targets and zero alternative adjustment signatures. All 27 batches yielded readable payloads. [All counts by PMID](results.tsv)

## What the four examples establish

The source attributes one joint set of adjustments to a multiple regression. Its members are age, sex, BMI and comorbidities. Each accepted atom placed the paper identifier `this_study` first and the corresponding covariate second. B labeled them `AnalysisSource` and `Covariate`. Both arms retain a paper-level identifier. Neither supplies an identifier for the particular regression. The seven other papers provide no additional positive test of the entry. [Sealed inventory](inventory.json) · [Paired frames and primary judgments](scoring-audit.json)

The primary **LLM-assessed source fidelity** was 4/4 in each arm. Its rationale incorrectly identified the stored clause as the regression sentence. Resolving the saved offsets shows that all four point to the preceding sentence giving the clinic location and study dates (source unit u1, offsets 645–769). The regression sentence is u2, offsets 770–906. Zero of four adjustment frames in either arm recover the supporting passage through their own clause reference. This shared error predates the role patch. The full batch text contains both sentences.

A supplemental fresh scoring call used the frozen scoring instructions, model and settings, with the source-unit references expanded to their actual text. It again marked all four claims faithful at paper level and all four explicit pairs correct in B, while acknowledging loss of analysis specificity and incorrect provenance. One truncated response was retained and the identical request retried. The positive fidelity flags therefore support a paper-level reading only. Analysis-specific fidelity cannot be confirmed from the four stored frame references. [Offset audit](span-audit.json) · [Supplemental judgments](span-check-scores.json) · [Per-study comparison](span-results.tsv)

## Reproducibility

The [two-arm protocol](protocol.md) and [freeze manifest](freeze.json) were recorded before opening the holdout. The [original proposal](llm-proposal.json) has SHA-256 `15a88a924ee5bca142edf84a92bb3d3d6cf16889cf86baea34463aabf603b2b0`. Both arms were frozen at 13:45:39 UTC on 26 November 2026. The isolated source-only inventory was sealed at 13:52:57 UTC before extraction. The [inventory digest](inventory.sha256) verifies its contents.

There was one extraction attempt per study, totaling 27 generation calls, 360 accepted atoms and 421 frames per arm. All unrelated fields and frames matched. The explicit-role readout returned the correct two fillers for a binary adjustment control, and returned no adjustment pair for measurement, subgroup restriction, stratification or ternary adjustment controls. These controls used supplied atoms. The paired replay and primary result files reproduced byte for byte from the saved inputs. The evaluator and generator shared a model family and operated in separate contexts. This pilot measures registry representation and LLM-assessed source fidelity on this split. [Shared capture](../runs/adjustment-heldout/) · [Paired replay](paired-summary.json) · [Evaluator records](evaluator-records/) · [Reproduction commands](README.md)
