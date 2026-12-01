"""Save inspected controls with source text, the complete emitted set and its accepted-frame witnesses."""
import json
from blind import D,P,read,save,build
prior=P/"scope_followup"
corpus={r["pmid"]:r for r in map(json.loads,(D/"development.jsonl").read_text().splitlines())}
control_expected={
 "910000001":["primary model/age","primary model/smoking"],
 "910000002":["primary model/significant baseline covariates"],
 "910000003":["primary model/age","primary model/smoking"],
 "910000004":["model 1/age","model 2/age","model 2/smoking"],
 "910000005":["model 1/age","model 1/smoking","model 2/age"]}
owners={"36670541":"adjusted caries analysis / age","38219085":"adjusted linear regression / maternal age","37932789":"model 2 / smoking",
        "39227021":"study / significant covariates assessed in baseline characteristics","39423936":"model 2 / age; no study-wide age adjustment from the roster"}
files={}
for p,r in corpus.items():
    new=D/"development/revised"/p
    if p in control_expected:old=D/"controls/frozen"/p
    elif p in ("39227021","39423936"):old=prior/"fresh/candidate"/p
    else:old=prior/"development-final/candidate"/p
    cases={}
    for k,root in (("frozen",old),("revised",new)):
        cases[k]=build(root)
    files[p]=dict(source=r["text"],expected=control_expected.get(p,owners.get(p)),arms=cases)
save(D/"development-evidence.json",files)
