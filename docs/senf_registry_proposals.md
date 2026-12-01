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
