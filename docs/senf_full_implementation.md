# SENF Full Implementation Map

## PubMed pilot release

The selected NSDT configuration uses the inherited canonical DSPy program (`data/simba_canonical_pln.json`, SHA-256 `98453b8d866ff0158c7850df7ebc30c733537d19a4b4558d3e85ef9e7047754e`), ordinary SENF frames with sentence evidence, and beam TransWeave. Select `PARSER=canonical_senf_pln` for SENF ingestion. The application's general parser default is `canonical_pln`. The pilot used `openrouter/moonshotai/kimi-k3`, four text units per batch and a 2,000-character cap. The two extraction hints default to false. Some frozen comparisons deliberately enabled the analysis hint for both arms.

| Option | Effect |
|---|---|
| `SENF_ROLE_REGISTRY=baseline` | Inherited default role dictionary. Unmapped signatures use positional roles. |
| `comparison_v1` | Experimental named roles for GreaterThan/2 and HigherAverageESS/3. |
| `pubmed_count_base` | Adds AdjustedFor/2 and SampleSize/2 to the inherited roles. |
| `pubmed_count_expanded` | Extends the count base with EligibleCount, IncludedCount, GroupSize, SampleSizeDist, ParticipantCount and SelectedParticipantCount, each at arity two. |
| `SENF_ANALYSIS_SCOPE_HINTS=true` | Enables the model-ownership cues at revision `80191c1`. Inspect source scope and class membership before using a claim. |
| `SENF_COLLECTIVE_MODEL_HINTS=true` | Enables the frozen ingest-only cue for coordinated model families. Live validation of this separate hint was limited to an inspected example. |

Count and adjustment citation repairs run in the extractor independently of role names. Four inspected count links cover 768 study subjects, 94 patients, 41 FS-LASIK eyes and 53 SMILE eyes. The two subgroup counts of 384 were absent from extraction. Positional claims can already be source-faithful. New role names earn representation coverage separately from a new claim or proof. The owner checker remains an offline audit tool.

The six-paper validation recovered 15/21 source targets and 15/16 targets recoverable from the accepted facts with either readout. Five misses originated in extraction and one in the supporting passage. The owner-first checker passed one of six unseen exact-attribution pairs versus three for its predecessor. On the five-paper prompt comparison the inherited program recovered 50/58 bindings, the revised examples 49/58. The stroke rehearsal exercise produced identical text in both representations and established an integration control. These results give no basis for promoting the deferred readout, changing the generation default, or claiming a learner advantage.

### Revisions and evidence

The comparison base is `4aa9fb779c53c057f2a39f060c848b2f207cc5a6` on `senf-full-transweave`. The selected implementation descends from the PubMed decoder and comparison roles at `651e89e10bdc71e16deef5f817c6dc9128a8d19f`, count repair at `f4afdadc9463675efde3938dbf359c3bc0fe0321`, and scope/link repair at `80191c18702a44341848a002995c539e53bfe384`.

| Published branch | Contents |
|---|---|
| `nsdt/senf-pubmed-final` | Selected runtime, compact inspected count fixture, and read-only replay tools. |
| `nsdt/senf-adjustment-membership` at `68696012b77a937d742480bdc070a94ac0701fed` | Deferred revision of the opt-in membership and scope hint. |
| `nsdt/senf-readout-frozen` at `2e276562755ec4767f2932e628f40ad0673d5599` | Exact seven implementation/test files pinned by the deterministic readout freeze, including its collective extraction option. |
| `nsdt/senf-pilot-evidence` at `20baf76db5335a58eb09bdb7403d84488fe64513` | Original proposals, frozen optional DSPy programs, offline checkers and prompts, study tables, judgments and pilot reports. Start at `pubmed_pilot/ARCHIVE.md`. |

Full external fixtures live in the original research workspace's `pubmed_pilot/`. The evidence branch retains a curated subset under the same paths. The original run directories, raw provider responses, blinding packets and model checkpoints are external to the runtime release. Capture hashes identify the historical artifacts even when the original extractor omitted a frame.

### Verify from a checkout

From the checkout root, use the pilot runtime with Python, DSPy, Pydantic and the repository's pinned PeTTa/PeTTaChainer dependencies installed. The recorded local Docker image ID is `sha256:4ff0a1c4069ceaeb20460f7ca6981454c7ac59fda6e88ead5a8d7f40520f67aa`. Bind-mount the checkout at `/app` and its tracked `data/` directory separately at `/app/data`. The image declares a nested volume there. Use `/app` as the working directory. For the extended commands, mount the complete external pilot directory read-only at `/pilot`. The test suite uses local fixtures and an offline placeholder key.

