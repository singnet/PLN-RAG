# SENF sample-size pilot

[Decision and results](results.md) · [Study-by-relation table](study-table.md) · [Complete numeric results](union-per-study.tsv)

## Development and freeze

The [ranked candidates](ranking.md) use one historical capture of the 22 development abstracts. The [Codex proposal](proposal.json) and [machine-readable entry](patch.json) add the same ordered role pair and limits. The [selection rule](selection.md) and [ID-only search results](selection.json) precede retrieval of the eight new abstracts. The [prospective freeze](freeze.json) records both effective registries, the unchanged parser/decoder commit, evaluator configuration and hashes of the inputs and code. The runtime uses the [generation configuration from Card 3](../adjustment_pilot/generation-config.json). The [live capture manifest](capture/protocol.json) adds the fresh corpus digest and the effective baseline registry identity.

## Evidence

[Fresh corpus](corpus.jsonl) · [Recruitment check](recruitment.md) · [Source-only inventory](inventory.json) · [Inventory digest](inventory.sha256) · [Shared capture](capture/) · [Paired frames and anonymized evaluator inputs](paired/) · [Union judgments](union-audit.json) · [Raw responses](responses/) · [Output checksums](output-manifest.json)

The inventory precedes capture. For PMID 32106087, the evaluator normalized thin spaces when copying the source; four format attempts were retained. A deterministic check restored the abstract's original whitespace for uniquely matching passages before sealing. [Typography log](inventory-typography.json)

## Offline reproduction

From the workspace root, the following reads the pinned checkout and verifies the inputs. It reproduces the full paired frames, tables and capture provenance using the existing evidence and saved judgments. The scripts use the evaluation registry locally; the repository default remains the inherited registry.

```sh
cd pubmed_pilot/sample_size_pilot
sha256sum -c corpus.sha256 inventory.sha256
python3 paired.py
python3 report.py
python3 assemble.py
python3 verify_outputs.py
```

The [initial joint scores](initial-study-table.md) and [combined assessment with fidelity scored independently](study-table.md) are both retained. The [supplemental freeze](fidelity-freeze.json) specifies a new source-fidelity pass on every cell with link information masked. Role and evidence scores use the original frozen evaluation.
