"""Seal all source judgments before the run-to-configuration key is decoded."""
from datetime import datetime,timezone
import json
from blind import D,read,save,digest,parse_expression
from review_source import annotations,source
from review_links import licensed
assert not (D/"judgment-seal.json").exists()
labels=sorted((D/"packets").glob("*.json"))
assert len(labels)==18
files=[]
for path in labels:
    p=path.stem.split("-")[0]
    rows=read(path)
    terms=read(D/"terms"/(p+".json"))
    inverse={t:k for k,t in terms.items()}
    links=read(D/"link-index"/(p+".json"))
    claims={};supports=[];link_decisions={}
    for sid,r in rows.items():
        term=r["term"]
        expression=parse_expression(term)
        negative=expression[0]=="Not" and isinstance(expression[1],list)
        head=expression[1][0] if negative else expression[0]
        cs=[]
        for entry in annotations[p].get(inverse[term],[]):
            c=entry.copy()
            assert c["quotes"] and all(quote in source[p] for quote in c["quotes"])
            fids=[fid for fid,f in r["frames"].items() if f["frame"][0]==head and f["frame"][2]=="fact" and not f["frame"][4]]
            c["evidence_frames"]=fids
            cs.append(c)
            if c["status"]=="supported":
                for fid in fids:
                    excerpt=r["frames"][fid]["excerpt"]
                    good=any(excerpt==links[number] and c["key"] in keys for number,keys in licensed.get(p,{}).items())
                    pair=f"{sid}/{len(cs)-1}/{fid}"
                    link_decisions[pair]=bool(good)
                    if good:supports.append(pair)
        claims[sid]=cs
    rev=D/"source-reviews"/path.name
    save(rev,dict(all_ids=list(rows),claims=claims,nonassertions=[sid for sid,cs in claims.items() if not cs],
                  supported_links=supports,link_judgments=link_decisions,method="Codex, condition-blind comparison of expressions against independent source passages"))
    files.extend([path,rev])
files += list((D/"qc").glob("*.json")) + [D/"qc-resolution.md"]
files+=list((D/"terms").glob("*.json"))+list((D/"link-index").glob("*.json"))
files += [D/n for n in ("review_source.py","review_links.py","seal.json","finish_blind.py","account.py")]
save(D/"judgment-seal.json",dict(utc=datetime.now(timezone.utc).isoformat(),files={str(f.relative_to(D)):digest(f) for f in files}))