```sh
export OPENAI_API_KEY=offline PYTHONDONTWRITEBYTECODE=1
python3 -m pytest -q -p no:cacheprovider tests
python3 scripts/replay_senf_pubmed.py
python3 scripts/replay_senf_pubmed.py --pilot /pilot
python3 scripts/verify_senf_pilot_seals.py /pilot
SENF_ROLE_REGISTRY=pubmed_count_expanded python3 scripts/replay_senf_readout.py /pilot
```

The count replay verifies the original atoms, frame contents and roles across 95 frames, then checks the four repaired citations against their reviewed passages. The six-paper replay prepares and revalidates the original records under the registry used for that capture. To test both real retrieval APIs, repeat the last command with `--qdrant` and set `QDRANT_URL` to a reachable Qdrant service. It creates and removes unique temporary collections with fixed vectors. The offline replays require no live generation, paid requests or Ollama embeddings.

## Scope

This document maps the practical, finite SENF and TransWeave work proposed in
the design PDF to the implementation in this repository. The mapping uses the
MVP phases as engineering boundaries rather than claiming that the Python data
structures implement the full mathematical objects used by the PDF.

The implementation deliberately excludes full Homotopy Type Theory (HoTT),
univalence, higher inductive types, and infinity-groupoids. There is no proof
assistant, univalence axiom, path induction, higher-cell representation, or
machine-checked correspondence between the bounded algorithms here and those
theories. `Entity`, `IdentityEdge`, frame alignment, and branch ancestry are
finite application records and heuristics. Terms such as identity, transport,
fibration, or weave must be read in that practical sense.

The production-safe baseline remains `canonical_pln`. SENF is selected with
`PARSER=canonical_senf_pln`; several consequential behaviors remain separately
opt-in. Configuration defaults are defined in `config.py`. Docker Compose
currently forwards only the feature-provider settings in `docker-compose.yml`,
so other SENF settings must be added to that service environment or supplied by
another deployment mechanism before they can be changed in the container.

## End-to-end path

1. `parsers/canonical_senf_pln_parser.py` subclasses the canonical parser, so
   canonical generation, symbol normalization, statement validation, and query
   fallback remain authoritative.
2. `core/senf/extractor.py` deterministically projects accepted named MeTTa
   statements and their source text into the typed records in
   `core/senf/types.py`.
3. `core/senf/feature_provider.py` may obtain advisory evidence. The evidence is
   validated by `core/senf/features.py` and attached only to exact existing
   mention spans by `core/senf/feature_binding.py`.
4. `core/senf/exemplars.py` scores registered exemplars and
   `core/senf/identity.py` builds a graded, conflict-aware identity graph.
5. `core/senf/weave.py` aligns query frames with recalled source frames by the
   configured beam or hierarchical engine. The hierarchical polish is in
   `core/senf/weave_hierarchy.py` and its bounded Sinkhorn solver is in
   `core/senf/sinkhorn.py`.
6. SENF signals influence candidate ordering through
   `core/query_scoring.py`. Optional executable adapters are generated by
   `core/senf/bridge.py`.
7. With Stage 7 enabled, `core/senf/temporal.py` authorizes branch and interval
   transport and compiles a bounded, query-local ordinary MeTTa theory.
8. `core/service.py` validates and executes candidate-specific transient
   statements through `core/reasoner.py`; they are not persisted in the shared
   AtomSpace.
9. Accepted SENF metadata is stored alongside `nl` and `pln` in Qdrant by
   `storage/vector_store.py`, then revalidated from source atoms when recalled.

## PDF-to-MVP traceability

The practical PDF sections overlap, so a phase can support more than one
section. Each row names the implementation, controls, observable evidence,
tests, current limitation, and the minimum gate for promotion.

