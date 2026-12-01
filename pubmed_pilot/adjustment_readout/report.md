# Source evidence and adjustment readout on four inspected papers

Three historical captures contain the requested family or stage structure. The fourth, PMID 41032231, requires a new collective owner during generation. A separate opt-in extraction supplied it on this paper. The frozen checker remains audit-only. Its historical unseen result is still 1/6 pairs for the revision and 3/6 for its predecessor.

| PMID | First loss and downstream consequence | What the saved record now supplies |
|---|---|---|
| 41322081 | Generation and acceptance retained the family owner. Its demographic adjustment frame had no clause span. The historical graph projection omitted the actual family predicates. The selector found the adjustment sentence but omitted the member contrast. | Three adjustments on the generalized logistic family. The demographic, cultural, and health-related covariates cite the methods sentence and the following comparison of centered and uncentered interaction terms. Members are recorded separately from the owner. |
| 41032231 | Raw generation distributed the shared adjustment over two owners. Both accepted antidepressant frames had the same collective sentence excerpt. Two separate methods for the same association do not establish collective ownership. | Historical replay yields zero family adjustments. The opt-in run yields four family adjustments and two explicit member edges. The owner wording is “Poisson and linear regression models”. Neither member acquires a family adjustment through this mapping. |
| 38860394 | Both model and endpoint positions survived generation and acceptance. The later symptomatic-HF frame pointed to the earlier sentence. The selector omitted the earlier estimate, and the old resolver expected a binary HR and a separate model link. | Symptomatic HF is **1.90** under the risk-factor model including severe coronary artery disease and aortic stenosis, then **1.89** after adding prior myocardial infarction. The same stages give **1.71** and **1.68** for the HF/cardiovascular-death composite. The abbreviated HF label in the later sentence is anchored to the earlier symptomatic-HF estimate. |
| 38697627 | Raw generation retained the nested association, both model identifiers and their point estimates. It split the joint health-factor wording into two components. The earlier HR frame pointed to a mortality-registration sentence, and the two later adjustment frames lacked spans. The selector omitted the earlier adjustment and HR. The frozen projector could not read the nested association filler. | For all-cause mortality, **1.20** follows adjustment for history of non-communicable disease. **0.93** follows additional adjustment for mental and physical self-perceived health factors. The latter record preserves that joint wording and cites both accepted component frames. The HR anchors exclude the other number appearing as a confidence limit. |

## Evidence selection versus representation

The new optional field on the saved Qdrant record is `senf_adjustments`. Its supported records include an owner entity, source atom and frame identifiers, the literal accepted atoms, and a `parsed_region`. The region holds ordered verbatim spans with half-open Unicode offsets in the original abstract, its parent document's SHA-256 on the readout, and more precise anchors for the estimate or family and its adjustment. Consumers can use this field from either ordinary SENF vector retrieval or branch retrieval. Historical `senf.frames[].clause_span` values retain their original meaning and contents.

The source selector recognizes bounded constructions for collective methods, point estimates, coordinated endpoints, and explicit stage continuations. A repeated source location gives an ambiguous region. Removing an essential antecedent or adjustment leaves the candidate in `unresolved`. An absent graph prerequisite yields no candidate. The source locator and frame mapper are separate modules and neither takes a PMID, challenge literal or answer key. Unsupported syntactic forms can remain unresolved.

The mapper checks positive actual-branch fact frames against their own accepted expressions, typed fillers, positions and source atom IDs. The following mappings were exercised.

| Accepted form, in argument order | Join and interpretation |
|---|---|
| `AdjustedFor(owner, covariate)`, `UsesModel(study, owner)`, `IsA(member, family_kind)` | Share the exact owner entity across adjustment and model use. Resolve the kind by exact canonical symbol, then require plural family wording and the named member contrast in the text. Preserve the family as the adjustment owner. |
| `ModelFamilyMember(family, member)` with `AdjustedFor(family, covariate)` | Join on the same family entity. Read each member from the second slot and preserve the source conjunction. `AnalysisMethod(association, model)` in the old capture supplies separate methods only. |
| `HazardRatio(model, endpoint, (PointMass value))` | Join the first entity to the owner of an accepted adjustment. Bind the second entity as the endpoint. Require an HR-labelled point estimate, endpoint at that estimate or an explicit continuation, and stage-compatible adjustment wording. |
| `HazardRatio((Association exposure endpoint), model, (PointMass value))` | Follow the first slot's frame reference to a matching binary Association in the same source atom. Read its second slot as the endpoint and the outer second slot as the model. Join the latter by entity ID to adjustment frames. The stored exposure is copied from the accepted association. |

On historical atoms the reader returned **nine supported records** across three papers, comprising three family adjustments and six endpoint–stage estimates. The fourth paper yielded zero collective opportunities. The opt-in draw supplied another four collective adjustments on that paper. On full source there were zero missing or ambiguous regions among these 13 candidates. The separate 1.30 mortality estimate has no accepted named adjustment on its owner and is outside that denominator.

