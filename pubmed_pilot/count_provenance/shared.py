import csv
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent
ROOT=P.parent
REPO=ROOT/"PLN-RAG-counts"
sys.path.insert(0,str(REPO))
from core.senf.extractor import SENFExtractor, _ROLE_REGISTRIES
from core.senf.types import senf_from_payload, senf_to_payload
from core.senf.exemplars import score_exemplars

BASE="pubmed_count_base"
EXP="pubmed_count_expanded"
SIGS={k[0]:v for k,v in _ROLE_REGISTRIES[EXP].items() if k not in _ROLE_REGISTRIES[BASE]}
COUNT=list(SIGS)+["SampleSize"]
def read(p):return json.loads(p.read_text())
def save(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    tmp.replace(p)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
    frozen=read(D/"freeze.json")
    for k,v in frozen["files"].items():
        if sha(ROOT/k)!=v:raise ValueError("Changed frozen input "+k)
    return frozen
def project(old,batch,registry):
    atoms=old["source_atoms"]
    accepted={" ".join(a.split()) for a in batch["accepted_atoms"]}
    assert all(a in accepted for a in atoms)
    obj=SENFExtractor(role_registry=registry).extract(old["sentence_id"]," ".join(batch["text_units"]),atoms)
    payload=senf_to_payload(score_exemplars(obj))
    if senf_from_payload(payload) is None:raise ValueError("Unreadable replay "+old["sentence_id"])
    return payload
def normalized_provenance(record):
    v=deepcopy(record)
    for f in v["frames"]:
        for k in ("frame_span","clause_span"):f.pop(k,None)
        f["context"].pop("source_unit_id",None)
    return v
def role_only(x,y):
    expected=deepcopy(x)
    for f in expected["frames"]:
        if f["predicate_head"] in SIGS and len(f["roles"])==2:
            for i,r in enumerate(f["roles"]):
                assert (r["position"],r["name"])==(i,f"Arg{i}")
                r["name"]=SIGS[f["predicate_head"]][i]
    if expected!=y:raise ValueError("Registry collateral change")
def link(f,payload):
    u=next(u for u in payload["source_units"] if u["source_unit_id"]==f["context"]["source_unit_id"])
    span=f["clause_span"]
    if span is None:return None
    text=f["source_text"][span["start"]:span["end"]]
    assert text==u["text"] and span==u["char_span"]
    return text
def values(f,payload):
    syms={e["entity_id"]:e["canonical_symbol"] for e in payload["entities"]}
    return [syms[r["filler"]["entity_id"]] if r["filler"]["type"]=="entity_ref" else
            next((r["filler"][k] for k in ("value","canonical_symbol","frame_id") if k in r["filler"]),None) for r in f["roles"]]
def batches(root):
    for m in sorted(root.glob("*/complete.json")):
        trace=m.parent/read(m)["attempt"]/"ingest.json"
        yield m.parent.name,read(trace)["batches"]
