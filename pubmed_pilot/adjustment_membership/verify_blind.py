"""Source-only independent audit of the anonymous deduplicated ledger before unmasking."""
from concurrent.futures import ThreadPoolExecutor
import sys
import json
from blind import D,P,read,save
from review_source import annotations,source
sys.path.insert(0,str(P/"sample_size_pilot"))
import evaluator
evaluator.D=D

def check(p):
    terms=read(D/"terms"/(p+".json"))
    out=D/"qc"/(p+".json")
    if out.exists():return
    data={k:dict(expression=t, assessments=[{q:c[q] for q in ("owner","covariate","status","flags","quotes")}
              for c in annotations[p].get(k,[])]) for k,t in terms.items()}
    def valid(r):
        for item in r["issues"]:
            assert str(item["index"]) in terms and item["reason"] and item["quote"] and item["quote"] in source[p]
    result=evaluator.request("verify",p,dict(abstract=source[p],records=data),valid)
    save(out,result)
if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(check,sys.argv[1:]))