| Practical section / MVP phase | Exact implementation | Configuration | Diagnostics and tests | Limitation and promotion gate |
| --- | --- | --- | --- | --- |
| 0. Canonical PLN compatibility and safe extension seam | `parsers/canonical_senf_pln_parser.py`; parser registration in `parsers/__init__.py`; transactional ingest in `core/service.py`; transient execution in `core/reasoner.py` | `PARSER=canonical_senf_pln`; normal canonical parser and query-policy settings in `config.py` | Response diagnostics flow through `api/models.py`; `tests/test_canonical_senf_pln_parser.py`, `tests/test_service_senf_transactions.py`, `tests/test_reasoner_transient.py`, `tests/test_senf_weave_regression.py` | SENF is not the default parser. Promote only after canonical fallback is byte-stable when SENF has no usable evidence, failed ingest cannot leak parser state, and paired ordinary-world replay is non-regressing. |
| 1. Finite SENF representation: entities, mentions, frames, roles, kinds, source provenance, and guards | `core/senf/types.py`; deterministic MeTTa projection and conservative spans in `core/senf/extractor.py` | `SENF_SESSION_MAX_FRAMES`; query work bounds listed below | Counts `frame_count` and `mention_count`; `tests/test_senf_extractor.py`, `tests/test_senf_temporal.py`, `tests/test_statement_validation.py` | This is a typed finite graph, not a dependent type theory or higher category. Promote only if every accepted filler/reference has provenance, malformed and over-limit input fails safely, extraction is deterministic, and all supported predicates have reviewed role behavior. |
| 2. Durable SENF and semantic recall | Strict v7 codec and migration in `core/senf/types.py`; metadata merge/retrieval in `storage/vector_store.py`; `prepare_ingest`, `commit_ingest`, `_validated_recalled_senf`, and `_reapply_audit` in `parsers/canonical_senf_pln_parser.py` | `SENF_USE_VECTOR_CONTEXT`, `SENF_CONTEXT_TOP_K`, `SENF_QUERY_MAX_PRIORS`, `SENF_QUERY_MAX_SOURCE_FRAMES`, `SENF_QUERY_MAX_MENTIONS`; Qdrant/Ollama settings | Invalid recalled records are silently excluded from SENF planning; `tests/test_senf_persistence.py`, `tests/fixtures/senf_v5.json`, `tests/fixtures/senf_v6.json`, recall cases in `tests/test_canonical_senf_pln_parser.py` | No bulk rewrite or offline migration command exists; migration occurs on read and only v5/v6 are accepted. Promote only after mixed v5/v6/v7 stores are tested at realistic scale and rejection counts/reasons become operationally observable. |
| 3. Graded identity and representative election | `core/senf/identity.py`; identity-supported query variants in `parsers/canonical_senf_pln_parser.py` | `SENF_IDENTITY_THRESHOLD`; source/mention bounds | `identity_edge_count`, `negative_identity_edge_count`, `merge_count`; `tests/test_senf_identity.py`, `tests/test_senf_proof_advantage.py` | Identity is evidence scoring with vetoes, not equality in HoTT. It is bounded and may miss long-range antecedents. Promote only after a reviewed coreference/identity set meets false-merge and missed-merge thresholds, with false merges treated as the higher-severity error. |
| 4. Exemplar/context refinement | `core/senf/exemplars.py`; exemplar fields in `core/senf/types.py`; costs consumed by `core/senf/weave.py` | `SENF_EXEMPLAR_ENABLED`, `SENF_WEAVE_MAX_EXEMPLAR_ALTERNATIVES` | `exemplar_count`, exemplar maps and costs in `weave_summaries`; `tests/test_senf_exemplars.py`, exemplar cases in `tests/test_senf_weave.py` | The exemplar registry is small and hand-authored; it is not learned ontology induction. Promote only after registry coverage and ambiguity behavior are measured on held-out data and disabling exemplars provides a paired ablation. |
| 5. Practical TransWeave alignment and transport costs | Shared candidate/cost model and beam search in `core/senf/weave.py`; records in `core/senf/weave_model.py`; temporal transport calls into `core/senf/temporal.py` | `SENF_WEAVE_TOP_K`, `SENF_WEAVE_PER_SOURCE_K`, `SENF_WEAVE_BEAM_WIDTH`, `SENF_WEAVE_MAX_FRAMES`, `SENF_WEAVE_MAX_PAIR_CANDIDATES`, `SENF_WEAVE_MAX_COST` | `weave_distortion`, `weave_pair_count`, `weave_total_cost`; bounded `weave_summaries` expose component costs, mappings, accepted/rejected pairs, evidence, and transport decisions; `tests/test_senf_weave.py`, `tests/test_senf_weave_regression.py` | Costs and aliases are engineering choices, not a proof of semantic equivalence. Promote only after component precision, candidate recall, deterministic ordering, resource bounds, and end-to-end answer safety pass on frozen suites. |
| 6. Query grounding, ranking, rewriting, and optional bridges | Candidate planning, variants, and telemetry in `parsers/canonical_senf_pln_parser.py`; scoring in `core/query_scoring.py`; transport truth and bridge generation in `core/senf/bridge.py`; execution policy in `core/service.py` | `SENF_EMIT_BRIDGE_ATOMS=false`; scoring weights `SENF_SOURCE_GROUNDING_WEIGHT`, `SENF_ROLE_COMPAT_WEIGHT`, `SENF_DISTORTION_WEIGHT`, `SENF_IDENTITY_SUPPORT_WEIGHT`, `SENF_EXEMPLAR_COHERENCE_WEIGHT`, `SENF_CONFLICT_WEIGHT`, `SENF_TRANSPORT_COST_WEIGHT`; `QUERY_EXECUTION_POLICY`, `QUERY_CANDIDATE_MAX_TRIES` | `candidate_score_breakdown`, `query_rewritten_atom_count`, `bridge_atom_count`, attempted/executed candidate fields; `tests/test_query_scoring.py`, `tests/test_senf_proof_advantage.py`, `tests/test_compare_query_policies.py`, `tests/test_statement_validation.py` | Default bridge emission is off because an executable adapter can create a proof path, while ordinary rewriting only changes the query target. Promote bridge mode only after transient isolation, provenance, truth degradation, false-positive safety, and paired answer-quality gates pass. |
| 7. Operational modalities: branch, time, persistence, and context | Branch/interval/persistence types in `core/senf/types.py`; declarations/context extraction in `core/senf/extractor.py`; authorization, decay, contextual query wrapping, and theory compilation in `core/senf/temporal.py`; Stage 7 integration in `parsers/canonical_senf_pln_parser.py` | `SENF_COUNTERFACTUAL_ENABLED=false`, `SENF_BRANCH_MAX_NODES`, `SENF_BRANCH_MAX_DEPTH`, `SENF_BRANCH_MAX_THEORY_STATEMENTS`, `SENF_TEMPORAL_DECAY_RATE`; optional policy controls `SENF_WEAVE_MAX_CONFLICT_COST`, `SENF_WEAVE_MAX_TRANSPORT_COST`, `SENF_WEAVE_REQUIRE_CONTEXT_MATCH` | `branch_count`, `candidate_temporal_plans`, `counterfactual_theory_statement_count`, `executed_temporal_plan`, `stage7_rejection`, per-weave branch/time/modality/decay/persistence costs; `tests/test_senf_temporal.py`, `tests/test_reasoner_transient.py`, `tests/test_benchmark_stage7.py`, temporal/branch cases in identity and weave tests | Operational modalities are explicit labels and policies. Speaker, modality, location, and general intensional reasoning are mostly alignment guards/costs, while executable Stage 7 is specifically branch/interval transport. Promote each modality separately; do not infer coverage for one from tests of another. |
| 8. Bounded hierarchical transport polish | Candidate construction in `core/senf/weave.py`; local/component/global Sinkhorn stages and exact deterministic hard rounding in `core/senf/weave_hierarchy.py`; solver in `core/senf/sinkhorn.py`; diagnostics records in `core/senf/weave_model.py`; component evaluator in `scripts/evaluate_senf_components.py`; synthetic driver in `scripts/benchmark_weave_engines.py` | `SENF_WEAVE_ENGINE=beam` by default; opt-in `hierarchical`; `SENF_WEAVE_GLOBAL_CANDIDATE_CAP`, `SENF_WEAVE_MAX_CELLS`, `SENF_WEAVE_MAX_SEEDS`, `SENF_WEAVE_MAX_ITERATIONS`, `SENF_WEAVE_SINKHORN_TOLERANCE`, `SENF_WEAVE_SINKHORN_REGULARIZATION`, `SENF_WEAVE_FORGET_FINE_COSTS` | `polish_status`, `residuals`, objective, entropy, soft mass, iterations, convergence, fallback and rejection reasons; `tests/test_senf_sinkhorn.py`, `tests/test_senf_weave_hierarchy.py`, `tests/test_benchmark_weave_engines.py`, `tests/test_senf_component_evaluator.py` | Hierarchical mode has component and synthetic evaluation infrastructure but no validated outcome reported in this document. Promote only if it converges within bounds, never converts fallback into alignment, improves a predeclared component metric, and is non-inferior on frozen answer/safety suites and latency/resource budgets. |
| 9. Optional source-grounded feature enrichment | Provider-neutral contract in `core/senf/feature_provider.py`; exact spans and validation in `core/senf/features.py`; exact mention binding/audit in `core/senf/feature_binding.py`; LangExtract adapter in `core/senf/langextract_features.py`; examples in `data/senf_feature_examples.json` | `SENF_FEATURE_PROVIDER=none` by default or `langextract`; `SENF_FEATURE_EXACT_ONLY=true`, `SENF_FEATURE_MAX_FEATURES`, `SENF_FEATURE_TIMEOUT`, `SENF_FEATURE_MODEL`, `SENF_FEATURE_EXAMPLES_PATH`; these are forwarded by `docker-compose.yml` | `feature_provider`, `applied_feature_count`, `provider_coreference_count`, bounded `feature_rejections`; `tests/test_senf_features.py`, `tests/test_senf_persistence.py`, provider/parser cases in `tests/test_canonical_senf_pln_parser.py`, tape coverage in `tests/test_benchmark_replay.py` | Provider output is unvalidated as an end-to-end quality mode and provider failures normally fail open. Promote only after exact-span acceptance/rejection rates, feature precision, replay determinism, timeout behavior, added latency/cost, and paired answer/safety effects are reported. |
| 10. Evaluation, diagnostics, and reproducibility | `benchmark_parsers.py`, `benchmark_replay.py`, `benchmark_stage7.py`, `benchmark_grading.py`; `scripts/evaluate_senf_components.py`; `scripts/benchmark_weave_engines.py`; suites under `data/benchmarks/`; historical report in `docs/stage7_benchmark_results.md` | Component and microbenchmark scripts override every material setting and record the full snapshot, command, dataset hash, revision, dependencies, and environment | Unit coverage under `tests/`; versioned component gold in `data/benchmarks/senf_components_v1.json`; benchmark validity/grading/replay tests; evaluator tests in `tests/test_senf_component_evaluator.py` and `tests/test_benchmark_weave_engines.py` | Current historical results do not validate hierarchical or provider-enabled modes. Promotion requires immutable suite/gold/tape hashes, dependency revisions, full setting snapshots, raw artifacts, paired comparisons, and explicit invalid-run checks. |

