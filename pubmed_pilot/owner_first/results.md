# Owner identification before scope judgment

**Revise the comparison step before an unseen-passage test.** The candidate rejected all four paper-broadening variants on the inspected challenge, improving three decisions over the equal-passage current checker. It retained three of their four valid originals. A correctly identified model family was subsequently rejected at comparison, and a separate valid cross-sentence cardiovascular binding was lost. The advancement condition was therefore unmet.

## Controlled comparison

Each current/candidate comparison used the same selected source strings, in their archived order. The current checker was run again on those strings. Comparing against its historical whole-abstract decisions would also change its input. The candidate's first call received only the passages; identical passage arrays shared one owner record. The second call received the sealed record and the claim. The candidate reused the current checker's type field and its membership decision on unlisted variables. The extractor, registry, and passage selector were untouched. The model/configuration was Kimi K3 at temperature zero. This is a single realization per unique input, with LLM-assessed judgments on the frozen development labels.

| Development result | Current on identical passages | Owner-first candidate |
|---|---:|---:|
| Paper reporting: valid originals admitted | 10/10 | 10/10 |
| Paper reporting: still-valid owner edits admitted | 7/8, one abstention | 8/8 |
| Paper reporting: unsupported roster variants admitted | 0/2 | 0/2 |
| Exact attribution: valid originals retained | 10/10 | 8/10 |
| Exact attribution: unsupported variants admitted | 3/10 | 0/10 |
| Exact attribution: unsupported variants explicitly rejected | 6/10 | 9/10 |
| Exact attribution: abstentions on variants | 1/10 | 1/10 |
| Paper broadening rejected at exact scope | 1/4 | 4/4 |
| Valid originals paired with paper broadening retained at exact scope | 4/4 | 3/4 |
| Named-analysis swaps rejected at exact scope | 3/4, one abstention | 3/4, one abstention |
| Legitimate collective reporting controls retained at exact scope | 2/2 | 2/2 |

The paper readout asks whether the paper reports the particular adjustment anywhere. The exact readout requires the owner at the specificity supplied by the source. At exact scope the candidate explicitly rejected fewer than four named swaps; its fourth decision was an abstention. The earlier whole-abstract checker had rejected all four. On identical passages, neither method rejected that fourth swap.

## Source owner and final judgment

The masked pass produced 17 distinct sets of owner records for 23 items. Every nonempty owner span was a verbatim substring of a supplied passage. Reviewing these sets against their inputs gave **14 complete and 3 partial**. One complete set correctly recorded an unspecified owner because the passage omitted the endpoint. Of the three partial sets, one merged successive stages of a Cox regression, one recorded “Results” without its supplied linear-regression antecedent, and one isolated generic model nouns while leaving their identifying modifiers in the associated adjustment fields. This count measures source-record quality independently of final decisions.

| PMID | Masked evidence | Candidate exact attribution |
|---|---|---|
| 41013229 | “Model 2” | Retained model-2 fiber intake and rejected the study owner. The current passage-only arm also rejected that broadening. |
| 41042455 | “linear or logistic regression models” | Retained that collective family for BMI and rejected the paper owner. |
| 39284225 | “Multinomial logistic regression models” | Rejected the paper owner **and** the valid family claim. The comparison read the canonical singular symbol as one particular model. The source identification was correct. |
| 37744485 | “age-adjusted linear regression model”; the broadening passage also described a model adjusted for age and comorbidities | Retained the named age-adjusted model and rejected the study owner. |
| 35670958, 39423936 | The numbered models and their adjustment lists | Retained both valid originals and rejected both model-1 substitutions. |
| 36441007 | “Results” in “Results were adjusted for age, gender, body mass index (BMI), and APOE ε4.” | Retained the collective results assertion and rejected assigning it to the subgroup MMSE follow-up. |
| 39198601 | Original: “Cox regression analysis” and two adjustment clauses. Swap: no cardiovascular endpoint in the selected passage. | Rejected the correct additionally adjusted cardiovascular model and abstained on its age-only swap. |
| 41087204 | “multivariate logistic regression analysis” | Retained potential confounders and rejected the hip-circumference refinement. |
| 39227021 | “We” in “We adjusted for significant covariates as assessed in baseline characteristics.” | Retained the explicitly broad class assertion and rejected parity from the baseline roster. |

**Insufficient evidence versus interpretation.** The previously sealed passage assessment marked 22/23 items sufficient for exact attribution. On the one insufficient passage (the cardiovascular swap), the masked pass left both owners unspecified. Age adjustment and additional smoking adjustment are visible as separate steps, but the fragment cannot identify them as cardiovascular. Both equal-input arms abstained. On the sufficient original from the same study, the cardiovascular endpoint and both stages were present. The owner recorder merged them, and the comparison rejected the symbolic owner. The other newly rejected valid original, in PMID 39284225, had both a sufficient passage and a complete family record. Its failure arose in symbol-to-owner comparison. Neither failure calls for changing passage selection.

**Family-to-member narrowing control.** A separate constructed diagnostic reused the sealed “linear or logistic regression models” passage and owner record from PMID 41042455. Changing only the owner to the linear model kept the paper-reporting claim true. The current arm also admitted exact attribution; the candidate correctly rejected it. The carried-forward type on this extra item was **class** for BMI, reproducing the typing failure even with a correct scope judgment. This control was added after the primary run, is excluded from its denominators, and is not unseen evidence. [Narrowing control and decisions](family-control/result.json)

## Three known natural errors

| Emitted claim | Paper reporting, current / candidate | Exact attribution, current / candidate |
|---|---|---|
| PMID 39423936, UK Biobank study / age | Admit / admit | Reject / reject |
| PMID 41042455, study / BMI | Admit / admit | Admit / reject |
| PMID 39227021, study / BMI | Reject / reject | Reject / reject |

These are selected diagnostics, separate from the ten constructed pairs. There is no natural-error prevalence estimate.

## Membership and type

Both passage-only arms rejected the two constructed roster-to-member substitutions. The candidate inherited the current type field in all 23 items. Both arms had 9/10 source-licensed types correct on originals, 8/10 on constructed variants and 2/3 on natural errors. The historic whole-abstract BMI-as-class error in PMID 41042455 did not recur in the passage-only current draw. Both passage-only arms returned member there, so the candidate receives no type-repair credit. Both also typed the qualified potential-confounder original in PMID 41087204 as unspecified, and typed the two roster substitutions as members where the licensed source adjustment was a class.

## Artifacts

[Comparison design](protocol.md) · [Frozen inputs and code hashes](design.json) · [Owner records and exact wording](owner-identification.tsv) · [Owner record seal](dev/owner-seal.json) · [Paired passages, decisions and sufficiency flags](paired.json) · [Per-paper and per-error counts](scores.tsv) · [Provider usage](usage.json)

The primary experiment used 23 current checks, 17 blind owner identifications and 23 comparisons, totaling $0.742774043. The separate narrowing control used two additional responses costing $0.018203950. Run `python3 -B pubmed_pilot/owner_first/summarize.py` to reproduce its tables from the saved results offline.
