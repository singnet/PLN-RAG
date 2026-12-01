# Fresh whole-abstract audit of AdjustedFor/2

**Keep the checker in audit mode.** Given only one claim and its complete abstract, it independently located a verbatim adjustment passage for 11/11 claims across four new papers. The excerpt-presence rule made the same 11 admissions. The experiment demonstrates fresh-paper evidence selection. It provides no observed advantage in filtering erroneous claims.

## Comparison against independent LLM-assessed source fidelity

Each cell with paired counts gives **whole-abstract checker / stored-excerpt rule**. Each distinct generated ground expression in this sample was accepted and had one stored frame with a nonempty excerpt. Neither method altered any claim, frame or link. The comparator read only whether an excerpt existed.

| PMID | Emitted | Reference supported / unsupported / unresolved | Unsupported admitted | Supported flagged | Abstentions | Source targets | Targets absent from AdjustedFor/2 | Absent across accepted expressions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 41013229 | 6 | 6 / 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 7 | 1 | 0 |
| 41042455 | 3 | 3 / 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 3 | 0 | 0 |
| 41087204 | 1 | 1 / 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 | 0 | 0 |
| 40419242 | 1 | 1 / 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 | 0 | 0 |
| **Total** | **11** | **11 / 0 / 0** | **0 / 0** | **0 / 0** | **0 / 0** | **12** | **1** | **0** |

**Ownership changes the interpretation of three judgments.** In PMID 41042455 the checker found “using linear or logistic regression models adjusting for age, sex and BMI”. The atoms use `study` as the owner. Both the checker and the independent scorer accepted that owner as shorthand for the study’s stated regression strategy. The sealed source inventory identifies the regression models. If a downstream consumer requires that model-family owner explicitly, all three claims become wrong-owner admissions for both methods. This sensitivity analysis affects one paper, leaves the nine explicitly named variables themselves source-supported, and yields three additional uncovered exact owner–member targets. The independent primary labels remain archived. Neither interpretation yields a comparative advantage.

**Membership and passage selection.** The primary reference observed zero unsupported-owner claims, zero unsupported members and zero genuinely ambiguous claims. There were also zero supported claims with missing excerpts. False-admission sensitivity and recovery of valid uncited claims are unmeasured on this set. Six admissions came from one model-2 list in PMID 41013229. Both class-only papers contributed one claim each. The checker located “After adjusting for potential confounders in the multivariate logistic regression analysis” for PMID 41087204 and the corresponding modified Poisson regression sentence in PMID 40419242. It preserved the class qualifier in both. One auxiliary classification failed: the checker labeled `bmi` a class in PMID 41042455 even as it quoted the named variable. Eight of nine member labels and two of two class labels matched source granularity.

**Unspecified variables and omissions.** The source-only evaluator recorded 12 targets: nine named members, two class adjustments and one result-specific adjustment event with unspecified members. The last occurs in PMID 41013229: “only zinc maintained an independent inverse relationship with ΔCt Klotho in the adjusted model”. No AdjustedFor/2 expression represents that result-specific event; thus no such candidate reached the checker. The independent scorer matched the event via two accepted expressions sharing `model_2` (an adjusted-analysis declaration and the zinc prediction). Event-level coverage does not establish a zinc-specific covariate list. Neither checker generated missing claims.

## Calls and cost

| Stage | Provider responses | Provider cost, USD |
|---|---:|---:|
| Source-only reference inventory | 4 | 0.092072494 |
| Frozen opt-in SENF extraction | 14 | 1.145468650 |
| Checker evidence selection and decision | 12 | 0.058940177 |
| Independent reference scoring, including alternate-expression matching | 5 | 0.225649840 |
| **Total** | **35** | **1.522131161** |

The checker selects and judges in one request per claim. Its cost includes one validation retry. Reference scoring includes one validation retry. All provider responses reported cost; the failed sandbox DNS attempts never reached the provider. The deterministic excerpt comparator made zero model calls.

## Isolation and reproducibility

The selection protocol, stopping point, instructions and scoring criteria were frozen before abstract retrieval. PubMed returned zero IDs for the quoted-phrase class search and reported all three phrases unindexed. An amendment frozen before the replacement search and before extraction substituted indexed terms, excluded downloaded studies and retained the eligibility criteria, quota and cap. The remaining streams filled their predetermined quotas. The saved screening log identifies every candidate screened through the stopping point.

The inventory evaluator saw only each full abstract. Its four results were sealed before extraction. The extractor used the opt-in parent at `80191c18702a44341848a002995c539e53bfe384`. Its settings, decoder and parser source hashes, program and package versions matched the historical manifest. All 14 batches returned parser atoms and SENF payloads. The capture was hashed before auditing. Each evidence checker request used only the literal claim and its full abstract. The independent reference scorer received the sealed inventory, whole abstract and expressions, without stored excerpts or checker decisions. All three evaluators were isolated Kimi K3 contexts; shared model preferences can produce agreement on a debatable owner. Source fidelity here is LLM-assessed.

[Protocol](protocol.md) · [Freeze](freeze.json) · [Search amendment](class-amendment.json) · [Study selection](screening.json) · [Inventory seal](inventory-seal.json) · [Complete original capture integrity manifest](capture-seal.json) · [Claims, verbatim passages, original frame references and both judgments](claims.json) · [Target-level coverage](target-coverage.json) · [Per-paper comparison](by-paper.tsv) · [Model usage and cost](cost.json)

From the workspace root, `python3 -B pubmed_pilot/fresh_adjustment_audit/summarize.py` reproduces the comparison from saved artifacts without model calls.