## Beam versus hierarchical TransWeave

Both engines use the same finite query/source frames, pair hypotheses, component
costs, temporal transport decisions, policy ceilings, and final `WeaveResult`.
They differ in how pair hypotheses are selected.

`beam` is the default. `core/senf/weave.py` runs `_weave_source` independently
for each source SENF, keeps bounded search states, sorts deterministic results,
and returns the best `k`. It is locally cost-driven and mature enough to be the
compatibility baseline. It cannot form one globally coupled assignment across
multiple source SENFs.

`hierarchical` builds a fair, globally capped set of `FrameAlignment` candidates
across query frames and sources. `core/senf/weave_hierarchy.py` performs bounded
Sinkhorn/IPF polish over connected components and the global candidate set,
then uses deterministic exact maximum-weight assignment and bounded alternative
seeds. The soft coupling is diagnostic/support for hard selection; it is not an
executable probabilistic proof.

Hierarchical failure is closed. Invalid bounds, source/frame/pair caps,
infeasible support, non-convergence, allocation limits, and internal hierarchy
errors return an unaligned result with `fallback_reason`; they do not silently
switch to beam or claim convergence. `SENF_WEAVE_FORGET_FINE_COSTS=true` removes
fine costs from the first transport prior, not from candidate construction or
the final policy checks. `SENF_WEAVE_COARSE_IDENTITY=true` changes identity-cost
granularity. Both controls are experimental and default false.

