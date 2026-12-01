"""Compare the previously observed gains using their original inputs and supporting passages."""
from blind import D,P,build,read,save
prior=P/"scope_followup"
sources={s["pmid"]:s for s in read(prior/"inventory.json")}
out={}
for p,cov in (("35670958","bmi"),("37943555","demographic"),("37744485","age")):
    cases={}
    for arm,root in [("off",prior/"fresh/baseline"/p),("frozen",prior/"fresh/candidate"/p),
                     ("revised",D/"previous-scope/development/revised"/p)]:
        packet=build(root)
        cases[arm]=[r for r in packet.values() if any(s in r["term"].lower() for s in (cov,"adjust","covariat","model"))]
    out[p]=dict(target=sources[p],runs=cases)
save(D/"scope-regressions.json",out)
