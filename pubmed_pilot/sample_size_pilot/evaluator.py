import os,time
from urllib.request import Request,urlopen
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from common import *

CONFIG={"model":"moonshotai/kimi-k3","temperature":0,"max_tokens":15000,"response_format":{"type":"json_object"},"stream":False}
URL="https://openrouter.ai/api/v1/chat/completions"
RELS=("SampleSize","AdjustedFor")

def request(stage,key,data,validate):
    archive=D/"responses"
    archive.mkdir(exist_ok=True)
    messages=[{"role":"system","content":(D/(stage+".txt")).read_text()},{"role":"user","content":json.dumps(data,ensure_ascii=False)}]
    for i in range(1,5):
        path=archive/f"{stage}-{key}-{i}.json"
        if not path.exists():
            body=json.dumps({**CONFIG,"messages":messages}).encode()
            req=Request(URL,data=body,headers={"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"],"Content-Type":"application/json"})
            for retry in range(3):
                try:
                    with urlopen(req,timeout=400) as response: reply=json.load(response)
                    break
                except OSError:
                    if retry==2:raise
                    time.sleep(2**retry)
            save(path,reply)
        reply=read(path)
        try:
            assert reply["choices"][0]["finish_reason"]=="stop","incomplete response"
            result=json.loads(reply["choices"][0]["message"]["content"])
            validate(result)
            return result
        except (KeyError,TypeError,AssertionError,ValueError) as exc:
            error=str(exc)[:300] or "invalid references, types, symmetry or scope flags"
            if i==4:raise ValueError(key+" "+error) from exc
            messages=messages[:2]+[{"role":"assistant","content":reply["choices"][0]["message"].get("content","") or ""},
                                  {"role":"user","content":"Correct the JSON under the same rubric. Validation: "+error}]
def inventory(r):
    def valid(s):
        assert s["pmid"]==r["pmid"] and isinstance(s["recruitment"],str)
        for i,t in enumerate(s["targets"],1):
            assert t["id"]==f"T{i:02}" and t["relation"] in RELS and type(t["specific"]) is bool
            assert t["passage"] and t["passage"] in r["text"],"Use an exact contiguous quote: "+t["id"]
            assert all(t[k] for k in ("source","value","scope","cluster","assertion_status"))
    return request("inventory",r["pmid"],{"pmid":r["pmid"],"abstract":r["text"]},valid)

def score(item):
    p,rel=item
    packet=read(D/"paired"/f"{p}.packet.json")
    targets={t["id"]:t for t in packet["targets"] if t["relation"]==rel}
    fs=packet["frames"]
    exact={k for k,f in fs.items() if f["predicate"]==rel and len(f["values"])==2}
    packet.update(relation=rel,targets=list(targets.values()),eligible_frame_ids=sorted(exact),
                  dictionary={**read(D/"proposal.json")["definitions"],**read(PILOT/"adjustment_pilot/llm-proposal.json")["meaning_by_role"],
                              "Arg0":"first positional argument","Arg1":"second positional argument"})
    def valid(s):
        ts={t["id"]:t for t in s["targets"]}; js={f["id"]:f for f in s["frames"]}
        assert ts.keys()==targets.keys() and len(ts)==len(s["targets"]),"Enumerate all supplied targets once"
        assert exact<=js.keys()<=fs.keys() and len(js)==len(s["frames"]),"Include all exact frames once and use existing frame IDs"
        for k,t in ts.items():
            assert set(t["frames"])<=js.keys(),"Cited target frame absent from frame judgments"
            for arm in ("x","y"):
                pap,sp,faith=[t[arm+"_"+v] for v in ("paper","specific","faithful")]
                assert all(type(v) is bool for v in (pap,sp,faith))
                assert not pap or t["frames"],"Paper support requires a readable frame"
                assert faith==(pap and (sp or not targets[k]["specific"])),"Faithful flag must apply the target's specificity requirement"
        for k,f in js.items():
            assert set(f["target_ids"])=={t for t in ts if k in ts[t]["frames"]},"Target/frame links must agree both ways: "+k
            for flag in ("x_roles","y_roles","x_wrong","y_wrong","x_unsupported","y_unsupported","link_paper","link_specific"):
                assert type(f[flag]) is bool
            assert fs[k]["valid_link"] or not (f["link_paper"] or f["link_specific"]),"No link credit for invalid resolved reference "+k
            assert not f["link_specific"] or f["link_paper"],"Specific evidence link implies paper support"
            if k in exact and rel=="SampleSize":assert not f["x_roles"] and not f["x_wrong"],"Positional roles cannot earn semantic coverage or explicit misbinding"
        assert set(s["upstream"])<=packet["atoms"].keys()
    return p+"/"+rel,request("scoring",p+"-"+rel,packet,valid)

def main(stage):
    verify()
    assert sha(D/"corpus.jsonl")==(D/"corpus.sha256").read_text().split()[0]
    rows=list(map(json.loads,(D/"corpus.jsonl").read_text().splitlines()))
    with ThreadPoolExecutor(max_workers=3) as pool:
        if stage=="inventory":
            if (D/"inventory.sha256").exists():raise ValueError("Already sealed")
            studies=list(pool.map(inventory,rows))
            save(D/"inventory.json",dict(studies=studies,sealed_utc=datetime.now(timezone.utc).isoformat()))
            (D/"inventory.sha256").write_text(sha(D/"inventory.json")+"  inventory.json\n")
        elif stage=="score":
            assert sha(D/"inventory.json")==(D/"inventory.sha256").read_text().split()[0]
            save(D/"scores.json",dict(pool.map(score,[(r["pmid"],rel) for r in rows for rel in RELS])))
        else:raise ValueError(stage)
if __name__=="__main__":main(sys.argv[1])
