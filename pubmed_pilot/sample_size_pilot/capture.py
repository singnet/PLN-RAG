import os,asyncio,subprocess
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from common import *
from common import _ROLE_REGISTRIES
from scripts.capture_senf_ingest import capture,protocol,read_corpus
from core.senf.extractor import SENFExtractor

RUN=D/"capture"
def main():
    verify()
    assert sha(D/"inventory.json")== (D/"inventory.sha256").read_text().split()[0]
    assert sha(D/"corpus.jsonl")== (D/"corpus.sha256").read_text().split()[0]
    os.environ.update(PARSER="canonical_senf_pln",OPENAI_MODEL="openrouter/moonshotai/kimi-k3",
        PARSER_BATCH_SENTENCES="4",PARSER_BATCH_MAX_CHARS="2000",SENF_ROLE_REGISTRY="baseline",SENF_WEAVE_ENGINE="beam",
        SENF_EMIT_BRIDGE_ATOMS="false",SENF_COUNTERFACTUAL_ENABLED="false",SENF_FEATURE_PROVIDER="none",CONCEPTNET_ENABLED="false")
    from config import get_settings
    get_settings.cache_clear()
    rows=read_corpus(D/"corpus.jsonl","reserved")
    a,_=registries()
    if sys.argv[1:]:
        with patch.dict(_ROLE_REGISTRIES,{"baseline":a}):
            assert SENFExtractor()._roles==a
            asyncio.run(capture(next(r for r in rows if r["pmid"]==sys.argv[1]),RUN))
        return
    RUN.mkdir(exist_ok=True)
    live=protocol(D/"corpus.jsonl","reserved")
    old=read(PILOT/"adjustment_pilot/generation-config.json")["generation"]
    for k in live:
        if k!="corpus_sha256" and live[k]!=old[k]:raise ValueError("Runtime config mismatch: "+k)
    save(RUN/"protocol.json",dict(**live,effective_registry_sha256=registry_id(a)))
    def one(r):
        p=r["pmid"]
        if (RUN/p).exists():return
        status=subprocess.run([sys.executable,__file__,p]).returncode
        if status:print("Failed study",p,status,flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(one,rows))
if __name__=="__main__":main()
