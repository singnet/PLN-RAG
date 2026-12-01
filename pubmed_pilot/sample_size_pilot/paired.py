from collections import Counter
from common import *
from development import check_delta
from core.statement_validation import parse_expression

def exact(node,rel):
    return isinstance(node,list) and ((len(node)==3 and node[0]==rel) or any(exact(v,rel) for v in node))

def run():
    verify()
    assert sha(D/"inventory.json")== (D/"inventory.sha256").read_text().split()[0]
    assert sha(D/"corpus.jsonl")== (D/"corpus.sha256").read_text().split()[0]
    inv={s["pmid"]:s for s in read(D/"inventory.json")["studies"]}
    a,b=models()
    (D/"paired").mkdir(exist_ok=True)
    for src in map(json.loads,(D/"corpus.jsonl").read_text().splitlines()):
        p=src["pmid"]
        root=D/"capture"/p
        good=(root/"complete.json").exists()
        paths=list(root.glob("*/ingest.json"))
        if len(paths)>1:raise ValueError("Multiple capture attempts "+p)
        if good and paths[0].parent.name!=read(root/"complete.json")["attempt"]:raise ValueError(p)
        tr=read(paths[0]) if paths else {"batches":[]}
        if paths and (tr["text_sha256"]!=src["text_sha256"] or tr["pmid"]!=p):raise ValueError(p)
        pairs=[]; frames={}; atoms={}; counts=Counter(); unresolved=[]
        for i,bat in enumerate(tr["batches"],1):
            old=bat.get("senf")
            counts["batches"]+=1
            if not old:counts["unreadable"]+=1
            by_id={}
            for j,atom in enumerate(bat.get("accepted_atoms",[]),1):
                aid=f"{i}.{j}"
                atoms[aid]=atom
                by_id.setdefault(parse_expression(atom)[1],[]).append(aid)
            if not old:
                pairs.append(None)
                continue
            args=old["sentence_id"]," ".join(bat["text_units"]),old["source_atoms"]
            assert all(v in {" ".join(z.split()) for z in bat["accepted_atoms"]} for v in args[2])
            x,y=extract(a,*args),extract(b,*args)
            if x!=old:raise ValueError("Failed to reproduce arm X "+p)
            counts["role_changes"]+=check_delta(x,y); counts["total_frames"]+=len(x["frames"])
            pairs.append({"x":x,"y":y})
            units={u['source_unit_id']:u for u in x["source_units"]}
            entities={e["entity_id"]:e["canonical_symbol"] for e in x["entities"]}
            for j,(f,g) in enumerate(zip(x["frames"],y["frames"],strict=True),1):
                fid=f"F{i}.{j}"
                bound=[]
                for r in f["roles"]:
                    v=r["filler"];bound.append(entities.get(v.get("entity_id"),v.get("canonical_symbol",v.get("value",v))))
                u=units.get(f["context"]["source_unit_id"])
                span=f["clause_span"]
                link=f["source_text"][span["start"]:span["end"]] if span else None
                valid=bool(u and link and u["text"]==link and u["char_span"]==span and link in src["text"])
                frames[fid]=dict(atom_ids=by_id.get(f["source_atom_id"],[]),predicate=f["predicate_head"],values=bound,
                       x=[r["name"] for r in f["roles"]],y=[r["name"] for r in g["roles"]],clause=f["clause_role"],
                       polarity=f["polarity"],modality=f["modality"],source_unit=f["context"]["source_unit_id"],
                       link=link,valid_link=valid,frame_id=f["frame_id"])
        save(D/"paired"/f"{p}.json",pairs)
        save(D/"paired"/f"{p}.packet.json",dict(pmid=p,source=src["text"],targets=inv[p]["targets"],atoms=atoms,frames=frames,
             capture_complete=good,counts=counts,exact_accepted={rel:[k for k,v in atoms.items() if exact(parse_expression(v)[2],rel)]
             for rel in ("SampleSize","AdjustedFor")}))
if __name__=="__main__":run()
