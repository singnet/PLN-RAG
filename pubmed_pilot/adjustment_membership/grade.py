"""Blind discovery on every expression, passage-validated claim judgments and independent citation checks."""
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from blind import D,P,read,save,digest
sys.path.insert(0,str(P/"sample_size_pilot"))
import evaluator
evaluator.D=D

def chunks(items,n):
    return [items[i:i+n] for i in range(0,len(items),n)]

def review(path):
    label=path.stem
    outfile=D/"reviews"/(label+".json")
    if outfile.exists():return
    p=label.split("-")[0]
    rows=read(path); terms={k:v["term"] for k,v in rows.items()}
    doc=next(json.loads(l) for l in (D/"fresh.jsonl").read_text().splitlines() if json.loads(l)["pmid"]==p)
    inventory=read(D/"inventory.json")[p]
    ids={t["id"] for t in inventory}
    def discovery_valid(r):
        assert isinstance(r["ids"],list) and set(r["ids"]) <= terms.keys()
    disclosure=evaluator.request("discover",label,{"abstract":doc["text"],"expressions":terms},discovery_valid)
    lexical={k for k,t in terms.items() if re.search(r"adjust|covariat|confound|control(?:led|s)for|model(?:include|contain|extend)|includedinmodel",t,re.I)}
    selected=sorted(lexical|set(disclosure["ids"]))
    claims={}
    for n,block in enumerate(chunks(selected,10)):
        def valid(r):
            assert sorted(s["id"] for s in r["rows"])==sorted(block),"one row per requested ID"
            for s in r["rows"]:
                for c in s["claims"]:
                    assert c["status"] in ("supported","unsupported") and c["kind"] in ("member","class","inheritance","unspecified")
                    assert c["key"] and (not re.fullmatch(r"T\d+",c["key"]) or c["key"] in ids)
                    assert c["quotes"] and all(q and q in doc["text"] for q in c["quotes"]),"copy exact source substrings including punctuation/Unicode spacing"
                    assert set(c["flags"]) <= {"broader_owner","refinement","wrong_owner","qualifier_loss","other"}
                    assert c["reason"] and c["owner"] and c["covariate"]
        result=evaluator.request("adjudicate",f"{label}-{n}",dict(abstract=doc["text"],inventory=inventory,
                 score={k:terms[k] for k in block},within_run_context=terms,
                 instruction="Judge the meaning encoded by the expression. Use another within-run statement only for a demonstrated identity or explicit connection. A covariate roster can be a nonassertion. A mention of an adjusted model is not by itself a list of the variables it used. For supported inventory matches use the exact T ID."),valid)
        claims.update({s["id"]:s["claims"] for s in result["rows"]})
    tests={}
    for k,cs in claims.items():
        for j,c in enumerate(cs):
            if c["status"]!="supported":continue
            for fid,f in rows[k]["frames"].items():
                if f["excerpt"] and f["frame"][2]=="fact":
                    tests[f"{k}/{j}/{fid}"]=dict(term=terms[k],frame=f["frame"][:5],owner=c["owner"],covariate=c["covariate"],
                                                  independent_support=c["quotes"],stored_excerpt=f["excerpt"])
    supported=[];reason={}
    for n,block in enumerate(chunks(list(tests),18)):
        def valid_citation(r):
            assert set(r["supported"])<=set(block) and set(r["reasons"])==set(block)
        r=evaluator.request("citation",f"{label}-{n}",{k:tests[k] for k in block},valid_citation)
        supported.extend(r["supported"]);reason.update(r["reasons"])
    save(outfile,dict(all_ids=list(terms),screened_candidates=selected,nonassertions=sorted(set(terms)-set(selected)),
                      claims=claims,supported_links=supported,link_judgments=reason))

def main():
    for name,h in read(D/"seal.json")["hashes"].items():assert digest(D/name)==h
    others=set(read(D/"inventory.json"))
    pending={f"{p}-{a}" for p in others for a in "abc"}
    tasks=[]
    with ThreadPoolExecutor(max_workers=7) as pool:
        deadline=time.monotonic()+3600
        while pending:
            for k in sorted(pending.copy()):
                path=D/"packets"/(k+".json")
                if path.exists():
                    tasks.append(pool.submit(review,path));pending.remove(k)
            if time.monotonic()>deadline:raise TimeoutError(sorted(pending))
            if pending:time.sleep(3)
        for t in as_completed(tasks):t.result()
if __name__=="__main__":main()
