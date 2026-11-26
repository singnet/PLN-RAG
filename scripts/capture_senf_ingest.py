"""Capture the unchanged SENF service ingest path for a JSONL corpus."""
import argparse
import asyncio
from copy import deepcopy
import fcntl
import hashlib
import json
import os
import sys
import time
import uuid
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_corpus(path, split):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    ids = set()
    groups = {}
    for row in rows:
        pmid = row["pmid"]
        if not pmid.isascii() or not pmid.isdigit() or pmid in ids:
            raise ValueError(f"Invalid or repeated PMID: {pmid}")
        ids.add(pmid)
        if not row["text"].strip() or digest(row["text"].encode()) != row["text_sha256"]:
            raise ValueError(f"Text checksum mismatch or empty abstract: {pmid}")
        if groups.setdefault(row["study_group"], row["split"]) != row["split"]:
            raise ValueError(f"Study group crosses splits: {row['study_group']}")
    selected = [r for r in rows if r["split"] == split]
    if not selected:
        raise ValueError(f"No records for split {split}")
    return selected


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def generation_usage(entry):
    """Keep billing metadata only. Missing provider measurements stay null."""
    response = entry["response"]
    usage = response.usage.model_dump() if response.usage is not None else {}
    return {
        "generation_id": response.id,
        "model": response.model,
        "provider": getattr(response, "provider", None),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "provider_cost_usd": usage.get("cost"),
        "litellm_cost_usd": entry.get("cost"),
    }


async def capture(row, out):
    from benchmark_replay import GenerationTape
    from config import get_settings
    from core.service import PLNRAGService
    from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser

    pmid = row["pmid"]
    attempt = uuid.uuid4().hex
    directory = out / pmid / attempt
    directory.mkdir(parents=True)
    batches = []
    tape = GenerationTape("capture", directory / "generation.json",
                          metadata={"pmid": pmid, "text_sha256": row["text_sha256"]})

    class ObservedParser(CanonicalSENFPLNParser):
        def _generate(self, sentences, context):
            lm = self._module.get_lm()
            previous = {entry["uuid"] for entry in lm.history}
            started = time.monotonic()
            try:
                return super()._generate(sentences, context)
            finally:
                batches[-1]["generation_seconds"] += time.monotonic() - started
                batches[-1]["responses"].extend(
                    generation_usage(entry) for entry in lm.history if entry["uuid"] not in previous
                )

        def parse_batch(self, texts, context):
            batch = {"text_units": list(texts), "generation_start": len(tape.calls),
                     "generation_seconds": 0.0, "responses": []}
            batches.append(batch)
            result = super().parse_batch(texts, context)
            batch.update(generation_stop=len(tape.calls), parser_atoms=list(result.statements))
            return result

        def prepare_ingest(self, parse_result, accepted):
            batches[-1]["accepted_atoms"] = list(accepted)
            started = time.monotonic()
            metadata = super().prepare_ingest(parse_result, accepted)
            batches[-1]["prepare_seconds"] = time.monotonic() - started
            batches[-1]["senf"] = (metadata or {}).get("senf")
            return metadata

    start = time.monotonic()
    backend = tape.backend("canonical_senf_pln", pmid)
    backend.set_phase("ingest")
    with TemporaryDirectory() as tmp:
        os.environ.update(QDRANT_COLLECTION=f"senfpilot_{attempt}",
                          ATOMSPACE_PATH=str(Path(tmp) / "store" / "kb.metta"))
        get_settings.cache_clear()
        service = None
        info = {"complete": False, "error_type": "interrupted"}
        try:
            parser = ObservedParser()
            parser.set_generation_backend(backend)
            service = PLNRAGService(parser)
            # Observe validation and actual backend acceptance at their native boundaries.
            add_statements = service._reasoner.add_statements_report
            def observe_add(statements):
                started = time.monotonic()
                added, rejected = add_statements(statements)
                batches[-1].update(reasoner_input=list(statements), reasoner_rejected=deepcopy(rejected),
                                   reasoner_add_seconds=time.monotonic() - started)
                return added, rejected

            service._reasoner.add_statements_report = observe_add
            result, = await service.ingest_batch([row["text"]])
            backend.finish()
            # A fully observed zero-yield document is a baseline outcome.
            # Service exceptions return parser_calls=0 and must be retried.
            complete = (result.parser_calls > 0 and len(batches) == result.parser_calls
                        and all("senf" in b for b in batches))
            info = {"result": result.model_dump(exclude={"text"}), "complete": complete}
        except Exception as exc:
            info = {"complete": False, "error_type": type(exc).__name__}
            raise
        finally:
            tape.save()
            info.update(pmid=pmid, split=row["split"], text_sha256=row["text_sha256"],
                        batches=batches, elapsed_seconds=time.monotonic() - start)
            write_json(directory / "ingest.json", info)
            if service is not None:
                # This service owns a unique per-attempt collection.
                service._vector_store.reset()
                service._vector_store.close()
    if not complete:
        raise RuntimeError(f"Incomplete PMID {pmid}; inspect {directory}")
    write_json(out / pmid / "complete.json", {"attempt": attempt})


def protocol(corpus, split):
    from config import get_settings
    from urllib.parse import urlsplit
    cfg = get_settings()
    settings = cfg.model_dump(exclude={"openai_api_key", "langextract_api_key",
                                       "qdrant_collection", "atomspace_path"})
    for key in ("openai_base_url", "langextract_model_url", "ollama_url", "qdrant_url"):
        if settings[key]:
            url = urlsplit(settings[key])
            host = url.hostname or ""
            if url.port:
                host += f":{url.port}"
            settings[key] = f"{url.scheme}://{host}{url.path}"
    paths = sorted((REPO / "core").rglob("*.py")) + sorted((REPO / "parsers").glob("*.py"))
    paths.extend(REPO / name for name in ("Dockerfile", "benchmark_replay.py", "config.py",
                                         "storage/vector_store.py", "scripts/capture_senf_ingest.py"))
    return {"corpus_sha256": digest(corpus.read_bytes()), "split": split,
            "settings": settings,
            "source_sha256": {str(p.relative_to(REPO)): digest(p.read_bytes()) for p in paths},
            "parser_program_sha256": digest(Path(cfg.canonical_pln_nl2pln_module_path).read_bytes()),
            "packages": {p: version(p) for p in ("dspy", "litellm", "numpy", "pydantic")},
            "python": sys.version}


async def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("corpus", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--split", choices=("development", "reserved"), default="development")
    args = cli.parse_args()
    rows = read_corpus(args.corpus, args.split)
    os.environ.update(PARSER="canonical_senf_pln", SENF_WEAVE_ENGINE="beam",
                      SENF_EMIT_BRIDGE_ATOMS="false", SENF_COUNTERFACTUAL_ENABLED="false",
                      SENF_FEATURE_PROVIDER="none", CONCEPTNET_ENABLED="false")
    current = protocol(args.corpus, args.split)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        meta = args.output / "protocol.json"
        if meta.exists() and json.loads(meta.read_text()) != current:
            raise ValueError("Run configuration changed; choose a new output folder")
        write_json(meta, current)
        for row in rows:
            if not (args.output / row["pmid"] / "complete.json").exists():
                await capture(row, args.output)


if __name__ == "__main__":
    asyncio.run(main())