For an engine comparison, hold every other setting, suite, gold file, generation
tape, dependency revision, and query policy fixed. Compare candidate recall and
alignment correctness before comparing end-to-end answers; a changed proof rate
alone does not establish a better alignment engine.

## Feature-provider symbol boundary

The canonical parser owns all canonical symbols and PLN statements. A feature
provider owns neither.

- `FeatureProvider.provide` returns only `FeatureBatch` evidence about source
  text. `core/senf/features.py` intentionally has no canonical-symbol or PLN
  field.
- `core/senf/langextract_features.py` rejects reserved symbol/PLN fields,
  unsupported extraction classes, non-allowlisted features, and, by default,
  non-exact LangExtract alignment.
- `core/senf/feature_binding.py` binds only identical `(start, end, surface)`
  spans to exactly one parser-created mention. Ambiguous and absent spans are
  rejected.
- The allowlist can update mention type/definiteness, add non-conflicting
  modality/time/location hints, or record a registered exemplar cue.
  Coreference remains evidence and never directly rewrites entity IDs or elects
  canonical symbols.
- Applied features and coreference evidence are persisted as an audit trail.
  Recall reconstructs canonical SENF from stored NL/PLN, reapplies that trail,
  and requires equality with the stored typed payload.
- Provider exceptions fail open to empty evidence unless the exception carries
  `fail_closed`; malformed persisted evidence fails closed by excluding that
  SENF record.

This boundary is the promotion invariant: provider-enabled runs may improve
advisory evidence but must never introduce a symbol or executable statement not
authorized by canonical parsing and statement validation.

## Persistence v7 and v5/v6 migration

