import csv
from collections import Counter
from common import *
def main():
    verify()
    rows=[]; audits={}
    for key,s in read(D/"scores.json").items():
        pmid,rel=key.split("/")
        packet=read(D/"paired"/f"{pmid}.packet.json");fs=packet["frames"]
        targets={t["id"]:t for t in packet["targets"] if t["relation"]==rel}
        ts=s["targets"];out=s["frames"]
        exact=[f for f in out if fs[f["id"]]["predicate"]==rel and len(fs[f["id"]]["values"])==2]
        exact_ids={f["id"] for f in exact}
        row=dict(pmid=pmid,relation=rel,studies=1,complete=int(packet["capture_complete"]),batches=packet["counts"]["batches"],
                 unreadable=packet["counts"].get("unreadable",0),targets=len(ts),accepted_exact_atoms=len(packet["exact_accepted"][rel]),
                 eligible=len(exact),outputs=len(out),specific_targets=sum(t["specific"] for t in targets.values()),
                 alternative_frames=len(out)-len(exact),alternative_only_targets=sum(bool(t["frames"]) and exact_ids.isdisjoint(t["frames"]) for t in ts),
                 missing_targets=sum(not t["frames"] for t in ts),upstream_atoms_without_frame=len(s["upstream"]))
        for a in ("x","y"):
            for k,group in (("roles",exact),("wrong",exact),("unsupported",out),("paper",ts),("faithful",ts)):
                row[a+"_"+k]=sum(v[a+"_"+k] for v in group)
            row[a+"_specific"]=sum(t[a+"_specific"] for t in ts if targets[t["id"]]["specific"])
        def strict(f):
            ids=f["target_ids"]
            return bool(ids) and f["link_paper"] and (f["link_specific"] or not any(targets[i]["specific"] for i in ids))
        row.update(link_correct=sum(strict(f) for f in out),exact_link_correct=sum(strict(f) for f in exact),
                   paper_link_correct=sum(f["link_paper"] for f in out),missing_link=sum(not fs[f["id"]]["valid_link"] for f in out),
                   nonsupporting_link=sum(fs[f["id"]]["valid_link"] and not strict(f) for f in out),
                   coverage_gains=sum(f["y_roles"] and not f["x_roles"] for f in exact),
                   added_faithful=sum(t["y_faithful"] and not t["x_faithful"] for t in ts),
                   lost_faithful=sum(t["x_faithful"] and not t["y_faithful"] for t in ts),
                   new_unsupported=sum(f["y_unsupported"] and not f["x_unsupported"] for f in out),collateral_changes=0)
        rows.append(row)
        audits[key]=dict(targets=[dict(source=targets[t["id"]],judgment=t) for t in ts],
             outputs=[dict(judgment=f,frame=fs[f["id"]],atoms=[packet["atoms"][k] for k in fs[f["id"]]["atom_ids"]]) for f in out],
             upstream=s["upstream"])
    with (D/"per-study.tsv").open("w") as file:
        w=csv.DictWriter(file,rows[0].keys(),delimiter="\t");w.writeheader();w.writerows(rows)
    totals={}
    for rel in ("SampleSize","AdjustedFor"):
        rs=[r for r in rows if r["relation"]==rel]
        totals[rel]={k:sum(r[k] for r in rs) for k in rs[0] if k not in ("relation","pmid")}
        for k in ("targets","eligible","coverage_gains"):
            totals[rel][k+"_papers"]=sum(bool(r[k]) for r in rs)
    save(D/"totals.json",totals);save(D/"judgment-audit.json",audits)
if __name__=="__main__":main()
