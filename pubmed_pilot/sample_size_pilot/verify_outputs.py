"""Verify capture lineage and seal all final outputs, including evaluator responses and primary evidence."""
import subprocess
from common import *
from benchmark_replay import content_hash

def main():
    fr=verify()
    assert sha(D/"inventory.json")== (D/"inventory.sha256").read_text().split()[0]
    assert sha(D/"corpus.jsonl")== (D/"corpus.sha256").read_text().split()[0]
    totals={"attempts":0,"complete":0,"generation_calls":0,"accepted_atoms":0,"frames":0}
    inputs=list(map(json.loads,(D/"corpus.jsonl").read_text().splitlines()))
    assert [r["pmid"] for r in inputs]==fr["pmids"]
    for r in inputs:
        p=r["pmid"];root=D/"capture"/p
        assert r["text_sha256"]==hashlib.sha256(r["text"].encode()).hexdigest()
        attempts=list(root.glob("*/ingest.json"));totals["attempts"]+=len(attempts)
        if not attempts:continue
        tr=read(attempts[0]);tape=read(attempts[0].parent/"generation.json")
        assert tr["pmid"]==p==tape["metadata"]["pmid"] and tr["text_sha256"]==r["text_sha256"]==tape["metadata"]["text_sha256"]
        totals["complete"]+=int(tr["complete"])
        if tr["complete"]:
            assert (root/"complete.json").exists()
            cursor=0
            for batch in tr["batches"]:
                assert batch["generation_start"]==cursor
                cursor=batch["generation_stop"]
            assert cursor==len(tape["calls"])
        for i,call in enumerate(tape["calls"]):
            assert call["call_index"]==i and call["case_id"]==p
            assert content_hash(call["context"])==call["context_sha256"]
        totals["generation_calls"]+=len(tape["calls"])
        totals["accepted_atoms"]+=sum(len(b.get("accepted_atoms",[])) for b in tr["batches"])
        totals["frames"]+=sum(len((b.get("senf") or {}).get("frames",[])) for b in tr["batches"])
    files=[p for p in D.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name!="output-manifest.json"]
    save(D/"output-manifest.json",dict(counts=totals,files={str(p.relative_to(D)):sha(p) for p in sorted(files)}))
    print(totals)
if __name__=="__main__":main()
