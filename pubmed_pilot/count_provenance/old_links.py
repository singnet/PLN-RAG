"""Shadow the inherited linker on exactly the fresh accepted inputs; keep both scored registries frozen."""
import json,sys
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent.parent/"PLN-RAG"))
from core.senf.extractor import SENFExtractor,_ROLE_REGISTRIES
from core.senf.types import senf_to_payload
def read(p):return json.loads(p.read_text())
audit=read(D/"audit.json")
comparisons=[]
for m in sorted((D/"capture").glob("*/complete.json")):
    p=m.parent.name
    expected={r["id"]:r for r in audit[p]["outputs"]}
    inputs=read(m.parent/read(m)["attempt"]/"ingest.json")["batches"]
    base={**_ROLE_REGISTRIES["baseline"],("SampleSize",2):("SampleScope","ReportedSize"),("AdjustedFor",2):("AnalysisSource","Covariate")}
    with patch.dict(_ROLE_REGISTRIES,{"previous":base}):
        model=SENFExtractor(role_registry="previous")
    for i,b in enumerate(inputs,1):
        s=b["senf"]
        if not s:continue
        original=senf_to_payload(model.extract(s["sentence_id"]," ".join(b["text_units"]),s["source_atoms"]))
        for j,f in enumerate(original["frames"],1):
            k=f"F{i}.{j}"
            if k not in expected:continue
            row=expected[k];span=f["clause_span"]
            old=f["source_text"][span["start"]:span["end"]] if span else None
            new=row["frame"]["link"]
            comparisons.append(dict(pmid=p,id=k,accepted=row["atoms"],before=old,after=new,changed=old!=new,
                                    after_correct=row["evidence"]["supports"]))
(D/"fresh-link-comparison.json").write_text(json.dumps(comparisons,indent=2,ensure_ascii=False)+"\n")
for r in comparisons:
    if r["changed"]:print(r["pmid"],r["accepted"][0],r["before"])
