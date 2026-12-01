"""Pool duplicate expressions within a capture without revealing configuration labels to graders."""
import hashlib
import json
from pathlib import Path
import secrets
import sys
import time

D = Path(__file__).resolve().parent
P = D.parent
sys.path[:0] = [str(P / "scope_followup"),str(P.parent/"PLN-RAG-scope")]
from score import packet, read
from core.statement_validation import parse_expression,render_expression

def save(path, value):
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
    tmp.replace(path)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def build(root):
    attempt=root/read(root/"complete.json")["attempt"]
    trace=read(attempt/"ingest.json")
    tape=read(attempt/"generation.json")
    assert trace["complete"]
    frames,links=packet(root)
    items={}
    for i,b in enumerate(trace["batches"],1):
        refs={}
        for k,f in frames.items():
            if k.startswith(f"F{i}."):
                refs.setdefault(f[5],[]).append(k)
        for stage,atoms in (("raw",[s for c in tape["calls"][b["generation_start"]:b["generation_stop"]] for s in c["statements"]]),("accepted",b["accepted_atoms"])):
            for atom in atoms:
                try:
                    expr=parse_expression(atom)
                    name,body=expr[1],render_expression(expr[2])
                except (ValueError,IndexError,TypeError):
                    name,body=None,atom
                entry=items.setdefault(body,{"raw":[],"accepted":[],"frames":{}})
                entry[stage].append([i,atom])
                if stage=="accepted":
                    for fid in refs.get(name,[]):
                        entry["frames"][fid]=dict(frame=frames[fid],excerpt=links[fid])
    assert {k for x in items.values() for k in x["frames"]}==set(frames)
    return {f"S{i:03}":dict(term=k,**items[k]) for i,k in enumerate(sorted(items),1)}

def main():
    keypath=D/"blind-key.json"
    if not keypath.exists():
        keys={}
        for p in read(D/"inventory.json"):
            arms=["off","frozen","revised"]
            secrets.SystemRandom().shuffle(arms)
            keys.update({p+"-"+label:arm for label,arm in zip("abc",arms)})
        save(keypath,keys)
    keys=read(keypath)
    pending=set(keys)
    deadline=time.monotonic()+3600
    while pending:
        if time.monotonic()>deadline: raise TimeoutError(sorted(pending))
        for label in sorted(pending.copy()):
            dest=D/"packets"/(label+".json")
            if dest.exists():pending.remove(label);continue
            p=label.split("-")[0]
            root=D/"fresh"/keys[label]/p
            if (root/"complete.json").exists():
                save(dest,build(root))
                pending.remove(label)
        if pending:time.sleep(4)
if __name__=="__main__":main()
