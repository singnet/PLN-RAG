import os,asyncio,subprocess
from concurrent.futures import ThreadPoolExecutor
from shared import *
from scripts.capture_senf_ingest import capture,protocol,read_corpus

def main():
    fr=verify()
    assert sha(D/"corpus.jsonl")==(D/"corpus.sha256").read_text().split()[0]
    assert sha(D/"inventory.json")==(D/"inventory.sha256").read_text().split()[0]
    os.environ.update(PARSER="canonical_senf_pln",OPENAI_MODEL="openrouter/moonshotai/kimi-k3",PARSER_BATCH_SENTENCES="4",
             PARSER_BATCH_MAX_CHARS="2000",SENF_ROLE_REGISTRY=BASE,SENF_WEAVE_ENGINE="beam",SENF_EMIT_BRIDGE_ATOMS="false",
             SENF_COUNTERFACTUAL_ENABLED="false",SENF_FEATURE_PROVIDER="none",CONCEPTNET_ENABLED="false")
    from config import get_settings
    get_settings.cache_clear()
    rows=read_corpus(D/"corpus.jsonl","reserved");run=D/"capture"
    if len(sys.argv)>1:
        asyncio.run(capture(next(r for r in rows if r["pmid"]==sys.argv[1]),run));return
    cfg=protocol(D/"corpus.jsonl","reserved")
    ref=read(P/"adjustment_pilot/generation-config.json")["generation"]
    expected={**ref["settings"],"senf_role_registry":BASE}
    assert cfg["settings"]==expected and all(cfg[k]==ref[k] for k in ("parser_program_sha256","packages","python"))
    for n,v in cfg["source_sha256"].items():assert sha(REPO/n)==v
    save(run/"protocol.json",cfg)
    def one(r):
        if not (run/r["pmid"]).exists():
            rc=subprocess.run([sys.executable,__file__,r["pmid"]]).returncode
            if rc:print("FAILED",r["pmid"],rc,flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(one,rows))
if __name__=="__main__":main()
