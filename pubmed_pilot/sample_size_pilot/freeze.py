import subprocess
from datetime import datetime,timezone
from common import *
from evaluator import CONFIG,URL
f=D/"freeze.json"
if f.exists():raise ValueError("Already frozen")
c3=read(PILOT/"adjustment_pilot/freeze.json")
assert subprocess.check_output(["git","-C",REPO,"rev-parse","HEAD"],text=True).strip()==c3["commit"]
assert not subprocess.check_output(["git","-C",REPO,"status","--porcelain"])
cfg=PILOT/"adjustment_pilot/generation-config.json"
runtime=read(cfg)["generation"]
for n,v in runtime["source_sha256"].items():assert sha(REPO/n)==v
a,b=registries()
assert registry_id(a)==c3["registry_B"]["sha256"]
assert {k for k in b if a.get(k)!=b[k]}=={("SampleSize",2)}
proposal=read(D/"proposal.json")
save(D/"patch.json",{k:proposal[k] for k in ("predicate","arity","roles","definitions","limits")})
files=[p for p in D.iterdir() if p.is_file()]+[cfg,PILOT/"adjustment_pilot/llm-proposal.json",PILOT/"expansion-split.tsv",PILOT/"manifest.tsv",PILOT/"prepare.py",PILOT/"adjustment_pilot/freeze.json"]
for p in (PILOT/"runs/kimi-k3-dev").glob("*/complete.json"):files.extend([p,p.parent/read(p)["attempt"]/"ingest.json"])
files += [REPO/n for n in runtime["source_sha256"]]+[REPO/runtime["settings"]["canonical_pln_nl2pln_module_path"]]
save(f,dict(utc=datetime.now(timezone.utc).isoformat(),pmids=[s["pmid"] for s in read(D/"selection.json") if s["pmid"]],
    commit=c3["commit"],decoder_sha256=sha(REPO/"core/senf/types.py"),image=c3["image"],registry_sha256=[registry_id(a),registry_id(b)],
    generation_config="adjustment_pilot/generation-config.json, exact settings, new corpus digest recorded after retrieval; effective registry X",
    evaluator=dict(endpoint=URL,config=CONFIG),files={str(p.relative_to(PILOT.parent)):sha(p) for p in files}))
