#!/bin/bash
set -eu
image=sha256:4ff0a1c4069ceaeb20460f7ca6981454c7ac59fda6e88ead5a8d7f40520f67aa
repo=$PWD/PLN-RAG-ownership-selector
out=$PWD/stage1l_selector_context
docker run --rm --pull never --network none --user "$(id -u):$(id -g)" --tmpfs /app/data/atomspace:mode=1777 -e LITELLM_LOCAL_MODEL_COST_MAP=True -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e OPENAI_API_KEY=offline -e PLNRAG_BENCHMARK_IGNORE_DOTENV=1 -e PLNRAG_SYMBOL_NORMALIZATION_VERSION=2 -e SENF_FEATURE_PROVIDER=none -e CONCEPTNET_ENABLED=false -v "$repo:/app:ro" -v "$PWD/stage1j_fresh_panel:/saved:ro" -v "$PWD/stage1k_analysis_ownership:/ownership:ro" -v "$PWD/pubmed_pilot/role_questions:/rod:ro" -v "$PWD/pubmed_pilot/stroke_learner:/pilot/stroke_learner:ro" -v "$out:/exp" "$image" "$@"
