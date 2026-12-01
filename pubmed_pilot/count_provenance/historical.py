from collections import Counter
from shared import *
from shared import _ROLE_REGISTRIES
from unittest.mock import patch

def main():
    roots=[(P/"runs/kimi-k3-dev","baseline"),(P/"runs/batching-kimi/units-4","baseline"),
           (P/"runs/batching-kimi/units-8","baseline"),(P/"runs/adjustment-heldout","baseline"),
           (P/"sample_size_pilot/capture","historical_adjustment")]
    records=[];counts=Counter();summary={}
    for root,mode in roots:
        for pmid,bs in batches(root):
            for i,b in enumerate(bs,1):
                old=b.get("senf")
                if old is None:
                    counts["missing_saved_batches"]+=1
                    continue
                new=project(old,b,mode)
                assert normalized_provenance(old)==normalized_provenance(new),(pmid,i)
                counts["verified_batches"]+=1;counts["verified_frames"]+=len(old["frames"])
                x,y=project(old,b,BASE),project(old,b,EXP)
                role_only(x,y)
                for j,(f,g,h) in enumerate(zip(old["frames"],new["frames"],y["frames"]),1):
                    before,after=link(f,old),link(g,new)
                    if before!=after: counts["link_changes"]+=1
                    if root in (roots[-2][0],roots[-1][0]) and f["predicate_head"] in [*COUNT,"AdjustedFor","AdjustedOddsRatio"]:
                        records.append(dict(run=root.name,pmid=pmid,frame=f"F{i}.{j}",predicate=f["predicate_head"],
                           roles_x=[r["name"] for r in x["frames"][j-1]["roles"]],roles_y=[r["name"] for r in h["roles"]],
                           values=values(g,new),before=before,after=after))
    audit=read(P/"sample_size_pilot/union-audit.json")
    for rel in ("SampleSize","AdjustedFor"):
        out=[]
        for key,case in audit.items():
            pmid,family=key.split("/")
            if family!=rel:continue
            for row in case["outputs"]:
                frm=row["role_and_link"]["id"]
                obs=next(r for r in records if r["run"]=="capture" and r["frame"]==frm and r["pmid"]==pmid)
                # Re-use credited sentences when unchanged. Check changed sentences against archived source targets.
                prior=row["role_and_link"]
                correct=prior["link_specific"] if obs["before"]==obs["after"] else None
                if correct is None:
                    targets=[t["source"]["passage"] for t in case["targets"] if frm in t["fidelity"]["frames"]]
                    correct=bool(obs["after"] and any(q in obs["after"] or obs["after"] in q for q in targets))
                    if obs["predicate"]=="AdjustedOddsRatio":
                        # Same AOR results sentence as five independently credited frames.
                        correct=any(r["frame"]["link"]==obs["after"] and r["role_and_link"]["link_specific"] for r in case["outputs"])
                out.append(dict(pmid=pmid,frame=frm,old_correct=prior["link_specific"],new_correct=correct,**{"before":obs["before"],"after":obs["after"]}))
        summary[rel]=out
    card3=[r for r in records if r["run"]=="adjustment-heldout" and r["pmid"]=="40209209" and r["predicate"]=="AdjustedFor"]
    gold=next(s for s in read(P/"adjustment_pilot/inventory.json")["studies"] if s["pmid"]=="40209209")["targets"][0]["passage"]
    assert len(card3)==4 and all(r["after"]==gold for r in card3)
    checks={(r["pmid"],r["predicate"],tuple(r["values"])):r for r in records if r["run"]=="capture"}
    for head,n in (("EligibleCount","4680"),("IncludedCount","4654")):
        r=checks["36600934",head,("present_study",n)];assert r["roles_y"]==["RecruitmentScope",head] and f"{int(n):,}" in r["after"]
    for group,n in (("patient_with_depressive_symptom",695),("control_without_psychiatric_diagnosis",410)):
        r=checks["32106087","GroupSize",(group,f"(PointMass {n})")];assert r["roles_y"]==["CountedGroup","GroupSize"] and str(n) in r["after"]
    save(D/"historical-replay.json",dict(counts=counts,scored=summary,records=records,card3_support_before_after=[0,4]))
    print(counts,{k:(sum(r["old_correct"] for r in rs),sum(r["new_correct"] for r in rs),len(rs)) for k,rs in summary.items()})
if __name__=="__main__":
    inherited={**_ROLE_REGISTRIES["baseline"],("AdjustedFor",2):("AnalysisSource","Covariate")}
    with patch.dict(_ROLE_REGISTRIES,{"historical_adjustment":inherited}):
        main()
