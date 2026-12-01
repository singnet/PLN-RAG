from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import os,re,subprocess
from urllib.parse import urlencode
from shared import *
from shared import _ROLE_REGISTRIES
from core.statement_validation import parse_expression
# Reuse the stateless chat client and generation settings used in the previous pilot.
sys.path.insert(1,str(P/"sample_size_pilot"))
import evaluator as client
client.D=D

def sources():
    return list(map(json.loads,(D/"corpus.jsonl").read_text().splitlines()))

def freeze():
    assert not (D/"freeze.json").exists()
    revision=subprocess.check_output(["git","-C",REPO,"rev-parse","HEAD"],text=True).strip()
    assert not subprocess.check_output(["git","-C",REPO,"status","--porcelain"])
    selected=[s["pmid"] for s in read(D/"selection.json") if s["pmid"]]
    files=[p for p in D.glob("*") if p.is_file()]+[P/"prepare.py",P/"sample_size_pilot/evaluator.py",P/"sample_size_pilot/common.py",P/"adjustment_pilot/generation-config.json"]
    files.extend(REPO/n for n in read(P/"adjustment_pilot/generation-config.json")["generation"]["source_sha256"])
    files.append(REPO/"data/simba_canonical_pln.json")
    reg={}
    for mode in (BASE,EXP):
        entries=[dict(predicate=k[0],arity=k[1],roles=v) for k,v in sorted(_ROLE_REGISTRIES[mode].items())]
        reg[mode]={"entries":entries,"sha256":hashlib.sha256(json.dumps(entries,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
    assert reg[BASE]["sha256"]==read(P/"sample_size_pilot/freeze.json")["registry_sha256"][1]
    save(D/"freeze.json",dict(utc=datetime.now(timezone.utc).isoformat(),revision=revision,pmids=selected,registries=reg,
         model=client.CONFIG,image=read(P/"adjustment_pilot/freeze.json")["image"],
         generation="Card 3 settings except senf_role_registry=pubmed_count_base; new corpus and parser hashes",
         files={str(p.relative_to(ROOT)):sha(p) for p in files}))

def fetch():
    sys.path.insert(0,str(P))
    from prepare import records
    rows=[dict(pmid=s["pmid"],split="reserved",study_group=s["topic"]+"/"+s["place"]) for s in read(D/"selection.json") if s["pmid"]]
    url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?"+urlencode(dict(db="pubmed",retmode="xml",id=",".join(r["pmid"] for r in rows)))
    raw=subprocess.check_output(["curl","-4","-fsS","--max-time","45","--retry","4","--retry-all-errors",url])
    contents=records(rows,raw)
    with (D/"corpus.jsonl").open("x") as f:
        for r in contents:f.write(json.dumps(r,ensure_ascii=False)+"\n")
    (D/"corpus.sha256").write_text(sha(D/"corpus.jsonl")+"  corpus.jsonl\n")

def inventory(src):
    def valid(s):
        assert s["pmid"]==src["pmid"] and s["recruitment"]
        for i,t in enumerate(s["targets"],1):
            assert t["id"]==f"T{i:02}" and all(str(t[k]).strip() for k in ("scope","count","unit","cluster","stage_or_group"))
            q=t["quote"]
            if q and q not in src["text"]:
                matches=list(re.finditer(r"\s+".join(map(re.escape,q.split())),src["text"]))
                assert len(matches)==1,"Quote must be exact or uniquely identical up to whitespace"
                t["quote"]=matches[0][0]
            assert t["quote"] and t["quote"] in src["text"]
    return client.request("inventory",src["pmid"],{"pmid":src["pmid"],"abstract":src["text"]},valid)

def replay():
    run=D/"capture"
    all_bs=dict(batches(run))
    for src in sources():
        p=src["pmid"];frames={};atoms={};details=[];stats=Counter()
        bs=all_bs.get(p)
        if bs is None:
            attempts=list((run/p).glob("*/ingest.json"));bs=read(attempts[0])["batches"] if attempts else []
        for i,b in enumerate(bs,1):
            stats["batches"]+=1
            refs={}
            for j,atom in enumerate(b.get("accepted_atoms",[]),1):
                k=f"{i}.{j}";atoms[k]=atom;refs.setdefault(parse_expression(atom)[1],[]).append(k)
            old=b.get("senf")
            if not old:
                details.append(None);stats["missing"]+=1;continue
            x,y=project(old,b,BASE),project(old,b,EXP)
            assert x==old
            role_only(x,y);details.append(dict(a=x,b=y))
            for j,(f,g) in enumerate(zip(x["frames"],y["frames"]),1):
                ids=refs.get(f["source_atom_id"],[])
                fid=f"F{i}.{j}"
                frames[fid]=dict(predicate=f["predicate_head"],values=values(f,x),atom_ids=ids,a=[r["name"] for r in f["roles"]],
                    b=[r["name"] for r in g["roles"]],polarity=f["polarity"],clause=f["clause_role"],modality=f["modality"],
                    link=link(f,x),frame_id=f["frame_id"])
        save(D/"paired"/f"{p}.json",details)
        save(D/"packets"/f"{p}.json",dict(pmid=p,abstract=src["text"],atoms=atoms,frames=frames,complete=p in all_bs,stats=stats))

def evaluate(src):
    p=src["pmid"];packet=read(D/"packets"/f"{p}.json")
    target=next(s["targets"] for s in read(D/"inventory.json")["studies"] if s["pmid"]==p)
    ids={t["id"] for t in target};fs=packet["frames"]
    eligible={k for k,f in fs.items() if f["predicate"] in COUNT and len(f["values"])==2 and f["clause"]=="fact" and f["polarity"]}
    info=dict(pmid=p,abstract=src["text"],targets=target,atoms=packet["atoms"],eligible=sorted(eligible),
              role_meanings=read(D/"roles.json"),frames={k:{n:v for n,v in f.items() if n!="link"} for k,f in fs.items()})
    def valid(s):
        ts={r["id"]:r for r in s["targets"]}; scored={r["id"]:r for r in s["frames"]}
        assert set(ts)==ids and len(ts)==len(s["targets"]),"return each target exactly once"
        assert eligible<=scored.keys()<=fs.keys() and len(scored)==len(s["frames"]),"return every eligible frame and use existing IDs"
        for k,r in ts.items():
            assert set(r["frames"])<=scored.keys(),"target frame missing from outputs"
            for a in ("a","b"):
                assert type(r[a+"_binding"]) is bool and type(r[a+"_paper"]) is bool
                assert not r[a+"_binding"] or r[a+"_paper"]
                assert not r[a+"_paper"] or r["frames"]
        for k,r in scored.items():
            assert set(r["targets"])=={t for t in ts if k in ts[t]["frames"]},"symmetric target/frame links required: "+k
            for a in ("a","b"):
                for n in ("roles","wrong","unsupported"):assert type(r[a+"_"+n]) is bool
                if fs[k][a]==["Arg0","Arg1"]:assert not r[a+"_roles"] and not r[a+"_wrong"],"positional names have no explicit semantic role assignment"
        assert set(s["upstream_atoms"])<=packet["atoms"].keys()
    s=client.request("binding",p,info,valid)
    outs={r["id"]:fs[r["id"]] for r in s["frames"]}
    def link_valid(l):
        assert sorted(f["id"] for f in l["frames"])==sorted(outs)
        assert all(type(f["supports"]) is bool and (not f["supports"] or outs[f["id"]]["link"]) for f in l["frames"])
    l=client.request("link",p,dict(abstract=src["text"],targets=target,outputs=outs),link_valid) if outs else {"frames":[]}
    return dict(pmid=p,semantic=s,evidence=l)
def main(stage):
    if stage=="freeze":freeze();return
    verify()
    if stage=="fetch":fetch();return
    assert sha(D/"corpus.jsonl")==(D/"corpus.sha256").read_text().split()[0]
    if stage=="inventory":
        assert not (D/"inventory.sha256").exists()
        with ThreadPoolExecutor(max_workers=3) as pool:studies=list(pool.map(inventory,sources()))
        save(D/"inventory.json",dict(studies=studies,utc=datetime.now(timezone.utc).isoformat()))
        (D/"inventory.sha256").write_text(sha(D/"inventory.json")+"  inventory.json\n");return
    assert sha(D/"inventory.json")==(D/"inventory.sha256").read_text().split()[0]
    if stage=="replay":replay()
    elif stage=="score":
        with ThreadPoolExecutor(max_workers=3) as pool:save(D/"scores.json",list(pool.map(evaluate,sources())))
    else:raise ValueError(stage)
if __name__=="__main__":main(sys.argv[1])
