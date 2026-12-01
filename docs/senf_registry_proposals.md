# Drafting SENF roles with the configured NL-to-PLN model

Run the following from the checkout root in the PLN-RAG Python environment. The proposal command uses the same DSPy LM factory, model ID, API key and optional base URL as NL-to-PLN. Configure `OPENAI_MODEL`, `OPENAI_API_KEY` and, if needed, `OPENAI_BASE_URL` in your normal `.env`. An environment override has the same precedence as for the parser. Only the proposal command sends the supplied evidence to the configured model.

```sh
python3 scripts/propose_senf_roles.py tests/fixtures/senf_roles/custody-dev.json custody-draft.json
```

The evidence file names one predicate and arity. Each example contains a source ID, a supporting passage and its accepted MeTTa atom. Supply development examples with varied argument order in the prose, including passive wording when relevant. The model receives the supplied evidence and a role-proposal prompt. A successful run writes a new versioned JSON file with ordered role definitions, applicability limits, model ID, and hashes of the evidence and instructions. Exit code 2 with an abstention message means the model judged the evidence insufficient. An existing output file is preserved.

Inspect the proposed names and definitions on held-out accepted atoms. Check whether the names overstate units, ownership or scope. Activating a registry applies its names deterministically to **every** exact predicate and arity match. The prose limits document intended use and require evaluation. The runtime does not evaluate those limits against each passage.

To activate the selected file, configure the SENF parser and restart the service:

```dotenv
PARSER=canonical_senf_pln
SENF_ROLE_REGISTRY_PATH=/absolute/path/to/custody-draft.json
```

The inherited registry remains available with the path unset. To use the two previously inspected Codex mappings for AdjustedFor/2 and SampleSize/2, select `data/senf_roles/pubmed.json`. Their original proposals and source assessments are on the `nsdt/senf-pilot-evidence` branch. Other signatures fall back to the inherited registry or positional roles.

When a registry is already selected, the proposal command copies its entries into a new draft and records the parent file hash. It rejects duplicate signatures. Keep accepted registry files immutable. Custom records carry the SHA-256 of the file used at ingest. The active parser can read older baseline records. To recall records produced by a previous custom file, keep its original bytes and list its path in the JSON-array setting `SENF_ROLE_REGISTRY_HISTORY`. A custom record with an unknown digest fails revalidation.

```sh
OPENAI_API_KEY=offline python3 -m pytest -q tests/test_senf_role_proposals.py
```

The tests exercise configured-model selection, abstention, schema validation, additive extension, ingest and recall. For a live proposal the configured provider must permit that model. Ordinary ingestion uses its usual NL-to-PLN model calls and adds no proposal calls.

## Stress25 regression check before adopting a role expansion

Evaluate the candidate on held-out examples from its own domain. Then run Stress25 to check whether the proposed registry loses a general-purpose query the current registry answered correctly. Keep the suite, gold answers and generation tape fixed across proposals. Use separate development examples to draft or refine entries.

Run from the checkout root in the benchmark environment with PeTTaChainer, the configured Qdrant and Ollama embedding services, and a writable `data/atomspace/` directory. The CLI requires an existing compatible SENF generation tape and its independently recorded SHA-256. The repository supplies the suite and gold. The Kimi tape used in the local custody experiment was an external benchmark artifact. The command replays the recorded NL-to-PLN calls and runs retrieval, reasoning and grading for each arm.

```sh
python3 scripts/check_senf_expansion_stress25.py \
  --candidate custody-draft.json \
  --tape "$STRESS25_TAPE" \
  --tape-sha256 eec97805976ff542a2cdc4dbadac165c69a950a95b821602d5fada343aeb0b50 \
  --output runs/custody-stress25
```

Supply `--baseline /path/to/active-registry.json` when extending an existing registry file. Omitting this option selects the inherited roles. Each invocation needs a new output directory. It saves the registry snapshots, both raw benchmark reports and a per-case `decision.json`. The runner checks the loaded registry fingerprint on every case and verifies that both arms consumed the entire tape without generation drift.

| Exit | Decision |
|---|---|
| 0 | All previously correct answers were retained, and every previously correct proof-presence judgment still agrees with gold. |
| 1 | At least one previously correct answer or proof-presence judgment regressed. A gain on another query cannot cancel a loss. |
| 2 | The comparison was incomplete, invalid, or had no baseline-correct answer to test for retention. |

The decision includes the frequency of added predicate signatures in baseline ingest. Zero occurrences means the run tested for interference on unrelated queries. Domain-specific held-out tests still need to exercise the new roles. The benchmark is a standalone check available to an automation pipeline. Activating a registry remains a separate operation.
