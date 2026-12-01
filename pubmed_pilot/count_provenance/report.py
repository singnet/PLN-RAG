"""Report frame-level role and citation outcomes separately from distinct source-count bindings."""
from collections import Counter
from shared import *

def write_tsv(path,rows):
    with path.open("w") as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),delimiter="\t");w.writeheader();w.writerows(rows)

def summarize():
    freeze=verify()
    assert sha(D/"inventory.json")== (D/"inventory.sha256").read_text().split()[0]
    inventory={r["pmid"]:r for r in read(D/"inventory.json")["studies"]}
    scores={s["pmid"]:s for s in read(D/"scores.json")}
    assert sorted(scores)==sorted(inventory)==sorted(freeze["pmids"])
    by_study=[];by_signature=[];audit={};totals=Counter()
    for pmid in freeze["pmids"]:
        packet=read(D/"packets"/f"{pmid}.json");s=scores[pmid]["semantic"]
        inv={t["id"]:t for t in inventory[pmid]["targets"]}
        citations={r["id"]:r for r in scores[pmid]["evidence"]["frames"]}
        selected={r["id"]:r for r in s["frames"]}
        assert sorted(citations)==sorted(selected)
        matched={t["id"]:t for t in s["targets"]}
        assert sorted(matched)==sorted(inv)
        stats=Counter();sig_stats={};out=[]
        observed={packet["frames"][fid]["predicate"]+"/"+str(len(packet["frames"][fid]["values"])) for fid in selected}
        sigs=sorted(observed|{head+"/2" for head in COUNT})
        for sig in sigs:
            ct=Counter()
            ids=set()
            for fid,j in selected.items():
                f=packet["frames"][fid]
                if sig!=f["predicate"]+"/"+str(len(f["values"])):continue
                ids.add(fid);ct["output_frames"]+=1
                ct["linked_correct"]+=citations[fid]["supports"];ct["missing_link"]+=not f["link"]
                ct["wrong_link"]+=bool(f["link"]) and not citations[fid]["supports"]
                in_scope=f["predicate"] in COUNT and len(f["values"])==2 and f["clause"]=="fact" and f["polarity"]
                if in_scope:
                    ct["eligible_frames"]+=1
                    ct["new_mapping_frames"]+=f["predicate"] in SIGS
                    ct["correct_roles_a"]+=j["a_roles"];ct["correct_roles_b"]+=j["b_roles"]
                    ct["wrong_roles_a"]+=j["a_wrong"];ct["wrong_roles_b"]+=j["b_wrong"]
                for arm in ("a","b"):ct["unsupported_"+arm]+=j[arm+"_unsupported"]
                out.append(dict(id=fid,frame=f,atoms=[packet["atoms"][k] for k in f["atom_ids"]],binding=j,evidence=citations[fid]))
            stats.update(ct)
            implicated=[t for t in matched.values() if ids.intersection(t["frames"])]
            sig_stats[sig]=ct
            by_signature.append(dict(pmid=pmid,signature=sig,**{k:ct[k] for k in FRAME_COLS},distinct_targets=len(implicated),
                  targets_bound_a=sum(t["a_binding"] for t in implicated),targets_bound_b=sum(t["b_binding"] for t in implicated)))
        stats["targets"]=len(inv)
        for t in matched.values():
            for a in ("a","b"):
                stats["binding_"+a]+=t[a+"_binding"];stats["paper_"+a]+=t[a+"_paper"]
            stats["missing_targets"]+=not t["frames"]
            stats["gain_binding"]+=t["b_binding"] and not t["a_binding"]
            stats["lost_binding"]+=t["a_binding"] and not t["b_binding"]
        stats.update(complete=int(packet["complete"]),batches=packet["stats"].get("batches",0),
                     missing_batches=packet["stats"].get("missing",0),all_frames=len(packet["frames"]))
        totals.update(stats)
        by_study.append(dict(pmid=pmid,**{k:stats[k] for k in STUDY_COLS}))
        audit[pmid]=dict(targets=[dict(source=inv[k],judgment=j) for k,j in matched.items()],outputs=out,
                         upstream_atoms=s["upstream_atoms"])
    write_tsv(D/"study.tsv",by_study);write_tsv(D/"signature-study.tsv",by_signature)
    save(D/"audit.json",audit);save(D/"totals.json",{k:totals[k] for k in STUDY_COLS})
FRAME_COLS=("eligible_frames","new_mapping_frames","correct_roles_a","correct_roles_b","wrong_roles_a","wrong_roles_b",
            "output_frames","linked_correct","missing_link","wrong_link","unsupported_a","unsupported_b")
STUDY_COLS=("complete","batches","missing_batches","all_frames","targets","binding_a","binding_b","paper_a","paper_b",
            "missing_targets","gain_binding","lost_binding",*FRAME_COLS)
if __name__=="__main__":summarize()
