#!/bin/bash
# Run from the SENF expansion workspace root with the original saved inputs.
set -eu
exp=stage1l_selector_context
python3 "$exp/fixed_probes.py"
bash "$exp/replay.sh" python3 /exp/panel.py
for script in questions controls probes; do bash "$exp/replay.sh" sh "/exp/$script.sh"; done
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=2 \
  "${PACK_PYTHON:-python3}" "$exp/pack_score.py"
python3 "$exp/check.py"
bash "$exp/replay.sh" python3 -m pytest -o addopts='' -p no:cacheprovider -q tests/test_rehearsal_comparison.py tests/test_analysis_ownership.py
