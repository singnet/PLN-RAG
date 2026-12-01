"""Recover verbatim typography when all source-only format retries used ordinary spaces."""
import re
from unittest.mock import patch
import evaluator as ev
from common import *
import datetime
notes=[]
def from_saved(stage,key,data,validate):
    paths=sorted((D/"responses").glob(f"inventory-{key}-*.json"))
    def load(p):
        raw=read(p)
        assert raw["choices"][0]["finish_reason"]=="stop"
        return json.loads(raw["choices"][0]["message"]["content"])
    for p in paths:
        try:
            s=load(p);validate(s);return s
        except (AssertionError,ValueError,KeyError):
            continue
    s=load(paths[-1])
    for t in s["targets"]:
        q=t["passage"]
        if q not in data["abstract"]:
            pattern=r"\s+".join(map(re.escape,q.split()))
            matches=list(re.finditer(pattern,data["abstract"]))
            assert len(matches)==1,"Ambiguous source quote"
            t["passage"]=matches[0][0]
            notes.append(dict(pmid=key,id=t["id"],response=paths[-1].name,change="restore source whitespace only"))
    validate(s)
    return s
with patch.object(ev,"request",from_saved):
    ev.main("inventory")
save(D/"inventory-typography.json",notes)
