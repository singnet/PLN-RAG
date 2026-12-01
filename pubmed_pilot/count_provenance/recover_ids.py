"""Use either supplied, one-to-one frame identifier when reading a saved evaluator response."""
from unittest.mock import patch
import fresh
from shared import *

def from_cache(stage,p,info,validate):
    paths=sorted((D/"responses").glob(f"{stage}-{p}-*.json"))
    for path in paths:
        reply=read(path)["choices"][0]
        if reply["finish_reason"]!="stop":continue
        try:
            result=json.loads(reply["message"]["content"])
            if stage=="link":
                aliases={f["frame_id"]:fid for fid,f in info["outputs"].items()}
                assert len(aliases)==len(info["outputs"])
                for r in result["frames"]:
                    r["id"]=aliases.get(r["id"],r["id"])
            validate(result)
            provenance.append(dict(pmid=p,stage=stage,response=path.name))
            return result
        except (AssertionError,TypeError,KeyError,ValueError):
            continue
    raise ValueError(f"No valid archived response for {stage}-{p}")

if __name__=="__main__":
    verify()
    provenance=[]
    with patch.object(fresh.client,"request",from_cache):
        scores=[fresh.evaluate(r) for r in fresh.sources()]
    if not (D/"scores.json").exists():
        save(D/"scores.json",scores)
        save(D/"scoring-source-records.json",provenance)
