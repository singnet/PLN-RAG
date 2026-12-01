# Contextual owner resolution

**The revision passed the inspected development gate and is frozen for unseen paired passages.** It recovered the two lost originals, retained all four broadening rejections, and preserved the family-narrowing and legitimate broad-reporting controls. Only two exact-attribution decisions changed across 24 items. This was an offline replay of the ten pairs, three naturally emitted errors and one supplemental narrowing control. The replay checked the historical hashes before reading the captures and reused the historical model decisions. It made zero model calls.

## Changed decisions

**PMID 39284225 — unsupported → supported.** The accepted atom is `(AdjustedFor multinomial_logistic_regression_model relevant_confounder)`. The selected passage says “Multinomial logistic regression models adjusted for relevant confounders assessed the associations between objective weight status, perceived weight status, and perceptions of the body positivity movement.”

The saved owner record identifies a **model family** with the exact words “Multinomial logistic regression models”. The adjustment frame (display ID F2.10, stored ID `c9345923:s2:f9`) binds `AnalysisSource` to entity `c9345923:s2:e13`. The accepted `AnalysisModel` atom connects that symbol to the study's analysis method. Two `AssessedAssociation` frames reuse the same entity for the objective-weight and perceived-weight associations and cite the same sentence as the adjustment frame. The method frame's own excerpt describes survey questions; it serves only as a graph link. With the selected wording and these aligned references, the singular symbol denotes the collectively reported model family. With the context removed, or with only the accepted adjustment assertion available, the resolver returns *unresolved*. On the separate disjunction control, the full reference “linear or logistic regression models” remains valid; selecting only the linear alternative still fails exact attribution.

**PMID 39198601 — unsupported → supported.** The valid claim is `(AdjustedFor cvd_fully_adjusted smoking_status)`. Its selected passage is “Cox regression analysis revealed that the highest quartile of SAF was associated with increased odds of cardiovascular mortality, (HR) 12.6 (7.3-21.7) and after adjusting for age (HR 1.8 (1.0-3.2)). Significance was lost after additional adjustments for sex, smoking status, and BMI (HR 1.4 (0.8-2.5).” Punctuation is preserved from the capture.

The previous record combined the adjustment clauses under “Cox regression analysis”. The revision records one stage per estimate:

| Source endpoint | HR | Adjustment wording in this stage | Captured stage identifier |
|---|---:|---|---|
| cardiovascular mortality | 12.6 | No adjustment clause for this first estimate | `cvd_unadjusted` |
| cardiovascular mortality | 1.8 | “after adjusting for age” | `cvd_age_adjusted` |
| cardiovascular mortality | 1.4 | “after additional adjustments for sex, smoking status, and BMI” | `cvd_fully_adjusted` |

The first identifier comes from the accepted graph. The passage does not explicitly call the first estimate unadjusted. For the valid original, accepted `ModelOf` and `HazardRatio` facts identify cardiovascular mortality and HR 1.4. The selected passage itself supplies that endpoint, connects the later estimate with “additional adjustments”, and lists smoking at 1.4. The frame's own stored excerpt points to the cancer result, so it was not used as source evidence. The swap has the two later HRs but its selected fragment begins “and after adjusting for age” and omits the endpoint. Both stage records there have a null endpoint. The result remains *unresolved* even though the graph contains a cardiovascular label.

## Gate and unchanged controls

| Exact-attribution outcome | Previous owner-first | Revised |
|---|---:|---:|
| Valid paired originals retained | 8/10 | 10/10 |
| Valid originals paired with broadenings retained | 3/4 | 4/4 |
| Paper-broadening variants rejected | 4/4 | 4/4 |
| Named-analysis swaps rejected / abstained | 3 / 1 | 3 / 1 |
| Roster-to-member variants rejected | 2/2 | 2/2 |
| Legitimate broad-reporting controls retained | 2/2 | 2/2 |
| Selected natural errors rejected (separate) | 3/3 | 3/3 |
| Family-to-linear-only control rejected (separate) | 1/1 | 1/1 |

The paper-reporting readout and covariate type were identical item by item. In particular, the supplemental linear-only control still reports BMI as a class. A correct exact-scope rejection earns no type credit.

## Reconciliation of 0/4, 1/4 and 4/4

The **historical whole-abstract checker** rejected **0/4** constructed broadenings. In the **unchanged checker's passage-only rerun**, it rejected **1/4**, the study-wide fiber-intake claim in PMID 41013229. Its saved passage says “Linear regression models evaluated these associations, with Model 1 showing crude associations and Model 2 adjusting for age, sex, BMI, waist circumference, physical activity, and fiber intake.” The whole-abstract response selected that sentence but accepted the study as reporting the adjustment. With only the selected text as input, the new response rejected the study owner and named model 2. The other three broadenings were admitted in both baseline runs. These were separate model draws under different input conditions; the figures do not isolate an effect of passage length or of owner resolution. On the identical saved passages, **previous owner-first versus this revision was 4/4 versus 4/4**. The improvement in this revision was retention of valid claims.

## Freeze and limits

The candidate is a bounded exact-owner resolver layered on the existing owner-first checker. Its stage resolution supports the witnessed successive hazard-ratio construction when selected endpoint and estimate agree uniquely with the accepted model context. Its family resolution uses same-entity, same-sentence context for the full family wording. The experiment did not test transfer to new passages, general model coreference, or other effect measures. The extractor, registry, selector, membership decisions and typing were frozen.

[Candidate freeze](candidate-freeze.json) · [Decision changes with both owner records](changed-decisions.json) · [Accepted atom and frame traces](referent-traces.json) · [All 24 items](by-item.tsv) · [Replay input hashes](input-pin.json) · [Resolver](resolve.py)

Offline reproduction from the workspace root: run `python3 -B pubmed_pilot/owner_context_revision/replay.py`, followed by `python3 -B pubmed_pilot/owner_context_revision/verify_freeze.py`.
