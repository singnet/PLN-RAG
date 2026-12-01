# Card 3 · Adjustment roles on reserved studies

[Results and evidence-link audit](results.md) · [Amended protocol](protocol.md) · [Prospective freeze](freeze.json) · [Original proposal](llm-proposal.json) · [Generation configuration](generation-config.json)

The [source-only inventory](inventory.json) is sealed by [its SHA-256 digest](inventory.sha256). The inventory evaluator received the [inventory instructions](inventory-prompt.txt) and eight PMID/text pairs in corpus order. Separate scoring requests use the [scoring instructions](scoring-prompt.txt) and the neutral evidence packet for each study. The requests specify a model and temperature, and each response records its actual model and provider. Exact inputs and saved responses make the judgments auditable.

## Reproduce from the saved capture

From the workspace root, run the following. The replay verifies the freeze inputs, inventory digest, runtime protocol and capture identities before generating the paired payloads. The report joins the saved judgments to the source evidence. These commands do not make a model call.

```sh
(cd pubmed_pilot/adjustment_pilot && sha256sum -c inventory.sha256)
python3 pubmed_pilot/adjustment_pilot/heldout_replay.py
python3 pubmed_pilot/adjustment_pilot/report.py
python3 pubmed_pilot/adjustment_pilot/span_results.py
```

The [shared capture](../runs/adjustment-heldout/) contains a completion pointer for each study, its generation tape and the parser/acceptance/SENF trace. Files in [paired](paired/) contain both full payloads and the scorer inputs. Arm X is the inherited registry and Y adds the original entry. The scorer receives the meaning dictionary and both representations. The source inventory, scorer input and response can be inspected by PMID. [Scoring responses](evaluator-records/) · [Joined judgments and evidence](scoring-audit.json) · [Mechanical replay counts](paired-summary.json) · [Per-study results](results.tsv)