Holding the new mapping fixed and restricting the source to the exact historical selector excerpts yielded 0/3 complete family records for 41322081, 0/4 staged estimates for 38860394 and 0/2 for 38697627. For 41032231 the historical excerpt already sufficed for all 4/4 **newly extracted** family claims. On the old atoms its family count was zero regardless of passage availability. In a second control, removing one essential sentence per paper left 0/13 supported, with 13 missing-evidence records. Repeated-text ambiguity, swapped stages, a confidence-bound substitution, a corrupted nested frame reference, and attempts to narrow the family are covered by the focused tests.

## Original claims and collateral changes

The original challenge supplied **two emitted originals** (41322081 and 38860394) and **two source-authored originals** (41032231 and the joint class in 38697627). The historical adjustment frame counts were 3, 10, 5, and 3 respectively in table order. Neither source-authored control counts as an additional natural claim in that capture. The later mortality estimate now has source evidence for the exact joint wording. Generation still supplied two component facts and zero single joint-class facts.

The historical replay used 12 batches. The retrieved records matched all **147 accepted atoms, 203 frames and 431 role assignments**, plus the rest of each complete v7 payload and the original batch text. Each record also passed the parser's normal recall revalidation. The read test used the real Qdrant store and both normal retrieval methods, an isolated collection and a fixed two-dimensional vector to retrieve every replay batch. This tests persisted content and interpretation independently of retrieval ranking.

Only the extraction experiment incurred model charges. The added option `SENF_COLLECTIVE_MODEL_HINTS` defaults off. With it enabled, one whole-abstract run on 41032231 used **four Kimi responses costing $0.233272186**. The protocol shows the same generation settings as the original except for that option. The run had 45 accepted atoms and 59 frames versus 57 and 77 historically. Of 56 distinct original expression bodies and 44 in the new run, 1 was textually identical, 55 appeared only historically and 43 only in the new draw. Differences include renamed symbols. This stochastic rerun establishes feasibility on one inspected paper. It does not isolate the hint's causal effect on unrelated facts. Two paper-level adjustment facts also persisted in the new draw.

## Reproduction and artifacts

Run these commands from the workspace root with the pinned Docker image and the local Qdrant network available. They require no model credentials. Replay creates and removes its own uniquely named collections.

```bash
python3 -B pubmed_pilot/adjustment_readout/trace.py
bash pubmed_pilot/adjustment_readout/replay.sh > /tmp/senf-readout.json
cmp /tmp/senf-readout.json pubmed_pilot/adjustment_readout/results.json
```

Add `--export-records` to the replay command to export the complete downstream records as JSON Lines. The report uses inspected development regressions throughout. The prospective audit stays closed.

- [Baseline revisions](reference.json), [unchanged frozen checker manifest](../owner_context_revision/candidate-freeze.json), [historical source-to-frame traces](before.json), [verified input to the frozen resolver](resolver-inputs.json).
- [Implementation patch](implementation.patch), [isolated capture-time extraction change](collective-extraction.patch), [opt-in capture configuration](collective-run/protocol.json), [expression-body differences](generation-delta.json).
- [Retrieved SENF records](retrieved-records.jsonl), [batch counts, original atoms, exact spans and ablations](results.json), [focused tests](../../PLN-RAG-scope/tests/test_adjustment_readout.py), [captured-paper assertions](regressions.py), [test output](tests.log).

## Exact source passages returned by the reader

**41322081**

> METHODS: Generalized logistic regression models were used to test whether MVPA moderated the association between central obesity and T2DM, adjusting for demographic, cultural, and health-related covariates.

> Moderation was evaluated by comparing odds ratios from models using uncentered versus centered interaction terms.

**41032231 (opt-in capture)**

> Associations were examined using Poisson and linear regression models adjusted for demographics, lifestyle factors, metabolic syndrome, and antidepressant use.

**38860394**

> In models adjusted for multiple HF risk factors, including severe coronary artery disease and aortic stenosis, individuals with lipoprotein(a) ≥150 nmol/L were at higher risk for progression to symptomatic HF (hazard ratio [HR], 1.90 [95% CI, 1.15-3.13]; P=0.01) or the composite of HF/cardiovascular death (HR, 1.71 [95% CI, 1.10-2.67]; P=0.02).

> These results remained significant after further adjustment of the model to include prior myocardial infarction (HF: HR, 1.89, P=0.01; HF/cardiovascular death: HR, 1.68, P=0.02).

**38697627**

> Those who avoided health care had an increased adjusted risk of all-cause mortality (hazard ratio [HR] 1.30, 95% confidence interval [CI] = 1.01 to 1.67), which remained nearly identical after adjustment for history of any non-communicable disease (HR 1.20, 95% CI = 0.93 to 1.54).

> However, this association attenuated after additional adjustment for mental and physical self-perceived health factors (HR 0.93, 95% CI = 0.71 to 1.20).
