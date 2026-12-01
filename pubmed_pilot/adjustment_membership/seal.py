"""Source-only adjudication of all reported statistical adjustment sets in selected abstracts."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
D=Path(__file__).resolve().parent
assert not (D/"seal.json").exists()
docs={r["pmid"]:r for f in D.glob("screen-*.json") for r in json.loads(f.read_text())}
screen={
"38419029":"Exclude previously inspected NHANES survey cycles.","37949099":"No explicit adjustment for two named members.","37644416":"Include members.",
"39711124":"Exclude previously inspected NHANES survey cycles.","35297468":"Exclude previously inspected NHANES survey cycles.","39198601":"Include members.","38394287":"Include members; quota reached.",
"39352503":"Unspecified adjusted model; potential confounders mentioned as a concern only.","39284225":"Include classes; no named confounders in the set.","40059996":"Include classes; three categories with explicitly nonexhaustive named examples.","38305025":"Outside topic restriction.","39433104":"Include classes; other confounders and additional adjustments reported alongside a documented main-model list; quota reached."}
inventory={}
def add(p,owner,kind,terms,start,end,**metadata):
    text=docs[p]['text']
    i=text.index(start);quote=text[i:text.index(end,i)+len(end)]
    for term in terms.split('|'):
        ts=inventory.setdefault(p,[])
        ts.append(dict(id=f"T{len(ts)+1:02}",owner=owner,kind=kind,covariate=term,quotes=[quote],**metadata))

p='37644416'
for n,terms in [(1,'sex|age|survey year'),(2,'residential area|population density'),(3,'parental education')]:
    add(p,f"model {n} GEE log-binomial prevalence regression","member",terms,"Prevalence ratios","(model 3).")
p='39198601'
add(p,"age-adjusted cardiovascular mortality Cox model (HR 1.8)","member","age","Cox regression analysis revealed","(1.0-3.2)).")
add(p,"further-adjusted cardiovascular mortality Cox model (HR 1.4)","member","sex|smoking status|BMI","Cox regression analysis revealed","(0.8-2.5).")
add(p,"further-adjusted cardiovascular mortality Cox model (HR 1.4)","member","age","Cox regression analysis revealed","(0.8-2.5).",inherited=True)
for owner,terms in [("age-adjusted cancer mortality Cox model (HR 2.1)","age"),("multivariable cancer mortality Cox model (HR 1.7)","age|sex|smoking status|BMI")]:
    add(p,owner,"member",terms,"For cancer-related mortality","(1.3-2.4)).")
p='38394287'
add(p,"overall PDI–height-for-age analysis","member","age|energy","After adjusting for age","P = 0.033).")
add(p,"healthful PDI–underweight risk, adjusted models","unspecified","adjustment set unspecified","A significant inverse association","crude and adjusted models.")
p='39284225'
add(p,"multinomial logistic regression models of body positivity perceptions","class","relevant confounders","Multinomial logistic regression models adjusted","body positivity movement.")
p='40059996'
for kind,terms in [('class','individual characteristics|family characteristics|neighborhood characteristics'),('member','sleep quality|earlier mental health|diet|family meal routines|body-mass index|screen time|physical activity|chronic illness|special educational needs|peer victimization|socioeconomic status|maternal mental health|area safety|built environment (air pollution)')]:
    add(p,"time-to-sleep and depressive symptoms analysis",kind,terms,"The relationship between TTS","(air pollution).")
add(p,"sleep-midpoint sensitivity analyses","member","sleep duration","The results were robust","sleep duration.")
add(p,"evening chronotype and depressive symptoms analysis","class","wide range of confounders","A robust association was found","wide range of confounders.")
p='39433104'
add(p,"primary Cox revision hazard models","member","age|gender|humeral head/glenosphere size|polyethylene type|surgeon volume","The cumulative percentage revision","surgeon volume.")
add(p,"revision-rate association analysis of prosthesis type and gender","class","other confounders","After adjusting for other confounders","surgeon volume was not.")
add(p,"male procedures since 2017 subanalysis","unspecified","additional adjustments unspecified","However, in a subanalysis","(P = .010).")
def write(name,x):(D/name).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
write("screening.json",screen)
write("inventory.json",inventory)
(D/'fresh.jsonl').write_text(''.join(json.dumps(docs[p],ensure_ascii=False)+'\n' for p in inventory))
write("seal.json",dict(utc=datetime.now(timezone.utc).isoformat(),hashes={n:hashlib.sha256((D/n).read_bytes()).hexdigest() for n in ('fresh.jsonl','inventory.json','screening.json','freeze.json','seal.py')}))
