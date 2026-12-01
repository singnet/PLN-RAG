"""Score semantic assertions without any frame-level source link, in fresh contexts for all cells."""
from common import *
from evaluator import request,RELS,CONFIG
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone

def run(key):
    p,rel=key.split("/")
    packet=read(D/"paired"/f"{p}.packet.json")
    established=read(D/"scores.json")[key]
    outputs=[f["id"] for f in established["frames"]]
    targets={t["id"]:t for t in packet["targets"] if t["relation"]==rel}
    stripped={k:{a:b for a,b in f.items() if a not in ("link","valid_link","source_unit","frame_id")} for k,f in packet["frames"].items()}
    data=dict(pmid=p,relation=rel,abstract=packet["source"],targets=list(targets.values()),atoms=packet["atoms"],
              frames=stripped,output_ids=outputs,definitions={**read(D/"proposal.json")["definitions"],
                  **read(PILOT/"adjustment_pilot/llm-proposal.json")["meaning_by_role"]})
    def valid(s):
        assert sorted(t["id"] for t in s["targets"])==sorted(targets)
        assert sorted(f["id"] for f in s["outputs"])==sorted(outputs)
        for t in s["targets"]:
            assert set(t["frames"])<=set(outputs)
            for a in ("x","y"):
                pap,sp,faith=[t[a+"_"+v] for v in ("paper","specific","faithful")]
                assert all(type(v) is bool for v in (pap,sp,faith))
                assert not pap or t["frames"]
                assert faith==(pap and (sp or not targets[t["id"]]["specific"])),"Apply specificity definition"
        assert all(type(f[a+"_unsupported"]) is bool for f in s["outputs"] for a in ("x","y"))
    return key,request("fidelity",p+"-"+rel,data,valid)

if __name__=="__main__":
    verify()
    files=[D/n for n in ("fidelity.txt","independent.py","scores.json","inventory.json","separate_results.py")]
    files+=list((D/"paired").glob("*.packet.json"))
    manifest=D/"fidelity-freeze.json"
    if sys.argv[1]=="freeze":
        assert not manifest.exists()
        save(manifest,dict(utc=datetime.now(timezone.utc).isoformat(),model=CONFIG,scope="All 16 study-relation cells. Mask evidence links; keep primary role and link judgments. Reassess semantic fidelity and unsupported assertions.",
                           inputs={p.name:sha(p) for p in files}))
    else:
        assert {p.name:sha(p) for p in files}==read(manifest)["inputs"]
        with ThreadPoolExecutor(max_workers=3) as pool:
            save(D/"independent-fidelity.json",dict(pool.map(run,read(D/"scores.json"))))
