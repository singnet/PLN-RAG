"""Verify frozen source, matched settings, whole-paper ingestion and strict payload readability offline."""
from blind import D,P,read,digest,save
from core.senf.types import senf_from_payload
import json

def main():
    frozen=read(D/"freeze.json")
    for name,h in frozen["files"].items():assert digest(P.parent/name)==h,name
    for name,h in read(D/"seal.json")["hashes"].items():assert digest(D/name)==h,name
    for name,h in read(D/"judgment-seal.json")["files"].items():assert digest(D/name)==h,name
    configs=[read(D/"fresh"/a/"protocol.json") for a in ("off","frozen","revised")]
    assert [c["settings"]["senf_analysis_scope_hints"] for c in configs]==[False,True,True]
    configs[0]["settings"]["senf_analysis_scope_hints"]=True
    assert configs[0]==configs[1]
    old,new=[c["source_sha256"] for c in configs[1:]]
    assert [n for n in old if old[n]!=new[n]]==["parsers/canonical_senf_pln_parser.py"]
    configs[2]["source_sha256"]=old
    assert configs[1]==configs[2]
    stats={}
    for arm in ("off","frozen","revised"):
        n=frames=calls=responses=0
        for row in map(json.loads,(D/"fresh.jsonl").read_text().splitlines()):
            root=D/"fresh"/arm/row["pmid"]
            runs=list(root.glob("*/ingest.json"))
            assert len(runs)==1
            cap=read(runs[0]);gen=read(runs[0].parent/"generation.json")
            assert cap["complete"] and cap["text_sha256"]==row["text_sha256"]==gen["metadata"]["text_sha256"]
            for b in cap["batches"]:
                n+=1
                responses+=len(b['responses'])
                assert b["senf"] is not None and senf_from_payload(b["senf"]) is not None
                frames+=len(b["senf"]["frames"])
            calls+=len(gen['calls'])
        stats[arm]=dict(batches=n,readable_frames=frames,logical_draws=calls,provider_responses=responses)
    save(D/"validation.json",stats)
if __name__=="__main__":main()
