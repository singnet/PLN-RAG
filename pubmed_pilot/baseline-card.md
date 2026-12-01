# PubMed baseline card

The original Kimi K3 run processed 22 development abstracts at **38.87 abstracts per ingest hour** (2,037.55 seconds of summed paper ingest time). The audited pilot split contains 30 papers in 29 study groups. The 22 development papers form 21 groups. The eight reserved papers form eight groups. The AI-led review covered all 813 accepted outputs and found **296 distinct usable claims, or 13.45 per development abstract**. The owner reported a favorable spot-check of the first item and adopted AI-led review with personal oversight. The baseline is complete under this revised protocol. Human review minutes per abstract were not measured. [Reproduced metrics](baseline-card-results.json)

## Reproduce the measurement

From the SENF expansion folder, run `python3 pubmed_pilot/baseline_card.py report`. This checks original source hashes at capture revision `bf11ad37bde3915dbad4367c50b43857ceac6419`, the frozen corpus checksum, tapes, ingest records and saved frames. The pinned revision includes the baseline roles and exemplars. All measurements on this card use that original four-unit Kimi run, including its seven missing batch payloads. Later fixes and batching trials have separate outputs. [Frozen protocol](runs/kimi-k3-dev/protocol.json)

## Study-level split

Use [expansion-split.tsv](expansion-split.tsv) as the grouping and assignment file for future experiments. It contains all 30 PMIDs, the recruitment evidence and its source. Group papers from the same cohort, including overlapping survey cycles, before splitting or counting independent studies. The frozen corpus and original manifest retain their historical identifiers so the baseline checksum and captures remain reproducible.

The hearing and mobility analyses share NHANES 2001–2002. Both were already in development. The audit checked cohort names and recruitment descriptions across topics. No identified study spans the split. This compares studies at the recruitment-source level. Participant-level linkage was unavailable. The city for the 1988 two-sample handedness paper is unreported in its abstract, and both samples remain together. [Hearing analysis](https://pubmed.ncbi.nlm.nih.gov/26825862/) · [Mobility analysis](https://pubmed.ncbi.nlm.nih.gov/35783581/) · [1988 survey](https://pubmed.ncbi.nlm.nih.gov/3374805/)

## Source-checked development findings

The machine-assisted audit used the abstract body the parser actually saw. It counted one target per distinct source assertion. For classification it selected all explicit descriptions of the current study or analysis as cross-sectional. PMID 37656329 describes cross-sectional associations within a two-cohort comparison and was excluded from this study-design target. For the context-dependent relation it used the five sleep-duration and daytime-sleepiness comparisons enumerated before the run. It also inspected three deliberately selected failure examples outside that denominator. [Claim decisions and exact source anchors](baseline-audit.tsv) · [Original relation targets](reference_claims.tsv)

| Target | Source assertions | Directly usable | Other outcomes |
|---|---:|---:|---|
| Cross-sectional study design | 7 | 5 | One token-list frame lacks a study-to-design binding. One accepted classification has no stored frame. |
| Sleep duration and sleepiness | 5 | 2 | One loses population and modeling scope. Two preserve group statistics but require a derivation to compare the means. |

The two Lin-Kou findings retain the opposite weekday and weekend directions, a study argument, and separate study-linked population and location facts. Across these two narrowly defined targets, seven directly usable claims divided by 22 screened abstracts gives **0.318 target claims per development abstract**. This quantity covers only the two audited targets. It cannot estimate yield across all 813 accepted atoms.

Four audited outputs lost a qualifier: one in the twelve target assertions and three additional error probes. PMID 23674938 drops population and model scope in the association and promotes a hypothesized pathway to a person-level implication. PMID 39718197 drops the low-distress condition from the conclusion even though an earlier rule contains it. PMID 35783581 drops equality from the slow-gait threshold. These counts refer to selected output cases, with each affected case counted once. The 15 checks identified no reversed-role or mistaken-identity example. The audit does not establish their rate across development data. [Audit ledger](baseline-audit.tsv)

## Full development review and owner oversight

The review compared accepted outputs with the source units from the original four-unit Kimi run. A usable claim has a stored frame and enough information to state a distinct, source-supported assertion, including any substantive restrictions. Methods and study objectives count when rendered as such. A group of supporting atoms for one quantified finding counts once. Every accepted output is assigned to exactly one decision group. The verifier checks that all 22 development papers and all 813 outputs are present and that each usable output has a corresponding stored frame. This audit measures retained yield. It does not exhaustively enumerate facts absent from the generated output, test PLN proofs or independently validate rehearsal text. [Per-output decisions and source excerpts](full-paper-audit.tsv)

| Primary decision | Groups |
|---|---:|
| Directly usable | 296 |
| Lost qualifier | 119 |
| Missing or ambiguous argument bindings | 46 |
| Numeric representation needs correction | 45 |
| Changed assertion status or unsupported rule | 44 |
| Mistaken identity | 15 |
| Overgeneralization | 6 |
| Requires verified derivation | 4 |
| Supporting information or repeated assertions | 83 |
| Batch without a stored payload | 7 |

The seven missing-payload groups contain 118 accepted atoms. Their persistence failure was already diagnosed and repaired in a later revision. They yield zero usable claims in this original baseline. Across the 22 papers, usable yield ranged from zero to 33. The audit did not identify a clear reversal of both relation arguments. Lost conditions, misbound cohorts and malformed thresholds are counted under their primary categories. Several affected frames can arise from the same underlying mistake.

Three decisions illustrate what was excluded from the 296:

| Paper | Source compared with extraction | Decision |
|---|---|---|
| 37656329, batch 3, outputs 4–5 | The hazard ratio of 0.57 and its interval 0.37–0.86 refer to earlier-born women. The stored atoms assign them to later-born men. The batch begins in the middle of the numerical comparison. | Exclude the two outputs for mistaken group identity. |
| 39718197, batch 3, output 1 | The authors limit the hearing and social-support association to low psychological distress. The standalone conclusion omits that condition. | Exclude this conclusion from unqualified rehearsal. |
| 32811454, batch 1, output 8 | The study reports approximately 2,000 enrollees. The atom supplies a normal distribution with a spread of 100. | Exclude the unsupported spread. |

The owner reported that the first item looked good. The specific PMID and elapsed time were not supplied. This is one informal human spot-check. The review judgments and yield above are AI assessments. Human oversight minutes remain unmeasured. The optional timed-review command remains available for independent human adjudication. [Oversight record](oversight.json) · [Per-paper results](baseline-card-results.json)