`core/senf/types.py` writes `SENF_PAYLOAD_VERSION = 7` through
`senf_to_payload`. `senf_from_payload` accepts strict v7 or first applies one of
two narrow, in-memory migrations:

- v5 to v7 adds span/guard-compatible fields, reconstructs typed contextual and
  exemplar fields, and initializes the v7 feature/coreference audit fields.
- v6 to v7 preserves the already guarded model and initializes empty
  `applied_mention_features` and `coreference_evidence`.

Absent versions, v3/v4, future versions, malformed v5/v6, and malformed v7
return no SENF. Unknown fields do not make an otherwise invalid payload valid.
Cross-reference, source-span, source-atom, kind assertion, context, exemplar,
temporal, and feature-audit invariants are checked before a typed SENF is
returned.

Migration does not mutate Qdrant and no repository script bulk-upgrades stored
points. A legacy record remains legacy until rewritten by a future explicit
tool or normal re-ingestion. `storage/vector_store.py` keeps `nl`, `pln`, and the
namespaced SENF payload together. On recall, the parser does not trust the blob
alone: it re-extracts from stored `nl` and accepted `pln`, reapplies the audit,
and compares the semantic structures. This makes migration conservative but
means stale or forged records disappear from SENF context without currently
emitting a response-level rejection reason.

## Operational modalities

The practical implementation treats modality as typed context plus transport
policy, not as a general modal logic:

- Speaker/reporting, textual modality, time, and location are captured on
  frames and `ContextGuard` by `core/senf/extractor.py`.
- Weave cost components in `core/senf/weave.py` penalize mismatches. Optional
  `SENF_WEAVE_REQUIRE_CONTEXT_MATCH=true` upgrades selected mismatches to a
  hard compatibility requirement.
- Branches are a bounded rooted tree. Facts can flow only from an ancestor into
  a descendant context; nonactual-to-actual and sibling inheritance are denied.
- Validity intervals use ISO-8601 bounds, interval relations, and exponential
  gap decay. Temporal persistence denies identity across disjoint intervals.
- `rigid`, `flexible`, `contingent`, and `temporal` persistence policies govern
  identity/transport; `ghost` and `unfulfilled` entities cannot authorize facts.
- Stage 7 compiles only authorized source atoms into candidate-local ordinary
  MeTTa, degrades truth values by branch probability and temporal decay, and
  enforces statement and branch-theory bounds.

Speaker, report, location, and generic modality labels do not currently compile
special modal inference rules. They are provenance, identity guards, and
alignment costs. Promotion claims must name the exact modality being evaluated.

## Bridge default safety

`SENF_EMIT_BRIDGE_ATOMS` defaults to `false`. With the default, SENF can rank or
rewrite candidate queries, but it does not inject executable alignment rules.
When enabled, `core/senf/bridge.py` may create candidate-local `senf_adapter_*`
implications with cost-degraded truth values.

Executable bridges are restricted to root fact frames with source atom
provenance, equal polarity, equal arity, authorized branch transport, supported
entity identity, and compatible unguarded context. Nested `FrameRef` arguments
are rejected. Adapters are passed as trusted transient statements, validated in
`core/service.py`, and run in isolated reasoner state by `core/reasoner.py`.
They are not ingested into the shared knowledge base.

These restrictions reduce risk but do not demonstrate semantic validity. Bridge
mode remains experimental until a frozen paired suite shows no increase in
safety false positives or invalid execution, every proof can identify its
adapter and source provenance, cost degradation is observed in proof truth
values, and transient state isolation passes repeated/cross-case tests.

## Diagnostics

The `ReasonResponse.senf` object is produced by
`CanonicalSENFPLNParser.senf_telemetry()` and propagated by `core/service.py`.
Important fields include:

- Structure and identity: `frame_count`, `mention_count`,
  `identity_edge_count`, `negative_identity_edge_count`, `merge_count`, and
  `exemplar_count`.
- Provider audit: `feature_provider`, `applied_feature_count`,
  `provider_coreference_count`, and `feature_rejections`.
- Planning: `candidate_count`, `candidate_score_breakdown`,
  `query_rewritten_atom_count`, `bridge_atom_count`, and
  `counterfactual_theory_statement_count`.
- Weave: top-level distortion/pair/cost plus bounded `weave_summaries` with
  mappings, component costs, transport decisions, Sinkhorn residuals/objective,
  entropy, soft mass, convergence, fallback, rejection, and truncation counts.
- Stage 7: `branch_count`, `candidate_temporal_plans`, `executed_temporal_plan`,
  and `stage7_rejection`.

