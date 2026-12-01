"""Summarize deduplicated source and extraction claims after blinded review."""
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
from blind import D,read,save,digest


def analyze():
    seal=read(D/"judgment-seal.json")
    for path,h in seal["files"].items():
        assert digest(D/path)==h,path
    key=read(D/"blind-key.json")
    inventory=read(D/"inventory.json")
    changes={}
    output=[]; witnesses=[]; missed=[]; coverage=[]
    for label,arm in key.items():
        p=label.split("-")[0]
        targets={t["id"]:t for t in inventory[p]}
        packet=read(D/"packets"/(label+".json"));review=read(D/"source-reviews"/(label+".json"))
        assert set(review["all_ids"])==packet.keys()
        seen=defaultdict(lambda:defaultdict(set))
        links=set()
        src=(D/"fresh"/arm/p)
        attempt=src/read(src/"complete.json")["attempt"]
        trace=read(attempt/"ingest.json");tape=read(attempt/"generation.json")
        coverage.append(dict(pmid=p,arm=arm,source_batches=[b["text_units"] for b in trace["batches"]],
                      generation_draws=len(tape["calls"]),provider_responses=sum(len(b["responses"]) for b in trace["batches"]),
                      missing_payloads=sum(b["senf"] is None for b in trace["batches"]),expressions=len(packet),
                      raw_statements=sum(len(x["statements"]) for x in tape["calls"]),
                      frame_count=sum(len(e["frames"]) for e in packet.values()),capture_sha256=digest(attempt/"ingest.json")))
        for sid,rec in packet.items():
            edit=changes.get(label,{}).get(sid)
            claims=edit["claims"] if edit is not None else review["claims"].get(sid,[])
            for n,c in enumerate(claims):
                token=c["key"]
                assert c["quotes"] and all(q in docs[p] for q in c["quotes"])
                assert not (c["status"]=="unsupported" and token in targets)
                supported=c["status"]=="supported"
                frame_ids=set(c["evidence_frames"])
                if edit is None:
                    cited=[fid for fid in frame_ids if f"{sid}/{n}/{fid}" in review["supported_links"]]
                else:
                    cited=c.get("cited",[])
                assert set(cited)<=frame_ids and all(rec["frames"][i]["excerpt"] for i in cited)
                if supported and cited:links.add(token)
                for stage,exists in (("raw",rec["raw"]),("accepted",rec["accepted"]),("stored",frame_ids),("emitted",True)):
                    if not exists:continue
                    seen[stage]["all"].add(token)
                    if supported:
                        seen[stage]["supported"].add(token)
                        if token in targets:seen[stage]["targets"].add(token)
                        if c["kind"] in ("class","member"):seen[stage]["owner_and_covariate"].add(token)
                    else:
                        seen[stage]["unsupported"].add(token)
                        for flag in c["flags"]:seen[stage][flag].add(token)
                witnesses.append(dict(pmid=p,arm=arm,id=sid,term=rec["term"],raw=bool(rec["raw"]),
                                      accepted=bool(rec["accepted"]),frames=sorted(frame_ids),cited=cited,**{k:c[k] for k in ("key","owner","covariate","kind","status","flags","quotes","reason")}))
        metrics=dict(pmid=p,arm=arm,targets=len(targets))
        for stage in ("emitted","raw","accepted","stored"):
            for k in ("all","supported","unsupported","owner_and_covariate","targets","refinement","broader_owner","wrong_owner","qualifier_loss","other"):
                metrics[stage+"_"+k]=len(seen[stage][k])
        recovered=seen["stored"]["targets"]
        for k in ("member","class","inherited","unspecified"):
            pool={i for i,t in targets.items() if ("inherited" if t.get("inherited") else t["kind"])==k}
            metrics[k+"_targets"]=len(pool)
            metrics[k+"_recovered"]=len(pool&recovered)
            metrics[k+"_omitted"]=len(pool-recovered)
        metrics["same_frame_supported_targets"]=len(links & recovered)
        metrics["same_frame_supported_claims"]=len(links)
        output.append(metrics)
        missed.extend(dict(pmid=p,arm=arm,**targets[i]) for i in sorted(targets.keys()-recovered))
    for p in inventory:
        studies=[r["source_batches"] for r in coverage if r["pmid"]==p]
        assert len(studies)==3 and studies[0]==studies[1]==studies[2]
    with (D/"per-study.tsv").open("w",newline="") as f:
        writer=csv.DictWriter(f,output[0].keys(),delimiter="\t");writer.writeheader();writer.writerows(output)
    aggs={}
    for arm in ("off","frozen","revised"):
        rows=[r for r in output if r["arm"]==arm]
        aggs[arm]={k:{"distinct_claims":sum(r[k] for r in rows),"papers":sum(bool(r[k]) for r in rows)}
                   for k in output[0] if k not in ("arm","pmid")}
    save(D/"summary.json",aggs);save(D/"claim-witnesses.json",witnesses);save(D/"missed-targets.json",missed);save(D/"draws.json",coverage)
if __name__=="__main__":
    docs={r["pmid"]:r["text"] for r in map(json.loads,(D/"fresh.jsonl").read_text().splitlines())}
    analyze()
