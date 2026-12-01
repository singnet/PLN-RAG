"""Combine primary coverage/provenance and link-blind fidelity, preserving original judgments and tables."""
import csv
from common import *
def main():
    scores=read(D/"independent-fidelity.json")
    joint=read(D/"scores.json")
    rows=[]
    audit={}
    for r in csv.DictReader((D/"per-study.tsv").open(),delimiter="\t"):
        p,rel=r["pmid"],r["relation"];key=p+"/"+rel
        data=read(D/"paired"/f"{p}.packet.json")
        targets={t["id"]:t for t in data["targets"] if t["relation"]==rel}
        s=scores[key]; ts=s["targets"]; fs=s["outputs"]
        for a in ("x","y"):
            for k in ("paper","faithful"):r[a+"_"+k]=sum(t[a+"_"+k] for t in ts)
            r[a+"_specific"]=sum(t[a+"_specific"] for t in ts if targets[t["id"]]["specific"])
            r[a+"_unsupported"]=sum(f[a+"_unsupported"] for f in fs)
        r["new_unsupported"]=sum(f["y_unsupported"] and not f["x_unsupported"] for f in fs)
        r["added_faithful"]=sum(t["y_faithful"] and not t["x_faithful"] for t in ts)
        r["lost_faithful"]=sum(t["x_faithful"] and not t["y_faithful"] for t in ts)
        rows.append(r)
        audit[key]={"targets":[{"source":targets[t["id"]],"fidelity":t} for t in ts],"outputs":[]}
        byid={f["id"]:f for f in joint[key]["frames"]}
        for f in fs:
            frame=data["frames"][f["id"]]
            audit[key]["outputs"].append(dict(frame=frame,atoms=[data["atoms"][i] for i in frame["atom_ids"]],role_and_link=byid[f["id"]],semantic_assessment=f))
    with (D/"separate-per-study.tsv").open("w") as out:
        w=csv.DictWriter(out,rows[0].keys(),delimiter="\t");w.writeheader();w.writerows(rows)
    summary={}
    for rel in ("SampleSize","AdjustedFor"):
        rs=[r for r in rows if r["relation"]==rel]
        summary[rel]={k:sum(int(r[k]) for r in rs) for k in rs[0] if k not in ("pmid","relation")}
        for k in ("eligible","coverage_gains","targets"):
            summary[rel][k+"_papers"]=sum(bool(int(r[k])) for r in rs)
    save(D/"separate-totals.json",summary);save(D/"separate-audit.json",audit)
if __name__=="__main__":main()
