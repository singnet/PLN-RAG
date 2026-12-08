#!/bin/sh
set -eu
for dataset in camera collection; do
 for arm in A B C; do
  python3 /app/experiments/analysis_ownership/context_replay.py "$dataset" "$arm" > "/exp/$dataset-$arm.log" 2>&1
 done
done
