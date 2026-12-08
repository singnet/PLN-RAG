# Offline selector and stored-context replay

The saved Stage 1j panel, 30-target ownership audit, transfer receipts and development proof fixtures live in the SENF expansion experiment workspace. The launcher mounts the implementation and fixtures read-only in the pinned PeTTaChainer image with networking disabled. Copy the replay files into the experiment directory so the tokenizer and packer resolve their historical workspace paths.

From the workspace root with this worktree named `PLN-RAG-ownership-selector`:

```bash
mkdir -p stage1l_selector_context
cp PLN-RAG-ownership-selector/experiments/analysis_ownership/offline/* stage1l_selector_context/
bash stage1l_selector_context/reproduce.sh
```

The resulting `per-paper.tsv`, `exposures.tsv`, and `per-question.tsv` record the outcomes. Each selector mode keeps the PeTTa queries and proof leaves. The changed paper also has the actual training token IDs and offsets. The service uses an exact-input cached renderer for the transfer questions. A missing renderer receipt is recorded as technical missingness. All five biomedical questions are proof-level diagnostics with prose synthesis disabled.

The frozen source answers and masks are in `protocol.md`. The implementation and dependency revisions are in `config.json`. The replay uses an existing local GPT-2 tokenizer and Run-30 notebook; it never loads a learner checkpoint or performs a training step.
