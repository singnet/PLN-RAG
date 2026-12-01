import hashlib
import json
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
PILOT = D.parent
REPO = PILOT.parent / "PLN-RAG"
sys.path.insert(0,str(REPO))
from core.senf.extractor import _ROLE_REGISTRIES, SENFExtractor
from core.senf.exemplars import score_exemplars
from core.senf.types import senf_from_payload, senf_to_payload

def read(p):
    return json.loads(p.read_text())

def save(p,x):
    tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
    tmp.replace(p)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def registries():
    old=read(PILOT/"adjustment_pilot/llm-proposal.json")
    new=read(D/"proposal.json")
    base={**_ROLE_REGISTRIES["baseline"],("AdjustedFor",2):tuple(old["roles"])}
    return base,{**base,(new["predicate"],new["arity"]):tuple(new["roles"])}

def registry_id(mapping):
    entries=[{"predicate":p,"arity":a,"roles":rs} for (p,a),rs in sorted(mapping.items())]
    return hashlib.sha256(json.dumps(entries,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def extract(model,sid,text,atoms):
    record=senf_to_payload(score_exemplars(model.extract(sid,text,atoms)))
    if senf_from_payload(record) is None:
        raise ValueError("Undecodable payload")
    return record

def models():
    a,b=registries()
    from unittest.mock import patch
    with patch.dict(_ROLE_REGISTRIES, {"pilot_a":a,"pilot_b":b}):
        return SENFExtractor(role_registry="pilot_a"),SENFExtractor(role_registry="pilot_b")

def verify():
    fr=read(D/"freeze.json")
    for name,digest in fr["files"].items():
        if sha(PILOT.parent/name)!=digest: raise ValueError("Frozen file changed: "+name)
    if [registry_id(m) for m in registries()]!=fr["registry_sha256"]:raise ValueError("Registry mismatch")
    return fr
