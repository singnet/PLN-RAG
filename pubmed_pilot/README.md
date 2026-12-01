# PubMed SENF baseline

The baseline uses the parser, registries and ingestion service at PLN-RAG commit `4aa9fb779c53c057f2a39f060c848b2f207cc5a6`. The capture script on `nsdt/senf-pubmed` observes the existing ingestion path. This directory owns the experiment inputs and outputs.

The [baseline card report](baseline-card.md) records the audited split, original-run throughput, full AI-led claim review and owner oversight.

[Card 2 · Ranked gaps and registry pilot selection](registry-gap-report.md) traces the original development decisions from source through generation, canonical parsing and SENF.

[Card 3 · Two-arm adjustment role pilot](adjustment_pilot/protocol.md) uses eight development examples from four studies. The [development replay](adjustment_pilot/development-replay.json) verifies that the LLM draft labels all eight pairs and preserves all eight source-faithful claims. The [completed two-arm holdout comparison](adjustment_pilot/results.md) correctly labeled four pairs in one study and found a shared source-sentence attribution error on all four.

The [fresh sample-size pilot](sample_size_pilot/results.md) tested one additional role entry on eight new studies. Both eligible frames gained correct names across two papers. The [study-by-relation table](sample_size_pilot/study-table.md) separates role coverage, source fidelity and evidence linking.

The [count provenance and recruitment-stage expansion](count_provenance/results.md) reports historical replay, six fresh studies, and matched PLN proofs on the same accepted claims.

The [within-paper adjustment scope test](analysis_scope/results.md) checks which of two analyses owns a covariate, whether the stored frame cites its supporting sentence, and whether the comparator acquires the same adjustment.

The [analysis-specific extraction comparison](scope_followup/results.md) reports the frozen hint on fresh papers, four closed count-link regressions and the matched within-paper adjustment proof.

The [adjustment owner and membership experiment](adjustment_membership/results.md) compares hint off, the frozen analysis hint and its one-hunk revision against a sealed source inventory on six fresh whole papers.

## Selection and split

On 24 November 2026 we selected 30 primary-study PubMed records as a purposive pilot. The three sleep papers were already inspected in design discussions and are development examples. The other 27 broaden the language, instruments, populations and comparators encountered by SENF. Frequencies describe this sample. The selection does not estimate the prevalence of registry gaps across PubMed.

The searches used PubMed-indexed pages and these terms:

| Topic | Search terms |
|---|---|
| Sleep | sleep duration daytime sleepiness school adolescents cross sectional |
| Hearing | hearing audiometry older adults population cross sectional hearing loss social isolation |
| Vision | refractive error myopia school children prevalence outdoor time; outdoor time myopia schoolchildren India Ireland |
| Mobility | older adults grip strength community dwelling gait speed cohort cross sectional |
| Activity | physical activity sedentary time walking observational older adults; accelerometer older adults Portugal Belgium Japan |
| Handedness | handedness prevalence survey handedness inventory adults country |

We selected original studies on measured traits or outcomes and set aside reviews and meta-analyses. The stable identifiers in `manifest.tsv` define the sample. Search rankings may change. Each record has a study-group key. Named cohorts and settings support grouping where known. Paper-level keys explicitly retain uncertainty about shared participants. Eight records with distinguishable settings or named cohorts are reserved and 22 are available for development. Before confirmatory scoring, check source descriptions for overlapping recruitment across splits and document any exclusions. Reserved means withheld from registry tuning. Metadata and search snippets were visible during selection.

## Human review

`reference_claims.tsv` contains five independently enumerated development targets drafted from three abstracts before running the parser. The enumeration covers directly reported relationships between sleep duration and daytime sleepiness, including group comparisons; it excludes background hypotheses, indirect paths, unrelated endpoints, and repeated restatements in conclusions. These are machine-assisted review targets awaiting human adjudication. Count each target once per paper. This denominator covers only that relation and those three abstracts.

For each reviewed claim, record PMID, study group, source span, batch and tape call, generated atom, parser-filtered atom, backend-accepted atom and frame. Record the first stage where meaning changes and the impact on interpretation, rule application or wording. Track missed targets, unknown predicate/arity, wrong direction, erroneous identity and lost polarity, uncertainty, attribution or scope separately. Record actual reviewer minutes per abstract. Report correctly retained claims as well as new errors. Run the original registry first and decide the second relation from development yield.

## Running the baseline

