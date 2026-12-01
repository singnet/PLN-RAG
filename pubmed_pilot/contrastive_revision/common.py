import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent
BASE='80191c18702a44341848a002995c539e53bfe384'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rd(p):return json.loads(p.read_text())
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(p)
def now():return datetime.now(timezone.utc).isoformat()
def verify(seal):
    for f,v in rd(D/seal)['files'].items():assert sha(D/f)==v,f
