"""Read-only verification of archived outputs against their historical SHA-256 manifests."""
import argparse
import hashlib
import json
from pathlib import Path

# Each tuple supplies the manifest, hash dictionary and historical base for its path keys.
# 'workspace' means the pilot inputs in a multi-worktree freeze. Code revisions in
# those manifests belong to other worktrees and are outside this data check.
SEALS = [
    ("adjustment_pilot/freeze.json", "sha256", "workspace"),
    ("sample_size_pilot/output-manifest.json", "files", "."),
    ("count_provenance/output-manifest.json", "sha256", "."),
    ("analysis_scope/design-freeze.json", "files", "workspace"),
    ("scope_followup/seal.json", "hashes", "."),
    ("adjustment_membership/judgment-seal.json", "files", "."),
    ("adjustment_evidence/audit-seal.json", "hashes", "."),
    ("fresh_adjustment_audit/capture-seal.json", "files", "."),
    ("fresh_adjustment_audit/results-seal.json", "files", "."),
    ("adjustment_scope_challenge/results-seal.json", "files", "."),
    ("owner_first/result-seal.json", "files", "."),
    ("owner_context_revision/candidate-freeze.json", "hashes", "workspace"),
    ("owner_context_revision/input-pin.json", "artifacts", "workspace"),
    ("owner_transfer/literal-seal.json", "files", "."),
    ("owner_transfer/results-seal.json", "files", "."),
    ("adjustment_readout/manifest.json", "artifacts", "."),
    ("readout_transfer/results-seal.json", "files", "."),
    ("contrastive_generation/judgment-seal.json", "files", "."),
    ("contrastive_revision/fresh/judgments-seal.json", "files", ".."),
    ("contrastive_revision/results-manifest.json", "files", "."),
    ('sample_size_pilot/freeze.json', 'files', 'workspace'),
    ('count_provenance/freeze.json', 'files', 'workspace'),
    ('scope_followup/freeze.json', 'files', 'workspace'),
    ('adjustment_membership/freeze.json', 'files', 'workspace'),
    ('adjustment_evidence/freeze.json', 'frozen', 'workspace'),
    ('adjustment_evidence/freeze.json', 'inputs', 'workspace'),
    ('analysis_scope/scoring-freeze.json', 'files', '.'),
    ('adjustment_scope_challenge/freeze.json', 'files', '.'),
    ('fresh_adjustment_audit/freeze.json', 'files', '.'),
    ('fresh_adjustment_audit/selection-seal.json', 'files', '.'),
    ('owner_transfer/source-seal.json', 'files', '.'),
    ('owner_transfer/evidence-seal.json', 'files', '.'),
    ('owner_transfer/scoring-seal.json', 'files', '.'),
    ('contrastive_generation/freeze.json', 'files', '.'),
    ('contrastive_generation/inventory-seal.json', 'files', '.'),
    ('readout_transfer/inventory-seal.json', 'files', '.'),
    ('sample_size_pilot/fidelity-freeze.json', 'inputs', '.'),
    ('adjustment_membership/seal.json', 'hashes', '.'),
    ('sample_size_pilot/union-check-freeze.json', 'hashes', '.'),
    ('readout_transfer/freeze.json', 'hashes', '.'),
    ('contrastive_revision/development/seal.json', 'files', '..'),
    ('contrastive_revision/fresh/seal.json', 'files', '..'),
    ('adjustment_scope_challenge/freeze.json', 'inputs', '..'),
    ('owner_transfer/inventory-seal.json', 'files', 'inventory'),
    ('fresh_adjustment_audit/inventory-seal.json', 'files', 'inventory'),
    ('owner_first/dev/owner-seal.json', 'records', 'owners'),
    ("stroke_learner/result-hashes.json", None, "."),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path, help="complete external pubmed_pilot directory")
    root = parser.parse_args().pilot
    anchors = json.loads((Path(__file__).resolve().parents[1] /
                          "tests/fixtures/senf_pubmed/seals.json").read_text())
    files = set()
    errors = []
    for name, key, base in SEALS:
        path = root / name
        assert sha(path) == anchors[name], name
        document = json.loads(path.read_text())
        for rel, expected in (document[key] if key else document).items():
            if base == "workspace":
                if not rel.startswith("pubmed_pilot/"):
                    continue
                if rel == "pubmed_pilot/../PLN-RAG-scope/core/statement_validation.py":
                    # This freeze recorded the unchanged parser dependency via its sibling worktree.
                    target = Path(__file__).resolve().parents[1] / "core/statement_validation.py"
                else:
                    target = root / Path(rel).relative_to("pubmed_pilot")
                    assert target.resolve().is_relative_to(root.resolve()), rel
            else:
                target = path.parent / base / rel
                if name.startswith("sample_size_pilot/") and "/" not in rel and rel.endswith(".packet.json"):
                    target = path.parent / "paired" / rel
                if base in ("inventory", "owners"):
                    target = target.with_suffix(".json")
            if not target.is_file() or sha(target) != expected:
                errors.append(f"{name} -> {rel}")
            files.add(target.resolve())
    if errors:
        raise SystemExit("Historical hash verification failed\n" + "\n".join(errors))
    captures = sum(p.name in ("ingest.json", "generation.json") for p in files)
    print(f"Verified {len(anchors)} manifest hashes and {len(files)} distinct referenced files, "
          f"including {captures} ingest or generation files.")


if __name__ == "__main__":
    main()