From this directory, prepare the corpus with the standard library:

```sh
python prepare.py
```

This requests the 30 PMIDs together from NCBI EFetch, selects the primary abstract, preserves structured labels and inline text, and writes source checksums. A local EFetch XML response for the same PMIDs can be supplied with `--xml FILE`. Existing output is protected against replacement.

From the fresh PLN-RAG checkout, in a configured PLN-RAG runtime:

```sh
python scripts/capture_senf_ingest.py ../pubmed_pilot/corpus.jsonl ../pubmed_pilot/runs/baseline-dev
```

With Compose, use the configured environment file for the model settings, mount the pilot directory and run from the pinned image built from this checkout. Ollama must serve the configured embedding model and Qdrant must be reachable. For example, from PLN-RAG:

```sh
docker compose --env-file '../../../PLN-RAG and related experiments/PLN-RAG/.env' run --build --rm \
  -v "$PWD/../pubmed_pilot:/pilot" pln-rag \
  python3 scripts/capture_senf_ingest.py /pilot/corpus.jsonl /pilot/runs/baseline-dev
```

Each attempt uses an isolated atomspace and unique Qdrant collection. The repository's generation tape stores actual model inputs and raw outputs. Per-batch audit records link tape call indices to source units, canonical parser outputs, reasoner inputs, accepted atoms and the resulting SENF payload. Timing fields separate generation, reasoner admission and final SENF preparation. PLN proof execution belongs to the later reasoning experiment. Rerunning the same command skips completed abstracts and preserves incomplete attempts. An output directory locks its input checksum and effective configuration. The default selects development papers; use a separate output directory and explicit `--split reserved` for confirmation after the registry variants are frozen.

## First session

The branch was created at the pinned baseline. All 59 existing extractor, exemplar and temporal tests passed. An offline synthetic XML exercise checked manifest order, inline text, split sizes, source checksums and rejected malformed selections. A synthetic generation tape round-tripped through the repository's capture and replay methods. The full replay test module could not collect in the available pytest environment because it lacks pydantic-settings.

An extractor-only diagnostic supplied the flat atoms `(IsA koro field_mouse)` and `(IsA field_mouse mammal)` against individual-membership and class-inclusion sentences. Both produced Instance/EntityRef, Class/KindRef and one kind assertion. Inspect whether the live parser uses a rule or other representation for class inclusion before attributing a classification failure to the registry.

The session shell could not resolve the EFetch or model-provider hosts, access the Docker socket, or connect to the local services. The corpus XML and live generation tape are outstanding. No PubMed error rate, throughput or review-time measurement is available yet.

## Live run on 24 November 2026

With approved network and Docker access, NCBI returned all 30 selected abstracts. The frozen `corpus.jsonl` has SHA-256 `519bd078fe3c4fddb8f2ecca56998cc4ba8d64f1cbde6316d1c80e14e060f67d`. All individual text hashes and the 22 development / 8 reserved assignments were verified.

The first development attempt used the installed `pln-rag-senf-experiments:latest` runtime with the pilot checkout mounted read-only. The runtime PeTTa and PeTTaChainer commits matched the Dockerfile pins. The captured source hashes matched the checkout. Existing Qdrant and Ollama services were reachable.

The configured `openrouter/openai/gpt-4o-mini` request for PMID 20724214 returned HTTP 401 with the provider message “API key expired.” The attempt under `runs/baseline-dev/20724214/c7a51cdec4204641b2efdaeba0423d19/` contains zero generation responses and zero accepted atoms. This is an authentication failure and contributes no extraction-quality observation. The development run can resume from `runs/baseline-dev` after credential renewal.

On 26 November the updated key passed OpenRouter's credential check (HTTP 200). The retry reached model routing. OpenRouter returned HTTP 404 and reported that the omegahive workspace model guardrail excluded both eligible endpoints for `openai/gpt-4o-mini`. Attempt `3f0b76612e924c2fbe3eb66fd765d3b1` captured zero generation responses. All 22 development papers remain pending. Resuming the same protocol requires workspace authorization for this model. A different approved model requires a separately identified run.

## Kimi K3 development baseline, 26 November 2026

The Kimi run completed all 22 development papers in 33 minutes 58 seconds of summed per-paper ingest time. The eight reserved papers stayed out of the run. The run-specific model override was `openrouter/moonshotai/kimi-k3`. The corpus and SENF implementation match the frozen protocol. Each paper used an isolated atomspace and collection. The container exited successfully.

