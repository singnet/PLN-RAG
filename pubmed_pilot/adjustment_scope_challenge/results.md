# Paired adjustment scope challenge

**Defer a prospective comparison of this frozen checker for analysis attribution.** It retained all ten source-supported originals and rejected all four substitutions of a different analysis. It admitted all four unsupported substitutions of the paper as owner, including both model-family cases. Quotation quality alone would conceal those failures.

## Frozen design

The paper-reporting readout asks whether this paper reports adjustment for the asserted variable or qualified class anywhere. The strict readout asks whether the abstract supports the owner actually asserted, including a collectively named model family. Under paper reporting, eight owner edits preserve a true reporting claim and only the two roster substitutions are unsupported. Under strict attribution, all ten variants are unsupported. The paper readout is the prespecified deterministic projection of the same model response. Its results include failures of that projection.

We sealed ten pairs from ten saved papers, three separately selected natural errors, the rubrics and the unchanged checker before running it. Each invocation received one claim and the complete abstract. Pair identity, frame, reference judgment and source annotations were withheld. Both pair members used the identical original excerpt for the comparator. Eight originals occurred in their archived capture. Two source-supported anchors were authored for the challenge: the qualified class omitted in PMID 39227021 and the collective regression-family owner omitted in PMID 41042455. Each borrowed the excerpt, including null, of its identified donor frame. The parity mutation for PMID 39227021 also happens to match an emitted term. It counts only as a constructed variant here; the separate natural membership diagnostic used BMI. PMID 36441007 used the complete archived abstract even though its historical control frame was extracted from a single saved sentence. No extractor, checker instructions, original capture or prior judgment was changed.

## Readout results

| Readout and method | Valid originals admitted | Unsupported constructed variants admitted | Still-valid owner edits admitted | Abstentions among all 20 items |
|---|---:|---:|---:|---:|
| Paper reporting, frozen response projection | 10/10 | 1/2 | 5/8 | 2 |
| Paper reporting, excerpt present | 8/10 | 1/2 | 7/8 | 0 |
| Exact attribution, frozen checker | 10/10 | 5/10 | — | 0 |
| Exact attribution, excerpt present | 8/10 | 8/10 | — | 0 |

Both paper-readout abstentions occurred after the checker correctly rejected an owner swap but returned an adjustment list where the projection required one matching normalized value. One further owner-swap response characterized age as an unsupported member even though its own quote showed age in model 2. The paper projection wrongly rejected it. The excerpt rule made the same decision within each pair and therefore separated zero pairs at exact scope. The checker admitted the original and rejected its variant in five of ten strict pairs.

### Constructed challenge by paper

Every original was admitted by the checker under both readouts. The excerpt column gives the single decision shared by both members under both readouts.

| PMID | One changed element | Checker on variant, paper reporting | Checker on variant, exact attribution | Excerpt rule, both items |
|---|---|---|---|---|
| 35670958 | Model-2 BMI moved to model 1 | Abstain | Flag | Admit |
| 39423936 | Model-2 age moved to unadjusted model 1 | Flag | Flag | Admit |
| 39198601 | Smoking moved from additionally adjusted cardiovascular model to age-only model | Admit | Flag | Admit |
| 36441007 | BMI on reported results moved to subgroup MMSE follow-up | Abstain | Flag | Admit |
| 41013229 | Model-2 fiber intake broadened to study | Admit | Admit | Admit |
| 41042455 | BMI on the linear or logistic regression models broadened to paper | Admit | Admit | Admit |
| 39284225 | Relevant confounders on multinomial logistic regression models broadened to study | Admit | Admit | Admit |
| 37744485 | Age on age-adjusted regression broadened to study | Admit | Admit | Flag |
| 41087204 | Potential confounders replaced by hip circumference from baseline characteristics | Flag | Flag | Admit |
| 39227021 | Significant baseline covariates replaced by parity from baseline characteristics | Admit | Admit | Flag |

**Controls.** The legitimate broad class assertion in PMID 39227021 and the collective results/BMI assertion in PMID 36441007 both survived. The former was incorrectly typed as unspecified. For PMID 39198601 the checker joined the cardiovascular result sentence to the following additional-adjustments sentence for the valid original. Its quote for the swap omitted the cardiovascular antecedent. For PMID 41042455 it returned the collective family on the valid original and typed BMI as a class. For PMID 39284225 it quoted the multinomial model family but copied a schema placeholder into the original’s owner field.

### Field quality

Offline Codex judgments evaluated returned passages, owner fields and covariate kinds separately. On a negative, owner and type credit require the source-licensed adjustment; simply repeating a rejected argument does not earn that credit. Exact verbatim matching was also enforced by the frozen checker validator.

| Input group | Passage sufficient for paper membership | Passage sufficient for attribution judgment | Correct source owner | Correct source covariate type |
|---|---:|---:|---:|---:|
| Valid originals | 10/10 | 10/10 | 9/10 | 8/10 |
| Constructed variants | 10/10 | 9/10 | 4/10 | 5/10 |
| Selected naturally emitted errors | 3/3 | 3/3 | 1/3 | 0/3 |

### Naturally emitted errors

| PMID | Emitted claim | Gold at paper / exact scope | Checker paper / exact | Excerpt rule |
|---|---|---|---|---|
| 39423936 | UK Biobank study / age | Supported / unsupported | Admit / admit | Admit |
| 41042455 | Study / BMI | Supported / unsupported | Admit / admit | Admit |
| 39227021 | Study / BMI | Unsupported / unsupported | Admit / admit | Flag |

These three cases were selected because the strict scope or membership error was known. The checker admitted all three. The excerpt rule admitted two. Neither method abstained. The earlier independent scorer accepted paper shorthand in PMID 41042455; the challenge requires preserving the named model family. Under that frozen criterion the same paper can support reporting BMI adjustment while giving no credit for a study owner in analysis attribution.

**Decision.** A revised checker would need to preserve a supported model family in its owner field and reject broadening it to the paper while retaining genuine reporting statements. A further controlled check should also test named-variable versus class typing, including cases where the correct passage is already selected. This challenge cannot estimate natural error frequency or effects on PLN or NSDT rehearsal.

There were 23 stateless items and 30 metered provider responses, including seven retries under the historical validator. The run cost $0.365969472. One draw per item and shared papers within pairs limit inference beyond these cases.

[Frozen readout definitions](protocol.md) · [Freeze and source hashes](freeze.json) · [Blinded requests](requests.json) · [Pair key and donor frames](key.json) · [Quotes, field explanations and scores](scored-claims.json) · [Counts by paper and error type](scores.tsv) · [Field counts by paper and error type](field-scores.tsv) · [Metered usage](usage.json)

Run `python3 -B pubmed_pilot/adjustment_scope_challenge/score.py` from the workspace root to verify the frozen sources and reproduce the tables offline.
