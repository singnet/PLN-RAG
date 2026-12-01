#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../.."
src=$(mktemp -d)
trap 'rm -rf -- "$src"' EXIT
git -C PLN-RAG-scope archive 80191c18702a44341848a002995c539e53bfe384 | tar -x -C "$src"
docker run --rm --network pln-rag_default -e QDRANT_URL=http://qdrant:6333 -e OPENAI_API_KEY=offline -e PYTHONDONTWRITEBYTECODE=1 -v "$src:/app:ro" -v "$PWD/pubmed_pilot:/pilot:ro" -v "$PWD/pubmed_pilot/stroke_learner:/pilot/stroke_learner" sha256:4ff0a1c4069ceaeb20460f7ca6981454c7ac59fda6e88ead5a8d7f40520f67aa python3 /pilot/stroke_learner/retrieve.py
