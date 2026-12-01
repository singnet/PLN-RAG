"""Blinded, per-study symbolic and citation judgments on complete persisted frames."""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(__file__).resolve().parent
P = D.parent
sys.path.insert(0, str(P / "sample_size_pilot"))
import evaluator
evaluator.D = D


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def packet(root):
    attempt = root / read(root / "complete.json")["attempt"]
    trace = read(attempt / "ingest.json")
    assert trace["complete"]
    semantic, links = {}, {}
    for i, batch in enumerate(trace["batches"], 1):
        senf = batch["senf"]
        if not senf:
            continue
        entities = {e["entity_id"]: e["canonical_symbol"] for e in senf["entities"]}
        units = {u["source_unit_id"]:u for u in senf["source_units"]}
        for j, frame in enumerate(senf["frames"], 1):
            fid = f"F{i}.{j}"
            roles = []
            for r in frame["roles"]:
                f = r["filler"]
                value = entities[f["entity_id"]] if f["type"] == "entity_ref" else next(
                    f[k] for k in ("value","canonical_symbol","frame_id") if k in f)
                roles.append([r["name"], value])
            semantic[fid] = [frame["predicate_head"], roles, frame["clause_role"], frame["polarity"], frame["modality"], frame["source_atom_id"]]
            span = frame["clause_span"]
            links[fid] = None
            if span:
                unit = units[frame["context"]["source_unit_id"]]
                assert span == unit["char_span"]
                assert frame["source_text"][span["start"]:span["end"]] == unit["text"]
                links[fid] = unit["text"]
    return semantic, links


def judge(args):
    target, arm, label = args
    pmid = target["pmid"]
    frames, links = packet(D / "fresh" / arm / pmid)
    key = pmid + "-" + label
    flags = ["correct", "generic", "wrong", "other"]
    def valid(s):
        ids = [i for k in flags for i in s[k]]
        assert len(set(ids)) == len(ids) and set(ids) <= frames.keys()
        assert s["reason"] and all(isinstance(s[k],list) for k in flags)
    source = {k:v for k,v in target.items() if k != "text_sha256"}
    data = dict(reference=source, schema=["predicate","role and filler","clause","positive polarity","modality","source atom ID"], frames=frames)
    sem = evaluator.request("binding", key, data, valid)
    ids = [i for k in flags for i in sem[k]]
    def cited(result):
        rows = result["judgments"]
        assert sorted(ids) == sorted(j["id"] for j in rows)
        assert all(type(j["support"]) is bool and (not j["support"] or links[j["id"]]) for j in rows)
    judgments = evaluator.request("citation", key, dict(reference=source, excerpts={i:links[i] for i in ids}), cited) if ids else {"judgments":[]}
    return dict(pmid=pmid, arm=arm, label=label, scope=target["scope"], semantic=sem, links=judgments["judgments"],
                witnesses={i:dict(frame=frames[i], excerpt=links[i]) for i in ids})


if __name__ == "__main__":
    for name, digest in read(D / "seal.json")["hashes"].items():
        assert sha(D / name) == digest
    jobs = []
    for t in read(D / "inventory.json"):
        flip = int(hashlib.sha256(("scope-blind/" + t["pmid"]).encode()).hexdigest(), 16) % 2
        for i, arm in enumerate(("baseline","candidate")):
            jobs.append((t, arm, "xy"[i ^ flip]))
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = list(pool.map(judge, jobs))
    evaluator.save(D / "judgments.json", result)