| Measure | Count |
|---|---:|
| Live generation calls / input batches | 69 / 69 |
| Raw statements generated | 810 |
| Post-parser statements accepted by the reasoner | 813 |
| Post-parser rejections reported by the service | 0 |
| Batches with a decodable SENF payload | 62 / 69 |
| Papers with at least one SENF payload | 20 / 22 |
| Frames in those payloads | 836 |
| Frames with at least one positional role | 756 / 836 (90.4%) |

The canonical parser transforms generator output, including deduplication and materializing grounded premises. Counts at those stages can differ. Acceptance measures successful backend ingestion. Establishing source fidelity requires separate review.

**Loss of whole batches.** Seven batches across five papers contained 118 accepted atoms and produced no stored SENF record. Reconstructing their payloads from the captured text and accepted semantic atoms reproduced the failure in all seven. In each, at least one rule placed a variable in the first argument of `IsA`. The extractor represents the variable as a ValueRef, while the strict v7 decoder requires an EntityRef there. As a diagnostic, excluding the nine implicated source atoms across those batches made all seven reconstructed payloads readable, yielding 125 frames from the remaining atoms. This shows the impact on unrelated statements. A production fix should preserve rule variables, grounded classification, and batch provenance. This diagnostic made no changes to the capture.

| PMID | Affected batches (1-based) | Accepted atoms in those batches |
|---|---|---:|
| 32811454 | 3 | 10 |
| 3371011 | 1, 2 | 31 |
| 33713556 | 2 | 18 |
| 3374805 | 1 | 20 |
| 35783581 | 1, 2 | 39 |

**Relation review.** In PMID 20724214 both weekday and weekend associations survived as separate `DirectlyCorrelatedWith` atoms. Their study and variables occupy three generic argument slots. Timing and direction remain in compound entity names. In PMID 23674938 the inverse association is explicit, but the generator also emitted a person-level implication from short sleep to somnolence for a passage describing a hypothesis. Assertion status needs checking upstream. In PMID 31978864 the short-, long-, and normal-duration groups retain separate sleepiness-score summaries. The generated comparison rules compare distribution objects. Their execution and the resulting wording require a PLN and rendering check. These are source spot-checks, without independent adjudication.

**Next experiment.** Replay the seven affected batches through a targeted classification fix first. Then compare manual and LLM-assisted role mappings against the same cached generation. Rank entries by cross-paper coverage and consequences for reasoning. For example, `AssociatedWith/2` occurs ten times in one paper, while `AdjustedFor/2` occurs eight times across four. A positional-role count alone does not establish semantic error. Keep the eight reserved papers for confirmation after freezing the variants.

The [verified summary](kimi-k3-dev-summary.json) gives counts by paper and by predicate/arity. The [capture directory](runs/kimi-k3-dev/) contains the protocol, raw generation tapes and per-batch SENF records. Recompute the structural summary from the expansion workspace with `python pubmed_pilot/verify_capture.py pubmed_pilot/runs/kimi-k3-dev`.

## Classification fix and Kimi cost comparison, 26 November 2026

Branch commit `6d2e9f2` accepts a variable subject and concrete kind in an `IsA` rule premise or conclusion. The decoder retains the variable without adding a grounded kind assertion. In offline replay of the 813 accepted atoms, all 69 batches produced a decodable payload. The 62 previously readable payloads compared equal field-for-field. The seven repaired batches produced 152 additional frames across five papers, for 988 frames overall. The earlier count of 125 frames was from a diagnostic that dropped offending rules. The fix retains those rules. In the pinned runtime, 258 focused extractor, persistence, temporal, exemplar, parser, generation-replay and service tests passed.

Run `python3 /pilot/replay_classification.py /pilot/runs/kimi-k3-dev` from the patched checkout inside the PLN-RAG runtime with the pilot directory mounted at /pilot. To verify the original run from the host, pass `--source-revision bf11ad3` to `verify_capture.py`. The original run and its recorded source hashes remain the baseline.

Commit `b7509ee` adds per-response generation ID, model, provider, prompt/completion tokens, cache and reasoning counters, provider-reported USD, and LiteLLM's cost field to future capture records. Fields can be unavailable. The verifier sums known provider charges and reports the count of priced responses. The original November 26 baseline lacks those IDs and counters.

### Six-call prompt comparison

