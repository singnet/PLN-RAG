"""Isolate one capture process per paper at the original reference revision."""
import os, json, hashlib, sys, asyncio, subprocess, concurrent.futures
from pathlib import Path
sys.path.insert(0,'/app')
from scripts.capture_senf_ingest import capture, protocol, read_corpus, write_json
D=Path(__file__).resolve().parent
prior=json.loads((D.parent/'owner_transfer/captures/protocol.json').read_text())
for k,v in prior['settings'].items():
    if v is not None: os.environ[k.upper()]=str(v)
os.environ['SENF_COLLECTIVE_MODEL_HINTS']='false'
from config import get_settings
get_settings.cache_clear()
for k,v in json.loads((D/'inventory-seal.json').read_text())['files'].items(): assert hashlib.sha256((D/k).read_bytes()).hexdigest()==v
rows=read_corpus(D/'corpus.jsonl','reserved')
out=D/'captures'
if __name__=='__main__':
    cfg=protocol(D/'corpus.jsonl','reserved')
    for k in ('settings','source_sha256','packages','parser_program_sha256'): assert cfg[k]==prior[k],k
    if len(sys.argv)>1:
        row=next(r for r in rows if r['pmid']==sys.argv[1])
        assert not (out/row['pmid']).exists()
        asyncio.run(capture(row,out))
    else:
        out.mkdir(exist_ok=True)
        write_json(out/'protocol.json',cfg)
        def run(r):
            if not (out/r['pmid']).exists():
                return subprocess.run([sys.executable,__file__,r['pmid']]).returncode
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            if any(pool.map(run,rows)):sys.exit(1)
