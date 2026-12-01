"""Run one full, isolated ingest for each selected abstract and extractor arm."""
import asyncio
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, "/app")
from scripts.capture_senf_ingest import capture, protocol, read_corpus, write_json


def main():
    phase, arm, *paper = sys.argv[1:]
    assert phase in ("controls", "development", "fresh") and arm in ("off", "frozen", "revised")
    path = D / f"{phase}.jsonl"
    import hashlib
    if phase == "fresh":
        seal = json.loads((D / "seal.json").read_text())
        for name, digest in seal["hashes"].items():
            assert hashlib.sha256((D / name).read_bytes()).hexdigest() == digest, name
    rows = read_corpus(path, "reserved")
    out = D / phase / arm
    out.mkdir(parents=True, exist_ok=True)
    os.environ.update(PARSER="canonical_senf_pln", SENF_ANALYSIS_SCOPE_HINTS=str(arm != "off"),
                      SENF_ROLE_REGISTRY="pubmed_count_expanded", SENF_WEAVE_ENGINE="beam", SENF_EMIT_BRIDGE_ATOMS="false",
                      SENF_COUNTERFACTUAL_ENABLED="false", SENF_FEATURE_PROVIDER="none", CONCEPTNET_ENABLED="false",
                      PARSER_BATCH_SENTENCES="4", PARSER_BATCH_MAX_CHARS="2000")
    from config import get_settings
    get_settings.cache_clear()
    if paper:
        asyncio.run(capture(next(r for r in rows if r["pmid"] == paper[0]), out))
        return
    cfg = protocol(path, "reserved")
    manifest = out / "protocol.json"
    if manifest.exists() and json.loads(manifest.read_text()) != cfg:
        raise RuntimeError("Capture settings changed")
    write_json(manifest, cfg)
    def run(row):
        if not (out / row["pmid"] / "complete.json").exists():
            subprocess.run([sys.executable, __file__, phase, arm, row["pmid"]], check=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run, rows))


if __name__ == "__main__":
    main()
