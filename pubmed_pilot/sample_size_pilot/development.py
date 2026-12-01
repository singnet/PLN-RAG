import csv
from collections import defaultdict,Counter
from copy import deepcopy
from common import *

def check_delta(x,y):
    expected=deepcopy(x)
    changes=0
    for f in expected["frames"]:
        if f["predicate_head"]=="SampleSize" and len(f["roles"])==2:
            for i,r in enumerate(f["roles"]):
                if (r["name"],r["position"])!=(f"Arg{i}",i):raise ValueError("Unexpected baseline role")
                r["name"]=read(D/"proposal.json")["roles"][i]
            changes+=1
    if expected!=y: raise ValueError("Collateral change in full payload")
    return changes

def main():
    with (PILOT/"expansion-split.tsv").open() as f:
        dev={r['pmid']:r['study_group'] for r in csv.DictReader(f,delimiter='\t') if r['split']=='development'}
    a,b=models()
    counter=Counter()
    evidence=defaultdict(list)
    for pmid,group in dev.items():
        d=PILOT/"runs/kimi-k3-dev"/pmid
        ingest=read(d/read(d/"complete.json")["attempt"]/"ingest.json")
        for i,batch in enumerate(ingest["batches"],1):
            old=batch["senf"]
            if old is None:
                counter["missing_batches"]+=1
                continue
            args=old["sentence_id"]," ".join(batch["text_units"]),old["source_atoms"]
            x,y=extract(a,*args),extract(b,*args)
            counter["named"]+=check_delta(x,y)
            counter["frames"]+=len(x["frames"])
            for f in x["frames"]:
                sig=(f["predicate_head"],len(f["roles"]))
                if sig in a._roles:continue
                atom=next(z for z in batch["accepted_atoms"] if z.split()[1]==f["source_atom_id"])
                evidence[sig].append(dict(pmid=pmid,group=group,batch=i,frame=f["frame_id"],atom=atom,
                                         passage=args[1],clause=f["clause_role"]))
    ranked=sorted(evidence,key=lambda k:(-len({r["group"] for r in evidence[k]}),-len(evidence[k]),k))
    save(D/"candidate-ranking.json",[dict(signature=f"{p}/{n}",studies=len(set(r["group"] for r in evidence[p,n])),
         frames=len(evidence[p,n]),by_pmid=dict(Counter(r["pmid"] for r in evidence[p,n])),example=evidence[p,n][0]["atom"]) for p,n in ranked])
    save(D/"development-evidence.json",evidence["SampleSize",2])
    tests=[]
    for text,atom,want in [
            ("The interview sample comprised 40 respondents.","(SampleSize interview 40)",1),
            ("Forty respondents completed the interview.","(SampleSize interview 40)",1),
            ("Forty respondents completed screening.","(SampleSize screening 40)",1),
            ("Forty percent responded to the interview.","(ResponseRate interview 40_percent)",0),
            ("The interview recorded age in 40 people.","(SampleSize interview people 40)",0)]:
        args=("s",text,[f"(: fact {atom} (STV 1 1))"])
        x,y=extract(a,*args),extract(b,*args)
        assert check_delta(x,y)==want
        bindings={r["name"]:r["filler"] for r in y["frames"][0]["roles"]}
        resolved={r:next((e["canonical_symbol"] for e in y["entities"] if e["entity_id"]==v.get("entity_id")),v.get("value")) for r,v in bindings.items()}
        tests.append(dict(text=text,atom=atom,bindings=resolved))
    assert tests[0]["bindings"]==tests[1]["bindings"]=={"SampleScope":"interview","ReportedSize":"40"}
    assert tests[2]["bindings"]["SampleScope"]=="screening"
    save(D/"dev-check.json",dict(counts=counter,paired_controls=tests))
if __name__=="__main__":main()
