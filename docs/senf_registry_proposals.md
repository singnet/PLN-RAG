# Drafting SENF roles with the configured NL-to-PLN model

Run the following from the checkout root in the PLN-RAG Python environment. The proposal command uses the same DSPy LM factory, model ID, API key and optional base URL as NL-to-PLN. Configure `OPENAI_MODEL`, `OPENAI_API_KEY` and, if needed, `OPENAI_BASE_URL` in your normal `.env`. An environment override has the same precedence as for the parser. In standalone drafting mode, only the proposal command sends the supplied evidence to the configured model.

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

The tests exercise configured-model selection, abstention, schema validation, additive extension, ingest and recall. For a live proposal the configured provider must permit that model. With automatic expansion disabled, ingestion uses its usual NL-to-PLN model calls.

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

The decision includes the frequency of added predicate signatures in baseline ingest. Zero occurrences means the run tested for interference on unrelated queries. Domain-specific held-out tests still need to exercise the new roles. The standalone command records the result. The opt-in ingestion workflow below consumes that decision to activate a candidate.

## Automatic expansion during SENF ingestion

Select the SENF parser and enable expansion in the service environment. Mount a durable directory for the decision database, registry versions and benchmark reports. Make the frozen tape above available to the service. The benchmark needs the same dependencies as the standalone command.

```dotenv
PARSER=canonical_senf_pln
SENF_ROLE_EXPANSION_ENABLED=true
SENF_ROLE_EXPANSION_DIR=data/role_expansion
SENF_STRESS25_TAPE=/absolute/path/to/the/frozen-kimi-tape.json
```

Submit documents through ordinary `POST /ingest`. Each element of `texts` is a whole document. An optional aligned `sources` array accepts a stable `document_id` and a `kind` of `independent`, `synthetic`, or `unspecified`. Give excerpts from the same source the same document ID. Without metadata, SENF uses a normalized document-content hash and records the origin as unspecified. Source independence is declared by the caller. Exact duplicate passages and repeat documents do not increase support.

After successful storage, SENF discovers top-level accepted predicate/arity pairs that produced positional frames. The first three distinct documents for each signature go to the configured NL-to-PLN model for a draft. Subsequent documents are held out from that proposal. A separate model call sees the passage, predicate, definitions and limits. It quotes evidence and identifies the fillers by role without seeing the accepted fillers or their order. SENF compares those answers with the accepted atom, keeping the passage, per-role decision and direction-sensitive swaps. These are model assessments. Normalized common-noun forms are compared using the parser's symbol normalization.

A contradiction withholds the entry. An abstention, unresolved role, undistinguished pair of argument positions, or too few evaluation documents leaves it pending. The gate requires at least two distinct non-synthetic held-out documents and support for all evaluated controls. Unspecified documents count as observed inputs and should be reported separately from independently sourced documents. A model abstention on the frozen development set stays pending. After semantic success, the service invokes the Stress25 command against the exact current and candidate registry files. A regression withholds the entry. An unavailable benchmark leaves it pending and eligible for retry on a later observation. A pass activates that digest for subsequent parses. All previously activated versions remain available to retrieval after restart.

Evaluation is synchronous with ingestion. The request that triggers a proposal or a replay waits for it. Configure the client timeout accordingly. Expansion is off by default. Enabled services sharing a registry use the same writable directory on a filesystem supporting POSIX locks. Give a different starting registry its own directory. Retain the directory along with the vector store when moving or backing up the service.

Inspect decisions at any time with the SQLite CLI. Each record contains its split documents, draft filename, judgments, status, reason and, when run, the relative Stress25 report path. The versions table contains activated registry hashes in order.

```sh
sqlite3 data/role_expansion/decisions.sqlite3 'select signature, json_extract(record,"$.status"), json_extract(record,"$.reason") from candidates'
```

To repeat the integration demonstration, start with an empty expansion directory and a fresh `QDRANT_COLLECTION` beginning with `senf_expansion_demo_`. Set `ATOMSPACE_PATH` to a dedicated writable file. With the configuration above, run the two phases in separate processes.

```sh
python3 scripts/demo_senf_role_expansion.py ingest
python3 scripts/demo_senf_role_expansion.py restart
```

The controlled demonstration supplies fixed upstream model outputs, including a deliberately reversed development signature. Proposal and evaluation use the configured model. To also exercise ordinary NL-to-PLN generation, run both phases with `--live-extraction` in a second fresh directory and collection. Neither mode passes a target predicate to discovery. The held-out transfer sources are the Smithsonian's Hope Diamond history and Genesis 25:34 in the King James edition. Exact passages, source URLs and synthetic controls are in `tests/fixtures/senf_roles/expansion-documents.json`.

### Clean-checkout results with Kimi

The text-only donation example has no predicate names or atoms. Use a fresh collection and expansion directory for this stream. Run `python3 scripts/demo_senf_role_expansion.py ingest --live-extraction --documents tests/fixtures/senf_roles/plain-donations.json`, then repeat with `restart` in place of `ingest`.

| Upstream inputs | Discovered signature | Supported roles on synthetic controls | Supported roles on independently sourced documents | Decision |
|---|---|---:|---:|---|
| Live, text-only donations | Donated/3 | 6/6 | 6/6 | Activated |
| Controlled custody generations | CustodyChange/3 | 6/6 | 6/6 | Activated |
| Controlled, reversed development order | TransferRecord/3 | 1/3 | No documents scored | Withheld on first direction error |
| Live generation on the custody passages | handed/3 | 9/9 | 7/9 | Pending on two item bindings |

Both activated entries retained 6/6 previously correct Stress25 answers. No executed query or proof conclusion changed. All three tested candidate signatures had zero occurrences in accepted Stress25 inputs. A separate diagnostic replay also passed for the withheld entry. Its direction error was visible on the held-out passage. On each activation run, restarting the service revalidated seven inherited records and one newly labeled record through both vector and branch retrieval.

The custody and donation evaluations shared the Hope Diamond passage. The live custody generator split one coordinated object into two atoms. The passage reader returned the complete object list, leaving the individual matches unresolved. These counts reflect LLM-assessed support on a small integration fixture. Live generations and role names can vary across repeated provider calls.
