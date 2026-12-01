"""Retain all explicit target adjustment pairs across the three development runs."""
from score import D, P, read, packet
import json

covariates = {"36670541":{"age"}, "37932789":{"smoking"}, "38219085":{"maternal_age","age"}, "900000001":{"age"}}
rows = []
for p, cov in covariates.items():
    for stage in ("inherited","hint only","frozen"):
        if stage == "inherited" and p == "900000001":
            continue
        if stage == "inherited":
            root = P / "analysis_scope/capture" / p
        else:
            path = "development" if stage == "hint only" else "development-final"
            root = D / path / "candidate" / p
        attempt = root / read(root / "complete.json")["attempt"]
        tape = read(attempt / "generation.json")
        frames, links = packet(root)
        facts = {key:dict(frame=f, excerpt=links[key]) for key, f in frames.items()
                 if f[0]=="AdjustedFor" and f[2]=="fact" and f[3] and not f[4] and f[1][-1][-1] in cov}
        raw = [s for c in tape["calls"] for s in c["statements"] if "AdjustedFor" in s and any(k+")" in s for k in cov)]
        rows.append(dict(pmid=p, stage=stage, target_frames=facts, raw=raw))
(D / "development-review.json").write_text(json.dumps(rows,indent=2,ensure_ascii=False)+"\n")
