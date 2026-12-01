from pathlib import Path
import sys,hashlib,json
D=Path(__file__).resolve().parent
P=D.parent
ROOT=P.parent
REPO=ROOT/'PLN-RAG-counts'
sys.path.insert(0,str(REPO))
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n');tmp.replace(p)
def verify():
    for name,digest in read(D/'design-freeze.json')['files'].items():
        assert sha(ROOT/name)==digest,name
    assert sha(D/'corpus.jsonl')==read(D/'inventory-seal.json')['corpus']
    assert sha(D/'inventory.json')==read(D/'inventory-seal.json')['inventory']
