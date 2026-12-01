"""Run one isolated reference service per whole abstract after checking its inventory seal."""
import asyncio
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0,'/app')
from scripts.capture_senf_ingest import capture, protocol, read_corpus, write_json
D=Path(__file__).resolve().parent
rows=read_corpus(D/'corpus.jsonl','reserved')
out=D/'captures'

def main():
    seal=json.loads((D/'inventory-seal.json').read_text())
    for r in rows:
        p=r['pmid']
        assert hashlib.sha256((D/'inventory'/(p+'.json')).read_bytes()).hexdigest()==seal['files'][p]
    cfg=protocol(D/'corpus.jsonl','reserved')
    prior=json.loads(Path('/prior.json').read_text())
    for field in ('settings','source_sha256','parser_program_sha256','packages'):
        assert cfg[field]==prior[field],field
    if len(sys.argv)>1:
        asyncio.run(capture(next(r for r in rows if r['pmid']==sys.argv[1]),out))
        return
    write_json(out/'protocol.json',cfg)
    def one(row):
        if not (out/row['pmid']/'complete.json').exists():
            subprocess.run([sys.executable,__file__,row['pmid']],check=True)
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(one,rows))
if __name__=='__main__':main()
