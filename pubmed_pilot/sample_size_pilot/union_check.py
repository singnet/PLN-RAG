from common import *
from evaluator import request
from unittest.mock import patch
import independent
from datetime import datetime,timezone
p="34012495";rel="AdjustedFor";key=p+"/"+rel
packet=read(D/"paired"/f"{p}.packet.json")
added=[k for k,v in packet["frames"].items() if v["predicate"]=="AdjustedOddsRatio" and len(v["values"])==3]
assert len(added)==7
paths=[D/"comparison_scope.md",D/"union_check.py",D/"scoring.txt",D/"fidelity.txt",D/"paired"/f"{p}.packet.json"]
freeze=D/"union-check-freeze.json"
if sys.argv[1]=="freeze":
    assert not freeze.exists()
    save(freeze,dict(utc=datetime.now(timezone.utc).isoformat(),added=added,hashes={z.name:sha(z) for z in paths}))
    raise SystemExit
assert read(freeze)["hashes"]=={z.name:sha(z) for z in paths}
targets=[t for t in packet["targets"] if t["relation"]==rel]
assert len(targets)==1
data=dict(pmid=p,abstract=packet["source"],relation=rel,targets=targets,atoms=packet["atoms"],frames=packet["frames"],
          eligible_frame_ids=[],candidate_output_ids=added,
          clarification="Evaluate each listed adjusted-estimate frame as an alternative expression of an adjustment with unspecified covariates. A study-design frame alone is context only. Do not treat the factor whose odds ratio is reported as a covariate. For each output score whether its OWN stored passage supports that estimate's adjustment at its stated specificity.")
def validate(s):
    assert {f["id"] for f in s["frames"]}==set(added),"Return a frame judgment for each of the seven candidate outputs"
    assert [t["id"] for t in s["targets"]]==[targets[0]["id"]]
    for f in s["frames"]:
        assert all(type(f[k]) is bool for k in ("link_paper","link_specific","x_roles","y_roles","x_wrong","y_wrong","x_unsupported","y_unsupported"))
        assert not f["link_specific"] or f["link_paper"]
        assert not f["link_paper"] or packet["frames"][f["id"]]["valid_link"]
        assert set(f["target_ids"])<={targets[0]["id"]}
links=request("scoring",p+"-union",data,validate)
save(D/"union-link-judgments.json",links)
def union_request(stage,label,raw,valid):
    raw["output_ids"]=added
    raw["clarification"]="Assess the seven adjusted estimates as alternative expressions of the target with unspecified covariates. The regression method frame is context only. Cite the listed estimates in target frames; mention ancillary context in the reason."
    def validate_sem(s):
        assert [t["id"] for t in s["targets"]]==[targets[0]["id"]]
        assert {f["id"] for f in s["outputs"]}==set(added)
        for t in s["targets"]:
            assert set(t["frames"])<=set(added)
            for a in ("x","y"):
                assert t[a+"_faithful"]==(t[a+"_paper"] and t[a+"_specific"])
        for f in s["outputs"]:assert all(type(f[a+"_unsupported"]) is bool for a in ("x","y"))
    return request(stage,p+"-union",raw,validate_sem)
with patch.object(independent,"request",union_request):
    _,sem=independent.run(key)
save(D/"union-fidelity.json",sem)