The `matched_soft_mass`, `global_residual_ratio`, and `alignment_confidence`
entries under `candidate_score_breakdown[].senf_components` are weighted,
rounded integer score contributions, not raw alignment measurements. Raw soft
mass and Sinkhorn residual values are reported in `weave_summaries` (including
`matched_soft_mass`, `unmatched_soft_mass`, and the global-stage residual in
`polish`); alignment confidence is the matched share of total soft mass, and the
residual ratio is derived from the global residual and configured tolerance.

Response bounds are `SENF_DIAGNOSTICS_MAX_WEAVES`,
`SENF_DIAGNOSTICS_MAX_ITEMS`, and `SENF_DIAGNOSTICS_MAX_EVIDENCE`. Truncation
metadata must be checked before treating an emitted list as complete. No
metrics exporter or persistent aggregate dashboard is implemented; response
diagnostics and benchmark JSON are currently the observability surface.

## Reproducing evaluation

### Unit and component correctness

Run deterministic tests without external LLM/services:

```bash
pytest -q -m "not requires_llm and not requires_services"
```

For focused component checks:

```bash
pytest -q tests/test_senf_extractor.py tests/test_senf_persistence.py
pytest -q tests/test_senf_identity.py tests/test_senf_exemplars.py
pytest -q tests/test_senf_weave.py tests/test_senf_sinkhorn.py tests/test_senf_weave_hierarchy.py
pytest -q tests/test_senf_features.py tests/test_senf_temporal.py
pytest -q tests/test_canonical_senf_pln_parser.py tests/test_service_senf_transactions.py tests/test_reasoner_transient.py
```

These are correctness checks, not component benchmark outcomes.

### Existing end-to-end harnesses

The deterministic Stage 7 suite uses reviewed generated MeTTa fixtures:

```bash
python benchmark_stage7.py \
  --suite-file data/benchmarks/stage7_counterfactual_v1.json \
  --output-dir data/benchmarks \
  --progress
```

The ordinary-world harness can capture one canonical generation tape and replay
it so parser arms receive identical generation. The exact tape path is local;
record its SHA-256 and use it on every compared run:

```bash
python benchmark_parsers.py \
  --mode isolated \
  --suite-file data/benchmarks/stress25_v1.json \
  --gold-file data/benchmarks/stress25_v1_gold.json \
  --parsers canonical_pln \
  --capture-generation-tape data/benchmarks/local/stress25_tape.json \
  --progress

python benchmark_parsers.py \
  --mode isolated \
  --suite-file data/benchmarks/stress25_v1.json \
  --gold-file data/benchmarks/stress25_v1_gold.json \
  --parsers canonical_pln canonical_senf_pln \
  --replay-generation-tape data/benchmarks/local/stress25_tape.json \
  --expected-generation-tape-sha256 <sha256> \
  --progress
```

`benchmark_parsers.py` records parser/ingest/query timings and marks known
invalid reports. Offline tooling includes:

```bash
python scripts/grade_benchmark.py data/benchmarks/<report>.json
python scripts/analyze_benchmarks.py data/benchmarks/<report>.json
python scripts/analyze_proof_failures.py data/benchmarks/<report>.json \
  --gold-file data/benchmarks/stress25_v1_gold.json
```

Use `scripts/compare_query_policies.py` only with its expected frozen reports
and adjudication inputs. `scripts/diagnose_reasoner_replay.py` diagnoses the
reasoner independently from parser generation; it is not a SENF quality
benchmark.

### Component evaluator

`scripts/evaluate_senf_components.py` runs without external services against
the strict versioned gold file `data/benchmarks/senf_components_v1.json`. It
pins all material settings and measures exact spans, exhaustive identity
merge/evidence pairs, exemplars, hit@k plus wrong guards, typed
frame/entity/role/exemplar/time/location mappings, exact executable-adapter
signatures, residual convergence, and same-process repeat determinism. Reproduce
the tracked JSON and Markdown reports with:

```bash
python scripts/evaluate_senf_components.py \
  --gold data/benchmarks/senf_components_v1.json \
  --format json \
  --output docs/benchmarks/senf_components_v1.json

python scripts/evaluate_senf_components.py \
  --gold data/benchmarks/senf_components_v1.json \
  --format markdown \
  --output docs/benchmarks/senf_components_v1.md
```

The fixture is a small deterministic component set, not held-out natural
language or end-to-end answer evidence. Identity gold partitions every extracted
mention pair; emitted evidence outside its positive labels is a false positive.

### Beam/hierarchical microbenchmark

