"""Create the one-time prospective freeze without loading any held-out abstract text."""
import csv
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from evaluator import CONFIG, URL
from heldout_replay import HERE, PILOT, controls, sha, save
from replay import REPO, SENFExtractor, _ROLE_REGISTRIES, candidate, read

revision = "651e89e10bdc71e16deef5f817c6dc9128a8d19f"
if (HERE/"freeze.json").exists():
    raise ValueError("Freeze already exists")
if subprocess.check_output(["git","-C",REPO,"rev-parse","HEAD"],text=True).strip()!=revision or subprocess.check_output(
        ["git","-C",REPO,"status","--porcelain"]):
    raise ValueError("Unexpected checkout")
prior = PILOT/"runs/kimi-k3-dev"
orig = read(prior/"protocol.json")
four = PILOT/"runs/batching-kimi/units-4/protocol.json"
config = read(HERE/"generation-config.json")["generation"]
assert {k:v for k,v in config["settings"].items() if k!="senf_role_registry"} == read(four)["settings"]
assert config["settings"]["senf_role_registry"]=="baseline"
assert sha(PILOT/"corpus.jsonl")==orig["corpus_sha256"]==config["corpus_sha256"]
program = REPO/config["settings"]["canonical_pln_nl2pln_module_path"]
assert sha(program)==orig["parser_program_sha256"]==read(four)["parser_program_sha256"]==config["parser_program_sha256"]
spec = read(HERE/"llm-proposal.json")
assert sha(HERE/"llm-proposal.json")=="15a88a924ee5bca142edf84a92bb3d3d6cf16889cf86baea34463aabf603b2b0"
assert subprocess.check_output(["python3", HERE/"replay.py"]) == (HERE/"development-replay.json").read_bytes()
with (PILOT/"expansion-split.tsv").open() as f:
    rows = list(csv.DictReader(f,delimiter="\t"))
assert Counter(r["split"] for r in rows)=={"development":22,"reserved":8}
assert len({r["pmid"] for r in rows})==30
assert not {r["study_group"] for r in rows if r["split"]=="reserved"} & {r["study_group"] for r in rows if r["split"]=="development"}
files = [PILOT/n for n in ("manifest.tsv","corpus.jsonl","expansion-split.tsv","registry-gap-counts.json")]
files += [HERE/n for n in ("inventory-prompt.txt","scoring-prompt.txt","protocol.md","evaluator.py","freeze.py","heldout_replay.py",
                           "replay.py","generation-config.json","llm-proposal.json","development-evidence.tsv","development-replay.json")]
files += [four,prior/"protocol.json",program]
files += [REPO/n for n in config["source_sha256"]]
for r in rows:
    if r["split"]=="development":
        marker=prior/r["pmid"]/"complete.json"
        attempt=marker.parent/read(marker)["attempt"]
        files += [marker,attempt/"ingest.json",attempt/"generation.json"]
for n,v in config["source_sha256"].items():
    assert sha(REPO/n)==v
def registry(rows):
    entries = [{"predicate":k[0],"arity":k[1],"roles":v} for k,v in sorted(rows.items())]
    return {"entries":entries,"sha256":sha256(json.dumps(entries,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
a = SENFExtractor(role_registry="baseline")
b = candidate(spec)
assert b._roles == {**a._roles,("AdjustedFor",2):tuple(spec["roles"])}
save(HERE/"freeze.json",{"frozen_utc":datetime.now(timezone.utc).isoformat(),"card":3,"design":"two-arm feasibility",
     "commit":revision,"image":"sha256:4ff0a1c4069ceaeb20460f7ca6981454c7ac59fda6e88ead5a8d7f40520f67aa",
     "registry_A":registry(a._roles),"registry_B":registry(b._roles),"original_proposal":spec,
     "source_dictionary":{"Arg0":"first positional filler","Arg1":"second positional filler",**spec["meaning_by_role"]},
     "controls":controls(a,b),"generator_manifest":"generation-config.json","eval":{"endpoint":URL,"settings":CONFIG,
       "isolation":"stateless HTTP chat completions with only one system and one user message; no tools"},
     "development":read(HERE/"development-replay.json")["totals"],
     "sha256":{str(p.relative_to(PILOT.parent)):sha(p) for p in files}})
