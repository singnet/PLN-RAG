"""Isolated OpenRouter chat requests. Only the frozen prompt and named data enter each request."""
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

from heldout_replay import HERE, PILOT, read, save, sha

CONFIG = {"model":"moonshotai/kimi-k3","temperature":0,"max_tokens":10000,
          "response_format":{"type":"json_object"},"stream":False}
URL = "https://openrouter.ai/api/v1/chat/completions"


def evaluate(stage, label, data):
    messages = [{"role":"system","content":(HERE/f"{stage}-prompt.txt").read_text()},
                {"role":"user","content":json.dumps(data,ensure_ascii=False)}]
    body = json.dumps({**CONFIG,"messages":messages}).encode()
    archive = HERE/"evaluator-records"
    archive.mkdir(exist_ok=True)
    response_path = archive/f"{label}.json"
    if not response_path.exists():
        req = Request(URL, data=body,headers={"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"],
                                               "Content-Type":"application/json"})
        with urlopen(req,timeout=400) as response:
            reply = json.load(response)
        save(response_path,reply)
    reply = read(response_path)
    if reply["choices"][0]["finish_reason"] != "stop":
        raise ValueError(f"Incomplete evaluator response {label}")
    return json.loads(reply["choices"][0]["message"]["content"])


def main(stage):
    freeze = read(HERE/"freeze.json")
    if any(sha(PILOT.parent/k)!=v for k,v in freeze["sha256"].items()):
        raise ValueError("Freeze mismatch")
    if stage=="inventory":
        if (HERE/"inventory.sha256").exists():
            raise ValueError("Inventory already sealed")
        with (PILOT/"expansion-split.tsv").open() as f:
            ids = {r["pmid"] for r in csv.DictReader(f,delimiter="\t") if r["split"]=="reserved"}
        rows = [r for r in map(json.loads,(PILOT/"corpus.jsonl").read_text().splitlines()) if r["pmid"] in ids]
        if len(rows)!=len(ids) or len(ids)!=8 or any(r["split"]!="reserved" for r in rows):
            raise ValueError("Reserved split mismatch")
        texts = {r["pmid"]:r["text"] for r in rows}
        result = evaluate(stage,stage,[{"pmid":k,"text":v} for k,v in texts.items()])
        if sorted(s["pmid"] for s in result["studies"])!=sorted(ids):
            raise ValueError("Incomplete source inventory")
        for s in result["studies"]:
            for j,t in enumerate(s["targets"],1):
                if (t["id"]!=f'{s["pmid"]}-T{j:02d}' or not t["passage"] or t["passage"] not in texts[s["pmid"]]
                    or not all(t[k] for k in ("analysis","assertion_status","scope")) or
                    not {"covariate","joint_list_id"}<=t.keys()):
                    raise ValueError("Invalid source inventory reference "+t["id"])
        result["sealed_utc"]=datetime.now(timezone.utc).isoformat()
        save(HERE/"inventory.json",result)
        (HERE/"inventory.sha256").write_text(sha(HERE/"inventory.json")+"  inventory.json\n")
    elif stage=="scoring":
        if sha(HERE/"inventory.json")!=(HERE/"inventory.sha256").read_text().split()[0]:
            raise ValueError("Inventory changed")
        summary = read(HERE/"paired-summary.json")
        def score(pmid):
            path = HERE/"paired"/f"{pmid}.packet.json"
            if sha(path)!=summary["studies"][pmid]["packet_sha256"]:
                raise ValueError("Packet checksum mismatch")
            return pmid,evaluate(stage,"score-"+pmid,read(path))
        with ThreadPoolExecutor(max_workers=3) as pool:
            save(HERE/"scoring.json",dict(pool.map(score,summary["studies"])))
    else:
        raise ValueError(stage)


if __name__=="__main__":
    import sys
    main(sys.argv[1])
