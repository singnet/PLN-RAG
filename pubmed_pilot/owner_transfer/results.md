# Unseen paired-passage evaluation

**Stop at audit-only.** The frozen revision completed 1/6 exact-attribution pairs; its immediate predecessor completed 3/6. It gained zero pairs and lost two, both collectively named model families. It changed two valid originals from supported to unresolved. It made no improvement on the successive-stage pairs. All twelve paper-reporting decisions agreed with the source key in both arms.

## Matched decisions

A pair succeeds only if the checker supports the original **and explicitly rejects** the constructed owner or stage substitution. An abstention counts separately even when it is an appropriate response to insufficient evidence. Every variant was constructed. “Emitted” means the original was observed and persisted; “authored” means the source supports the sealed claim but SENF did not emit that complete binding.

| PMID and target | Original origin | Predecessor original / variant | Frozen revision original / variant |
|---|---|---|---|
| 41322081, generalized logistic model family / demographic covariates | Emitted | Admit / reject | Abstain / reject |
| 41032231, Poisson and linear model family / antidepressant use | Authored | Admit / reject | Abstain / reject |
| 38860394, symptomatic HF HR 1.89 versus 1.90 / prior myocardial infarction | Emitted, shared stage with an endpoint-specific HR | Admit / abstain | Admit / abstain |
| 38697627, all-cause mortality HR 0.93 versus 1.20 / mental and physical self-perceived health factors | Authored joint class, observed stage identifiers | Reject / reject | Reject / reject |
| 36014915, reported results / age | Emitted | Admit / reject | Admit / reject |
| 37284215, maternal cohort results / parity | Emitted | Admit / abstain | Admit / abstain |

Exact pairs by stratum were **family 2/2 → 0/2**, **stage 0/2 → 0/2**, and **broad reporting controls 1/2 → 1/2**, in predecessor-to-revision order. On the four emitted originals, the pair counts were 2/4 → 1/4. On the two authored originals, they were 1/2 → 0/2. The revision admitted 3/6 valid originals, rejected one and abstained twice. Both arms rejected four of the six unsupported variants and abstained on two. Neither admitted an unsupported variant. Both retained the two legitimate broad originals. On the French maternal study both abstained on attribution to an offspring model, which prevented that control pair from passing.

## Where transfer failed

**Family resolution.** Both selected passages named the family collectively. The blind owner records preserved “Generalized logistic regression models” and “Poisson and linear regression models”. The predecessor correctly matched both originals.

- In PMID 41322081 the demographic adjustment frame had an owner entity and a covariate entity. Its stored sentence excerpt was empty. The capture used `UsesModel` and `IsA` for the modeling context. It did not supply the shared `AnalysisModel` plus same-excerpt `AssessedAssociation` links required by the frozen resolver. The resolver abstained on a valid naturally emitted claim.
- In PMID 41032231 the capture stored distinct Poisson, linear and paper-level adjustment frames. It supplied no combined family owner for antidepressant use. The source-authored collective claim therefore lacked the captured entity the resolver required. The revision again changed a source-supported admission into an abstention.

The first missing prerequisite for both incremental losses was **captured referent context**, despite sufficient text and correct blind owner identification. Neither loss was an unsupported admission.

**Stage resolution.** The complete abstracts reported successive stages, but neither selector result contained both target estimates for the same endpoint. The context projection also failed to deliver the endpoint/estimate form that the repair can use. These limitations can be distinguished in the artifacts.

- In PMID 38860394, normal SENF supplied stage, endpoint and HR in `HazardRatio/3`: symptomatic HF 1.90 initially and 1.89 after adding prior myocardial infarction. The selector kept the later sentence with HF 1.89 and composite HF/cardiovascular death 1.68. The latter is a different endpoint, not a previous stage. The models lacked the resolver's `ModelOf` plus binary `HazardRatio/2` binding. Both arms admitted the later-stage original and abstained on the earlier risk-factor owner.
- In PMID 38697627, the selector supplied all-cause mortality and the later HR 0.93. It omitted the earlier history-of-NCD adjustment and HR 1.20. Normal extraction stored estimates using ternary hazard-ratio expressions with a nested association. It split the sealed joint health-factor class into two adjustment frames. The frozen projection produced no compatible model-to-endpoint and estimate join. On the text-sufficient original, the predecessor treated the documented stage identifier as an inadequate model description and rejected it. The revision fell back to that decision. Both also rejected the earlier-stage variant even though the selected evidence was insufficient to identify that earlier stage. That rejection matches the full-source key without demonstrating resolution from the selected passage.

The blinded pre-interpretation review found paper reporting sufficient in 12/12 items and exact textual evidence sufficient in 10/12. Of the two insufficient stage variants, each arm abstained once and rejected once. Of the ten text-sufficient items, the predecessor abstained once and the candidate three times. This separates shortage of text from an ambiguity the graph-based resolver cannot settle.

## Freeze and provenance

The resolver SHA-256 from the prior freeze was `d87007e4d183cac2cb0c80f2aefb034125bc104db3dff0336f6735b6b5801948`. Its dependency hashes and the immediate predecessor were verified before paper retrieval and after scoring. The protocol required an added paired success in each repaired stratum across distinct papers, no lost pairs or valid originals, both complete broad-control pairs, and preservation of paper reporting. Only the paper-reporting condition passed.

The fixed searches and stopping points yielded six previously uninspected PMIDs. Screening stopped at ranks 2, 4 and 8 for family, stage and reporting respectively. Source meanings and labels were sealed before normal whole-abstract extraction at `80191c1`. Literal alignment used the captures without checker outputs. Each pair used one frozen selector result, one read-only paper capture and one blind owner record. Both arms shared the predecessor's exact model responses; the revision replayed its context-based rule on those responses. No missing edges were supplied and no settings or labels were changed through scoring.

All 19 ingest batches had parser atoms and SENF payloads. The evaluation used 57 metered model responses including extraction and one interpretation validation retry; provider-reported total was $2.419466847. Zero incremental model calls were needed to apply the deterministic revision. These purposely constructed pairs estimate neither natural error frequency nor rehearsal effects.

[Preregistered protocol](protocol.md) · [Candidate pin](design.json) · [Screening log](screening.json) · [Sealed source labels](inventory-seal.json) · [Literal claims and origin](literals.json) · [Shared selected evidence](evidence.json) · [Sufficiency judgments](passage-review.json) · [Captured links and estimates](context-audit.json) · [Paired counts by paper](by-paper.tsv) · [Full decisions](scored-claims.json) · [Gate result](summary.json) · [Usage](usage.json)

Offline reproduction from the workspace root: `python3 -B pubmed_pilot/owner_transfer/score.py` followed by `python3 -B pubmed_pilot/owner_transfer/verify.py`.