`scripts/benchmark_weave_engines.py` is a deterministic, service-free synthetic
driver for beam and hierarchical weave selection. It varies frame count,
compatible-pair density, and source count; reports stable result hashes, source
order determinism, pair/candidate counts, residuals, fallbacks, work/cell bounds,
and descriptive wall time; and emits a beam-to-hierarchical ablation summary.
It bounds the number and magnitude of sizes/sparsities, sources, repetitions,
warmups, and top-k. Deterministic hashes are checked both repeatedly in-process
and from fresh Python processes by the test suite.
Run it without treating timing as a regression threshold:

```bash
python scripts/benchmark_weave_engines.py \
  --sizes 2,4 \
  --sparsities 0.0,0.25,1.0 \
  --sources 2 \
  --repeats 3 \
  --warmups 1 \
  --top-k 3 \
  --json-output docs/benchmarks/senf_weave_engine_microbenchmark.json \
  --markdown-output docs/benchmarks/senf_weave_engine_microbenchmark.md
```

The report records the command, environment, settings, revision, dependency
versions, and synthetic dataset hash. The synthetic fixture has no reviewed
semantic gold and does not measure parser generation, identity resolution with
real language, proof correctness, answer quality, provider cost, or service
latency. Its output therefore cannot promote either engine by itself.

### Provider evaluation

No provider-specific evaluation driver exists yet, and no result for that mode
is asserted here. Reserve these paths so provider evidence is not conflated
with the parser-owned component suite:

- `scripts/benchmark_senf_feature_provider.py` for provider exact-span quality,
  rejection categories, replay behavior, latency, and cost.
- `data/benchmarks/senf_feature_provider_v1.json` for reviewed provider cases.
- `data/benchmarks/results/senf_feature_provider_<run-id>.json` for raw output.

Until that script and fixture exist, use focused provider tests for correctness
and generation-tape replay for controlled behavior. Do not present pytest
duration as a microbenchmark, component-gold scores as held-out quality, or
synthetic timing as an end-to-end outcome.

For future paired runs, execute at least these arms with identical inputs:

| Arm | Required settings |
| --- | --- |
| Beam baseline | `SENF_WEAVE_ENGINE=beam`, `SENF_FEATURE_PROVIDER=none`, bridge off; retain all current defaults |
| Hierarchical | Same as baseline except `SENF_WEAVE_ENGINE=hierarchical` |
| Provider | Same as the chosen engine arm except `SENF_FEATURE_PROVIDER=langextract`; replay/capture provider calls as well as canonical generation |
| Bridge | Same as the chosen engine/provider arm except `SENF_EMIT_BRIDGE_ATOMS=true` |
| Stage 7 | Same as the chosen arm except `SENF_COUNTERFACTUAL_ENABLED=true`, evaluated on explicit branch/interval cases |

Every report should include the git revision, Python/dependency and
PeTTaChainer revisions, CPU/memory environment, complete SENF and query-policy
settings, suite/gold/tape hashes, warmup/repetition policy, per-case diagnostics,
fallback/rejection counts, latency distribution, peak memory, and raw artifact
hash. Provider runs must also pin the model, endpoint/provider version, examples
hash, and captured feature tape.

## Promotion gates

A mode is not promoted merely because its unit tests pass. The applicable gate
must be predeclared and evaluated against a frozen baseline.

| Gate | Required evidence |
| --- | --- |
| Correctness | Deterministic tests pass; malformed, over-limit, nonfinite, unknown-version, and non-convergent inputs fail open or closed exactly as documented. |
| Component quality | Reviewed labels for identity, pair alignment, transport authorization, and provider features; report precision/recall and rejection reasons by category. |
| Safety | No regression in expected-no-proof cases, invalid execution, ingestion rejection, cross-branch leakage, false identity merge, or transient-state leakage. |
| End-to-end utility | Paired frozen-generation answer grading; report per-case changes and confidence/uncertainty, not only aggregate proof count. |
| Compatibility | With no usable SENF evidence and all opt-ins off, canonical candidates/order and ordinary-world behavior remain stable. |
| Resource bounds | Adversarial and scaling runs stay within configured frame, pair, cell, seed, iteration, branch, statement, and timeout limits without unbounded allocation. |
| Observability | Raw report contains full settings, truncation indicators, fallback/rejection reasons, provenance, timing, and hashes needed to replay it. |
| Operations | Deployment exposes the approved settings explicitly, defaults remain safe, rollback is one setting change, and mixed persisted versions have been exercised. |

Current status: the finite implementation and correctness coverage exist; the
historical Stage 7 and query-policy results are documented separately. The
hierarchical engine, provider-enabled mode, optional coarse/forgetful modality
controls, and executable bridges have not crossed their promotion gates unless
a later dated, hashed benchmark document explicitly says otherwise.