The compact DSPy program keeps all 12 demonstrations, their reasoning and output examples, the instruction text and the full PLN spec in the live request. In demonstrations 2–12 it replaces the duplicate spec with a reference to the first demonstration. Formatting the same 69 logged inputs offline reduces message content from 3,547,125 to 1,866,699 characters (47.4%). The default parser still loads the original program. The compact artifact can be regenerated with `compact_program.py` and selected for an experiment through `CANONICAL_PLN_NL2PLN_MODULE_PATH`.

The [live trial](prompt-cost-trial/) paired one results batch from each of the three previously inspected sleep papers with its original captured context. Each prompt ran once per batch on Kimi K3. Relace served all six responses. This compares raw extraction on fixed inputs. Changes to what gets ingested, retrieved as later context, proved or rehearsed require an end-to-end comparison.

| Metric over three batches | Original | Compact |
|---|---:|---:|
| Provider-reported charge | $0.26026 | $0.08024 |
| Prompt tokens | 44,891 | 23,837 |
| Completion tokens | 22,910 | 6,898 |
| Reported cached prompt tokens | 25,600 | 9,216 |
| Prelisted relationships identifiable in raw statements | 5/5 | 4/5 |

The six calls cost $0.34050 together. The compact arm used 46.9% fewer prompt tokens and cost 69.2% less in this sample. The original also generated much longer completions on two of the three batches. Provider-reported charges are used directly. One response reported more reasoning tokens than completion tokens, so those fields should not be added or used to reconstruct its bill.

| PMID | Observed charge, original / compact | Source spot-check |
|---|---:|---|
| 20724214 | $0.02678 / $0.02485 | Both captured the opposing weekday and weekend sleep relationships. The charge differed by only about 7% on this batch. |
| 23674938 | $0.07877 / $0.01639 | The original captured the reported inverse sleep-duration association and its coefficient. The compact output omitted it and returned a person-level implication about academic performance. |
| 31978864 | $0.15470 / $0.03899 | Both retained the short-versus-normal and long-versus-normal comparisons. The compact variant omitted several secondary significance values. |

The five-item tally checks relationship presence and direction in generated statements. It does not grade all scope, provenance, numeric or assertion-status requirements. The small development sample and a single draw per prompt do not establish a corpus-wide savings rate. Keep the original prompt for scored research until a candidate has demonstrated adequate fidelity on a broader development sample.

### Cost controls in priority order

1. Reuse the original accepted atoms and source text for registry, persistence and rendering changes. The full classification replay needed zero paid requests. Keep the per-paper checkpoints for interrupted live runs.
2. Test eight units per request with the current 2,000-character cap. The production chunker produces 41 batches on the 22 development abstracts, versus 69 with four units. Raising the cap to 4,000 produces the same 41. This is a 40.6% reduction in logical requests. The paired live comparison below measures the actual spend and spot-checks source fidelity. Keep paper boundaries and inspect omission rate, output length, truncation and later context.
3. Use actual billing and source review together. Give compact prompts a paired comparison against the original on additional development topics before promotion. Prioritize source-supported claims per dollar and missing findings by relation. Consider a targeted retry only when a source-based coverage check detects a missing result; syntactic validity alone would have passed the incomplete extraction in PMID 23674938.

From the PLN-RAG working directory, `python3 /pilot/compare_prompt_cost.py` reproduces offline prompt and batch estimates. Its explicit `--live-directory` option makes paid requests for missing trial pairs. The eight reserved papers have not been used for prompt selection.

### Live Kimi batching comparison, 26 November 2026

Doubling the limit from four to eight text units saved $1.17489 (36.2%) over the 22 development abstracts. Eight units was cheaper on 19 papers, with the three exceptions at PMIDs 26825862, 35783581 and 31943000. The experiment cost $5.32157 in total.

| Completed development run | Four units | Eight units |
|---|---:|---:|
| Abstracts / identical ordered source units | 22 / 243 | 22 / 243 |
| Logical calls / priced provider responses | 69 / 69 | 41 / 41 |
| Provider-reported USD | $3.24823 | $2.07334 |
| USD per abstract | $0.14765 | $0.09424 |
| Prompt tokens | 1,026,740 | 604,823 |
| Cached prompt tokens | 887,296 | 525,824 |
| Completion tokens | 278,323 | 178,482 |
| Raw generated atoms | 766 | 617 |
| Accepted atoms | 784 | 623 |
| Decodable SENF payloads / frames | 69 / 981 | 41 / 796 |
| Frames with positional roles | 873 | 701 |
| Sum of per-paper ingest minutes | 47.2 | 29.9 |

