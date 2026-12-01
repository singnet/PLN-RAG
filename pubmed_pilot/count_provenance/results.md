# Count provenance and role expansion

The expanded registry correctly named both fillers on all six eligible frames from three fresh papers. Both arms already represented the corresponding group and quantity correctly. Retain the six entries as opt-in experimental mappings. Fresh observations support GroupSize/2 and ParticipantCount/2. EligibleCount/2, IncludedCount/2, SelectedParticipantCount/2 and SampleSizeDist/2 have replay evidence on inspected papers only. The parser implementation is pinned to f4afdadc9463675efde3938dbf359c3bc0fe0321 on nsdt/senf-count-provenance. [Registry audit](registry-audit.tsv) · [Freeze manifest](freeze.json)

## Provenance repair

The inherited linker selected the first entity or child frame's unit. A generic identifier such as “this study” could anchor a count to the study aim. The repair uses the reported count, including grouped digits or an exact PointMass, and sample-related wording to locate a unique candidate sentence. Adjustment statements use the named covariate with an adjustment cue. Adjusted odds ratios use the reported estimate with an AOR cue. When the match is missing or ambiguous, the repaired signatures keep the structural context and leave the citation span empty. These cues locate passages and still require semantic evaluation. The change covers the listed biomedical count and adjustment signatures.

Replay verified 227 saved batches and 3,444 frames across the original development capture, two batching captures, Card 3 and the subsequent sample-size pilot. The seven historically absent payloads remained absent. All differences in the provenance-only comparison were restricted to frame provenance fields. Of 46 changed citations, 34 moved to a different sentence and 12 became explicit abstentions. The repeated development runs do not constitute independent studies. In the previously scored eight-paper set, count support went from 5/10 to 10/10 and adjustment support from 8/10 to 10/10, including adjusted estimates. The earlier Card 3 regression sentence went from 0/4 to 4/4. These checks reuse already inspected passages. [Historical replay](historical-replay.json) · [Relink versus abstention](historical-change-types.json)

All eight previous non-SampleSize count outputs had positional labels. Six distinct binary signatures accounted for them. In PMID 36600934, the accepted EligibleCount and IncludedCount bind 4,680 eligible students and 4,654 included students to the same study at different stages. In PMID 32106087, GroupSize binds 695 to patients with depressive symptoms and 410 to controls without a psychiatric diagnosis. The complete repaired-baseline and expanded records matched after masking only the new role names. All five regression modules passed in the pinned offline runtime. [Implementation](../../PLN-RAG-counts/core/senf/extractor.py) · [Development comparisons](historical-replay.json)

## Fresh held-out results

Both arms used the repaired linker. A is the retained SampleSize and AdjustedFor registry; B adds six binary count entries. The eligible-frame denominator counts frames with one of the tested signatures. Source binding is LLM-assessed on distinct inventory targets with evidence pointers hidden. A separate LLM call judged resolved supporting sentences for all direct count outputs, including alternative predicates.

| PMID | Correct roles A → B / eligible | Group or stage binding A → B / source targets | Supporting links / count frames |
|---|---:|---:|---:|
| 35382779 | — / 0 | 3 → 3 / 3 | 0 / 3 |
| 36882002 | 0 → 2 / 2 | 2 → 2 / 2 | 2 / 2 |
| 33723649 | — / 0 | 3 → 3 / 3 | 3 / 3 |
| 33586840 | — / 0 | 1 → 1 / 3 | 0 / 1 |
| 34360143 | 0 → 3 / 3 | 3 → 3 / 3 | 3 / 3 |
| 32629949 | 0 → 1 / 1 | 1 → 1 / 1 | 1 / 1 |
| **Total** | **0 → 6 / 6** | **13 → 13 / 15** | **9 / 13** |

All 19 batches completed, covering 322 frames per arm. There were zero unreadable batches, wrong explicit filler assignments, newly unsupported count assertions, or lost faithful bindings. Seven of the 13 count frames had other signatures, including three ternary ParticipantCount frames. The two omitted source targets were 384 hairdressers and 384 controls in PMID 33586840; the accepted output retained the total of 768. In PMID 34360143 both arms kept the total of 65 and the separate intervention and control counts of 32 and 33. [Per-study totals](study.tsv) · [Study-by-signature rows including zeros](signature-study.tsv) · [Source, atoms, frames and judgments](audit.json)

**Evidence-link limitation.** All six newly labeled frames cited supporting sentences. Four other outputs had present but nonsupporting pointers: EnrolledPatientCount/2 and two EnrolledEyeCount/2 frames in the Beijing surgical series, and StudySubjectCount/2 in the Indian worker survey. These signatures fell outside the frozen repair. In a supplemental offline replay on identical fresh atoms, five citations moved from sentences omitting the quantity to sentences independently scored as supportive. The other eight pointers were unchanged. This yields 4/13 supporting citations under the inherited linker and 9/13 with the repair. No fresh paper was used to retune the linker. [Before and after excerpts](fresh-link-comparison.json)

The six PMIDs were frozen before abstract retrieval. A source-only evaluator inventoried 15 count targets before the single capture per paper. Selection enriched for group or recruitment language. The generator and evaluators shared a model family and used separate contexts. Some evidence-evaluator responses returned the stored frame ID rather than its packet alias. Both appeared in the input. One-to-one conversion recovered the judgments without changing their content; all six studies passed the original validation checks. [Recruitment check](recruitment.md) · [Sealed inventory](inventory.json) · [Shared captures](capture/) · [Paired frames](paired/) · [Response provenance](scoring-source-records.json)

## Executed PLN comparison

PeTTaChainer joined each decoded count with its paper provenance under the same frozen rule. The baseline decoder knew each tested predicate's argument order. The expanded decoder resolved the registered role names. Both used the same accepted atom, original truth value, normalization of integer PointMass counts, paper identity and queries. For example, both derived `PaperCount(pmid_34360143, group_size, control_group, 33)`; the swap assigning 32 to the controls produced no proof.

| Matched queries per arm | Valid conclusions proved | Negative controls without proof | Additional conclusions in B |
|---|---:|---:|---:|
| Fresh binary count frames, three contributing studies | 6 / 6 | 26 / 26 | 0 |
| Inspected eligibility/inclusion and patient/control contrasts, two studies | 4 / 4 | 16 / 16 | 0 |

The test covers paper-scoped count attribution. Three fresh papers supplied count claims only under other signatures or arities and therefore contributed zero positive queries to this rule. In development, the actual PLN proofs retained 4,680 as eligible and 4,654 as included and kept 695 and 410 with their own groups. The six fresh positive queries were also assessed source-faithful in both arms. The results establish equivalent conclusions for this positional decoder and rule. The measured gain is six explicit role pairs and improved sentence grounding. [Rule, paired premises, queries and returned proof traces](matched-pln.json) · [Matched PLN implementation](matched_pln.py)
