"""Run identical PLN joins after decoding ordered or explicitly named count roles."""
import re
from decimal import Decimal
from itertools import permutations
from shared import *
from shared import _ROLE_REGISTRIES
from core.statement_validation import parse_expression,render_expression
from pettachainer.pettachainer import PeTTaChainer

RULE="(: source_join (Implication (Premises (FromPaper $f $p) (CountObservation $f $k $g $n)) (Conclusions (PaperCount $p $k $g $n))) (STV 1 1))"
STAGES=dict(EligibleCount="eligible",IncludedCount="included",GroupSize="group_size",SampleSize="sample_size",
            SampleSizeDist="sample_size",ParticipantCount="participants",SelectedParticipantCount="selected")

def decode(head,f,arm,atom):
    x=parse_expression(atom)
    if not isinstance(x[2],list) or x[2][0]!=head or len(x[2])!=3:return None
    names=_ROLE_REGISTRIES[BASE if arm=="a" else EXP].get((head,2),("Arg0","Arg1"))
    slots=dict(zip(f[arm],f["values"]))
    if not all(k in slots for k in names):return None
    group,quantity=[slots[k] for k in names]
    v=x[2][2]
    if [group,quantity] != [x[2][1],render_expression(v) if isinstance(v,list) else v]:return None
    if isinstance(v,list):
        if len(v)!=2 or v[0]!="PointMass":return None
        v=v[1]
    if not re.fullmatch(r"\d+(?:\.0+)?",v) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",group):return None
    return STAGES[head],group,str(int(Decimal(v))),render_expression(x[3])

def experiment(p,fs,atoms):
    results={}
    for arm in ("a","b"):
        premises=[];facts=set();skips=[]
        for fid,f in fs.items():
            head=f["predicate"]
            if head not in STAGES or f["clause"]!="fact" or not f["polarity"] or f["modality"]:continue
            refs=f["atom_ids"]
            term=decode(head,f,arm,atoms[refs[0]]) if len(refs)==1 else None
            if term is None:
                skips.append(fid);continue
            stage,g,n,tv=term
            key="e_"+fid.replace(".","_");paper="pmid_"+p
            facts.add((paper,stage,g,n))
            premises.append(dict(frame=fid,accepted=atoms[refs[0]],source=f"(: src_{key} (FromPaper {key} {paper}) (STV 1 1))",
                                 observation=f"(: obs_{key} (CountObservation {key} {stage} {g} {n}) {tv})"))
        chainer=PeTTaChainer()
        for fact in premises:
            for k in ("source","observation"):chainer.add_atom(fact[k])
        chainer.add_atom(RULE)
        negatives=set()
        for paper,k,g,n in facts:
            negatives.update([("other_paper",k,g,n),(paper,"other_stage",g,n),(paper,k,"other_group",n)])
            if k in ("included","eligible"):negatives.add((paper,"included" if k=="eligible" else "eligible",g,n))
        for left,right in permutations(facts,2):
            negatives.add((*left[:3],right[-1]))
        proofs=[]
        for q in sorted(facts|negatives):
            qry="(: $proof (PaperCount "+" ".join(q)+") $tv)"
            got=list(chainer.query(qry,timeout_sec=10) or [])
            if bool(got)!=(q in facts):raise ValueError((p,q,got))
            proofs.append(dict(query=qry,expected=q in facts,traces=[str(v) for v in got]))
        results[arm]=dict(premises=premises,skipped=skips,queries=proofs,positive=len(facts),negative=len(negatives-facts))
    return results

def main():
    verify()
    assert (D/"scores.json").exists()
    out={"rule":RULE,"fresh":{},"development":{}}
    for path in sorted((D/"packets").glob("*.json")):
        s=read(path);out["fresh"][s["pmid"]]=experiment(s["pmid"],s["frames"],s["atoms"])
    for p,bs in batches(P/"sample_size_pilot/capture"):
        if p not in ("36600934","32106087"):continue
        fs={};atoms={}
        for i,b in enumerate(bs,1):
            if not b["senf"]:continue
            x,y=[project(b["senf"],b,m) for m in (BASE,EXP)]
            for j,(f,h) in enumerate(zip(x["frames"],y["frames"]),1):
                if f["predicate_head"] not in ("EligibleCount","IncludedCount","GroupSize"):continue
                fid=f"F{i}.{j}";atom,=[a for a in b["accepted_atoms"] if parse_expression(a)[1]==f["source_atom_id"]]
                fs[fid]=dict(predicate=f["predicate_head"],values=values(f,x),a=[r["name"] for r in f["roles"]],
                         b=[r["name"] for r in h["roles"]],atom_ids=[fid],polarity=f["polarity"],clause=f["clause_role"],modality=f["modality"])
                atoms[fid]=atom
        out["development"][p]=experiment(p,fs,atoms)
    save(D/"matched-pln.json",out)
if __name__=="__main__":main()
