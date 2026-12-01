from scope_common import *
from datetime import datetime,timezone
a={r['pmid']:r for f in sorted(D.glob('candidates-*.json')) for r in read(f)}
# Start/end literals specify exact passages. Resolve each against the original abstract.
choices=[
('36014818','body mass index','supplementary BMI-adjusted regression','main adjusted linear regression','further adjustment','We fitted unadjusted','(kg/m2).','Supplementary analyses further adjusted','(kg/m2).'),
('37932789','smoking','model 2','model 1','enumerated BMI-only model 1','This risk association remained','leukocyte).','This risk association remained','leukocyte).'),
('35932548','psychiatric comorbidities','final Cox model (HR 1.27)','intermediate sleep-disorder-adjusted Cox model (HR 1.50)','further adjustment','The unadjusted hazard ratio','psychiatric and somatic comorbidities.','The unadjusted hazard ratio','psychiatric and somatic comorbidities.'),
('35818308','energy intake','model 2','model 1','model 1 plus energy','In model 1,','p < .001). Also, in model 2 (model 1 in addition to energy) the odds was ~10.8% (OR = 1.108, 95% CI: 1.065, 1.152, p < .001).','Also, in model 2','p < .001).'),
('36670541','age','adjusted BMIz–caries analysis','unadjusted BMIz–caries analysis','explicitly unadjusted comparator','Analyses were adjusted for','area-level deprivation.','Analyses were adjusted for','area-level deprivation.'),
('38219085','maternal age','age- and BMI-adjusted linear regression','unadjusted linear regression','explicitly unadjusted comparator','Using linear regression models','MII stage oocytes.','Using linear regression models','MII stage oocytes.')]
decisions={'39181064':'Three adjusted models, no model-specific named covariate.','39232696':'Adjustment status identified, covariates unspecified; subgroup modifiers are separate.','38578761':'Covariate categories and predictor results; no named covariate assigned to a specific specification.','36387861':'Model 4 adjusts for unspecified confounders; predictor results do not name the adjustment set.'}
def quote(text,start,end):
    i=text.index(start);return text[i:text.index(end,i)+len(end)]
inventory=[]
for pm,var,pos,neg,basis,start,end,ss,ee in choices:
    t=a[pm]['text'];evidence=quote(t,start,end)
    negative=quote(t,'In unadjusted analyses,','and area-level deprivation groups.') if pm=='36670541' else evidence
    inventory.append(dict(pmid=pm,covariate=var,positive=pos,comparator=neg,contrast_basis=basis,contrast_passage=evidence,positive_sentence=quote(t,ss,ee),comparator_evidence=negative,text_sha256=a[pm]['text_sha256']))
    decisions[pm]='Included'
order=read(D/'selection.json')['order']
assert set(decisions)==set(order[:len(decisions)])
assert not (D/'inventory-seal.json').exists()
save(D/'screening.json',[dict(pmid=i,decision=decisions[i]) for i in order[:len(decisions)]])
save(D/'inventory.json',inventory)
(D/'corpus.jsonl').write_text(''.join(json.dumps(a[t['pmid']],ensure_ascii=False)+'\n' for t in inventory))
save(D/'inventory-seal.json',dict(utc=datetime.now(timezone.utc).isoformat(),inventory=sha(D/'inventory.json'),corpus=sha(D/'corpus.jsonl'),screening=sha(D/'screening.json'),design=sha(D/'design-freeze.json')))
