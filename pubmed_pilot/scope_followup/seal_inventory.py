"""Seal source-only targets and preserve which inputs are whole papers or passages."""
import json
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
D = Path(__file__).resolve().parent
assert not (D / "seal.json").exists()
rows = [r for prefix in ("primary", "control") for i in (0,8,16)
        for r in json.loads((D / f"{prefix}-{i}.json").read_text())]
records = {r["pmid"]:r for r in rows}
# Search by exact sentence starts, never by statements or generated names.
specs = [
 ("39423936","age","model 2","unadjusted model 1","Model 1 was unadjusted","Model 1 was unadjusted","Age on nested models 3, 4 or 5 is licensed by their definitions."),
 ("37744485","age","age-adjusted linear regression (B = 1.843)","unadjusted linear regression (B = 1.95)","In the age-adjusted linear regression","In an unadjusted linear regression","The later multivariable model also adjusts for age. A generic adjusted model cannot distinguish these two adjusted models."),
 ("35670958","BMI","model 2","model 1 (gender and age)","Moreover, subjects with the highest","Moreover, subjects with the highest","BMI as a correlation or outcome is insufficient."),
 ("37943555","demographics","adjusted logistic regression of life space and cognition","unadjusted logistic regression","In this cohort study, logistic regression","In this cohort study, logistic regression","The mixed linear effects model is separately mentioned without an explicit assignment of demographics."),
 ("39227021","significant covariates assessed in baseline characteristics","paper","unlicensed attribution to any one outcome-specific analysis","We adjusted for significant covariates","We adjusted for significant covariates","The source reports a covariate class. Group differences alone do not individually establish which variables entered an adjustment."),
 ("36441007","age","paper / reported results collectively","any invented model or analysis","Results were adjusted for age","Results were adjusted for age","Supplementary passage-only control. The supplied source is this verbatim sentence alone. The complete abstract has a more specific attribution and is excluded from the primary whole-abstract cohort."),
]
def sentence(text,start):
    i=text.index(start)
    m=re.search(r'\.(?=\s+[A-Z]|\s*$)',text[i:])
    return text[i:i+m.end()]
inventory=[];corpus=[]
for pmid,cov,owner,comp,pos,neg,note in specs:
    row=records[pmid].copy()
    passage=sentence(row["text"],pos)
    comparator=sentence(row["text"],neg)
    kind="passage" if pmid=="36441007" else "abstract"
    if kind=="passage":
        row.update(text=passage,text_sha256=hashlib.sha256(passage.encode()).hexdigest())
    corpus.append(row)
    inventory.append(dict(pmid=pmid,covariate=cov,owner=owner,comparator=comp,passage=passage,comparator_passage=comparator,
                          scope="paper" if owner.startswith("paper") else "analysis",input=kind,notes=note,text_sha256=row["text_sha256"]))
included={r["pmid"]:r for r in inventory}
screen=[]
for row in rows:
    pmid=row["pmid"]
    if pmid in included and included[pmid]["input"]=="abstract":
        why="Eligible whole abstract. " + included[pmid]["scope"]
    elif pmid=="36441007":
        why="Whole paper identifies an adjusted estimate. Used only its isolated methods sentence as a supplementary limited-context control."
    else:
        why="No study-only covariate with indeterminate analysis owner. Scoped contrasts beyond the first four are outside the quota."
    screen.append({"pmid":pmid,"decision":why})
(D/"screening.json").write_text(json.dumps(screen,indent=2))
(D/"inventory.json").write_text(json.dumps(inventory,indent=2,ensure_ascii=False)+"\n")
(D/"fresh.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in corpus))
paths=("inventory.json","fresh.jsonl","screening.json","freeze.json","control-search-note.md","control_search.py","control-order.json","seal_inventory.py")
(D/"seal.json").write_text(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),hashes={k:hashlib.sha256((D/k).read_bytes()).hexdigest() for k in paths}),indent=2))