Both arms used the original DSPy program at PLN-RAG revision `b7509ee`, Kimi K3 via Relace, a 2,000-character cap, and the same ordered inputs. Each processed a fresh isolated store and could retrieve its own earlier batches as context. Up to three papers ran concurrently and the first arm alternated by paper order. The timing row sums per-paper durations. Prompt cache hits accounted for about 86% and 87% of input tokens respectively. All completed runs reported every charge, had no additional capture attempts, and passed SENF decoding. Parser transformations can add atoms between raw generation and acceptance. Counts may include duplicates and do not measure correct claims.

OpenRouter returned a normal stop for all 110 generations, with zero cancellations or length-limit stops. The prices from the metadata lookup and the captured usage fields agree to within one millionth of a dollar in aggregate absolute differences. [Per-response stop records](batching-finish.jsonl) · [OpenRouter generation metadata](https://openrouter.ai/docs/api/api-reference/generations/get-generation)

[Source review of ten findings](batching-review.md) · [Per-paper costs and counts](batching-results.json) · [Raw captures](runs/batching-kimi/)

Use four units as the baseline for the first scored NSDT comparison. Eight units is a lower-cost development option. Before promoting it, score explicit, source-faithful comparisons and qualifiers on more development claims. The eight-unit output kept both Epworth comparisons numerically but would need a numeric derivation for rehearsal. Both settings also strengthened at least one hypothesis beyond the evidence in the passage. A new paid extraction is unnecessary for reviewing these outputs or testing registry changes against them. These results use one generation per batch and provide no estimate of downstream learner performance. All eight reserved papers were excluded.

Run `python3 pubmed_pilot/compare_batching.py` from the workspace root to verify both captures and reproduce the per-paper summary without making a model call.

### First comparison registry replay

The opt-in `SENF_ROLE_REGISTRY=comparison_v1` at PLN-RAG commit `651e89e` assigns `LeftOperand` and `RightOperand` to binary `GreaterThan`, and `Study`, `ComparedGroup` and `ReferenceGroup` to ternary `HigherAverageESS`. The baseline registry remains the default. The first signature recurred across studies. The second covers the explicit Epworth group comparisons from the source review. It has been observed in only one development paper.

Both batching runs used the same 22 development papers. Replay used the original accepted atoms, source text and sentence IDs. Baseline preparation exactly reproduced all 110 saved payloads. Comparing the complete payloads under the two registries found changes only in the expected role names. The counts below include comparisons in rule premises as well as assertions.

| Check | Four units | Eight units |
|---|---:|---:|
| Frames receiving named roles / all frames | 19 / 981 | 19 / 796 |
| GreaterThan / HigherAverageESS frames changed | 17 / 2 | 19 / 0 |
| Affected papers | 8 | 9 |
| Baseline stored batches accepted under comparison_v1 | 59 / 69 | 31 / 41 |
| Regenerated batches accepted under comparison_v1 | 69 / 69 | 41 / 41 |

In PMID 31978864, the four-unit output binds `study_1` to both Epworth findings, `short_sleep_duration` or `long_sleep_duration` to the compared group, and `normal_sleep_duration` to the reference group. The threshold premises preserve opposite operand orders for under eight and over ten hours. The study identifier is explicit here; the population and age range are separate atoms. The eight-unit output still contains the group means and has no explicit group comparison to label. Replay created no new evidence, performed no numeric derivation and cost $0 in model calls.

Use the registry recorded for each run when recalling its saved payloads. A change in role names was sufficient for the existing recall validator to reject 20 historical batch payloads under the candidate. Original captures remain available and the baseline parser still validates all 110. Replay regenerates the candidate in memory without rewriting the captures.

The regression fixtures exercise role bindings under paraphrase, reversed groups, a changed study, opposite threshold directions and an unknown arity using supplied atoms. A separate development check passed the two Epworth comparisons and their study design to PeTTaChainer. The positional baseline with a decoder that knows the argument order and the named-role decoder both proved the two observed group comparisons. Both rejected reversed groups and a different study, and both rendered the same two rehearsal sentences. [Development proof traces and rendered sentences](development-role-proof.json)

[Per-frame changes and recall counts](comparison-role-results.json) · [Offline replay script](replay_comparison_roles.py)
