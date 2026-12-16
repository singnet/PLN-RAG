# NSDT development handoff

Use `nsdt/senf-expansion-final` to run canonical PLN-RAG and SENF against the
same service code. The runtime and configuration checkpoint is `29947b9`.
It combines the portable context branch (`98a6ee1`) and the source adapter fixes
(`69c1ccd`) at `258dde1`. The following commits expose the options in Compose,
keep local secrets out of image layers and correct an invalid blank setting in
the example environment. The original research branches remain separate.

## Start one parser

Follow the [prerequisites](../README.md#prerequisites) and configure the model
provider in a private `.env` file. The example model is an OpenRouter model.
Select a matching provider, model and endpoint. The service uses Qdrant,
host Ollama for embeddings and a configured generator. Normal ingestion and
questions can make billable calls. The tests below use fixtures.

From a checkout of this branch, choose one command.

```sh
# Canonical
PLNRAG_PARSER=canonical_pln docker compose -p pln-canonical up --build -d

# SENF
PLNRAG_PARSER=canonical_senf_pln docker compose -p pln-senf up --build -d
```

Check `curl -fsS http://localhost:8000/ready`. The two projects use separate
named volumes but the same host ports (8000 and 6333). Before switching, stop
the running project with `docker compose -p pln-canonical down` or
`docker compose -p pln-senf down`. Keep the volumes. For a new configuration
use a fresh project name and ingest the same inputs in the same order.
A persistent store can contain output from earlier settings.

For [local Python](../README.md#local-development-without-docker), use
`PARSER=canonical_senf_pln` or `PARSER=canonical_pln` and distinct
`ATOMSPACE_PATH` and `QDRANT_COLLECTION` values. Restart after changing settings.
Remove any empty `QUERY_EXECUTION_POLICY=` line in an old local environment.
The [Dockerfile](../Dockerfile) pins SWI-Prolog 10.0.2, the Janus bridge, PeTTa
and PeTTaChainer. The [requirements file](../requirements.txt) pins NL2PLN.

## Settings for a comparison

Start with the default row for each parser. Change one factor at a time.
Keep generator, evidence access, query budget and grading fixed.

| Option | Default | Effect |
| --- | --- | --- |
| `PLNRAG_PARSER` in Compose or `PARSER` in Python | `canonical_pln` | Select `canonical_senf_pln` for frames, identities and TransWeave. |
| `SENF_SOURCE_ADAPTER` | `false` | Both parsers can read source-backed adjustment lists. SENF also uses the reader in frame extraction. |
| `SENF_ANALYSIS_OWNERSHIP` | `false` | The shared ingest service adds document-local analysis assignments. |
| `SENF_ROLE_REGISTRY_PATH` | Unset | SENF uses built-in roles. For the pilot mappings use `/app/data/senf_roles/pubmed.json` inside the container or `data/senf_roles/pubmed.json` locally. |
| `SENF_COUNTERFACTUAL_ENABLED` | `false` | Allows SENF to build branch and time scoped query candidates. |
| `SENF_EXPLICIT_VALIDITY_ENABLED` | `false` | With the counterfactual switch on, SENF QA checks supported explicit inclusive date ranges. The rehearsal entry point reads this switch separately. |

For example, to enable just the two context switches in a fresh project, run

```sh
PLNRAG_PARSER=canonical_senf_pln SENF_COUNTERFACTUAL_ENABLED=true \
  SENF_EXPLICIT_VALIDITY_ENABLED=true docker compose -p pln-context up --build -d
```

Compose forwards the variables declared in [its service environment](../docker-compose.yml).
Other [Python settings](../config.py) need explicit container environment entries
if overriding their defaults. SENF uses beam alignment and exemplars by default.
Registry expansion, permanent bridge atoms and the experimental rule guard are off.

## Question answering

1. [The parser factory](../parsers/__init__.py) selects the shared
   [canonical translator](../parsers/canonical_pln_parser.py) or its
   [SENF subclass](../parsers/canonical_senf_pln_parser.py). Both use the same
   canonical translation artifact. The shared reader can add source-backed atoms.
2. [PLNRAGService._ingest_single](../core/service.py) batches source text,
   retrieves context, parses and validates statements. SENF also derives
   mention spans, entities and role-bearing frames. Its ingest hooks prepare
   metadata for storage and update session state after ingestion.
3. `PLNRAGService.reason` ranks and tries candidates. SENF can use retrieved
   frames, identity evidence and TransWeave to propose alternatives.
   `_query_candidate` sends authorized temporary premises to the reasoner.
   [Explicit validity](../core/senf/explicit_validity.py) handles a limited
   form such as “The latch is sealed from 2025-03-01 through 2025-03-10 inclusive.”
   A question on March 11 cannot use that dated witness. An independent
   unqualified witness can still support a proof.
4. The default policy tries up to five candidates and takes the first proof.
   A proof can answer a nearby question. The optional Python setting
   `QUERY_EXECUTION_POLICY=ranked_answer_proof` checks the answering root.
   Grade answer support separately from the presence of a proof.

## Rehearsal

[rehearse_records](../experiments/analysis_ownership/rehearse.py) builds its own
proof context from retrieved records. It bypasses the QA candidate loop.
`comparison_enabled` adds the SimilarAcross comparison projection.
`qualifier_scope` checks each classification occurrence before proof search.
For example, a study cohort described as mostly having a condition does not
establish a type relation for the entire population. `explicit_validity`
keeps time-bounded evidence out of unrestricted rehearsal. All three arguments
default to false. Enabling the SENF parser alone activates none of them.

The [offline replay notes](../experiments/analysis_ownership/offline/README.md)
describe the separate saved inputs, tokenizer and Run-30 window builder.
The service does not train a learner. Identical token arrays establish input
parity only for the sampled settings. A matched canonical control receives
the same evidence and rules in the experiment harness. Selecting the default
canonical parser alone does not reproduce that control.

## Verification and scope

From the repository root with dependencies installed, these tests use local
fixtures and substitute the translation module in the factory smoke test.

```sh
python3 -m pytest -q -o addopts= tests/test_parser_handoff.py \
  tests/test_explicit_validity.py tests/test_senf_temporal.py \
  tests/test_senf_persistence.py tests/test_senf_identity.py \
  tests/test_rehearsal_comparison.py tests/test_source_adapter.py \
  tests/test_analysis_ownership.py tests/test_classification_scope.py \
  tests/test_senf_exemplars.py
```

On 16 December 2026, `docker compose config` confirmed the parser and switch
values for the default, both parser selections and the combined settings.
This check renders configuration without starting containers.
The focused set passed 239 tests. The offline suite
(excluding service and LLM markers) passed 817 tests and 42 subtests, with
10 skips, 3 failures and 6 collection errors. The pre-merge `98a6ee1`
had 807 passes and the same remaining outcomes. Missing PeTTaChainer and
NL2PLN imports blocked the same tests in both environments. An additional
run using service test doubles in the six affected modules passed 121 tests
with one skip. These results leave native integration open.

The external Kimi Stress25 replay used 126 saved calls per run and cached
retrieval and proof outputs. All 200 question records matched the earlier
receipts across two normalization versions, two parser choices and two policy
settings. With tape-compatible normalization both parsers scored 11/25.
Current normalization scored 10/24 each, with one cache mismatch each on E02.
There were zero Stage 7 invocations on this tape. These checks do not establish
fresh proof performance or a SENF-specific advantage.

The earlier native sensor controls at `560f72b` with harness `7ad55ab`
passed three matched pairs for SENF and canonical with equivalent evidence.
That result belongs to the earlier revision. The [historical Stage 7 report](stage7_benchmark_results.md)
covers a different fixed symbolic benchmark. The expanded runtime still needs
native verification and a service startup check before deployment.

The event proof, receiver planning, handoff order and parallel hazard-ratio
branches are separate experiments. The PubMed pilot at `3029456` is a
separate line too. For more detail see the [implementation map](senf_full_implementation.md)
and [role registry instructions](senf_registry_proposals.md).
