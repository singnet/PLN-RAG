"""Source-only inventory. Use prior to opening any fresh generation files."""
from common import *
papers=[]
targets={}
def use(stream,index):
    r=rd(D/'pools'/f'{stream}.json')['rows'][index-1]
    assert r['pmid'] not in rd(D/'exclusions.json')
    papers.append(r);targets[r['pmid']]=[]
    return r
def passage(r,start,end):
    s=r['text'];i=s.index(start)
    return s[i:s.index(end,i)+len(end)]
def add(r,kind,owner,values,quotes,scope=''):
    out=targets[r['pmid']]
    for v in values:
        out.append(dict(id=f'T{len(out)+1:02}',kind=kind,owner=owner,value=v,scope=scope,quotes=quotes))
r=use('family',2)
q=passage(r,'Multiple linear and logistic','discussion of joint replacement with a doctor.')
add(r,'collective','multiple linear and logistic regression analyses',['sex','insurance','education','HOOS, JR/KOOS, JR (joint-specific measure, alternatives)','discussion of joint replacement with a doctor'],[q],'race/ethnicity and importance of arthroplasty concerns')
r=use('family',4)
q=passage(r,'Linear and logistic regression models','relevant covariates.')
add(r,'collective','linear and logistic regression models',['relevant covariates'],[q],'stressors, ambulatory blood pressure and sustained hypertension')
q=passage(r,'In age and sociodemographic-adjusted','cardiovascular and psychosocial risk factors.')
add(r,'adjustment','initial daytime BP stressor models',['age','sociodemographic factors'],[q])
add(r,'adjustment','subsequent cardiovascular/psychosocial adjustment for the stressor/BP associations',['cardiovascular risk factors','psychosocial risk factors'],[q])
r=use('separate',2)
q=passage(r,'Progression of CAC was associated','presence of baseline calcification.')
o=passage(r,'Among the 3 targets of calcium','achieved all 3 target levels.')
a=['age','sex','body mass index'];b=a+['smoking status','history of diabetes','mean arterial pressure']
c=['calcium level','phosphorus level','intact parathyroid hormone level','fibroblast growth factor 23 level','calcium-based phosphate binder use']
for model,vs in [('model 1',a),('model 2',b)]:
    add(r,'separate owner',model,vs,[q],'common numbered model before the analysis-specific model 3')
add(r,'separate owner','model 3 for CAC progression as exposure and clinical event outcomes',b+c,[q],'distinct from mineral target achievement analysis; inherited members can be recovered through explicit includes-model links')
add(r,'separate owner','model 3 for mineral target achievement and odds of CAC progression',b+c[-2:],[q,o],'contains all model 2 factors plus FGF23 and binder use')
add(r,'qualified class','clinical event model(s), at the scope of the summary clause',['all confounding factors except presence of baseline calcification'],[q],'do not infer that baseline calcification is a covariate')
for endpoint,vs in [('all-cause death',['1.97','1.89','1.92']),('composite of all-cause death and nonfatal CV events',['1.98','1.91','1.95'])]:
    for i,v in enumerate(vs,1):add(r,'adjusted stage HR','model '+str(i),[v],[q], 'CAC progression versus no progression; '+endpoint)
r=use('crude',4)
q=passage(r,'The high-RWT group','(adjusted HR, 1.81; 95% CI, 1.34-2.47).')
q2=passage(r,'On multivariate Cox regression','(adjusted HR, 1.81; 95% CI, 1.34-2.47).')
add(r,'adjustment','multivariate Cox regression for high RWT and ischaemic stroke/systemic embolism',['components of CHA2DS2-VASc score','left atrial diameter','oral anticoagulant prescription at baseline','type of atrial fibrillation'],[q2])
for kind,owner,v in [('crude stage HR','explicitly unadjusted','1.91'),('adjusted stage HR','multivariate Cox','1.81')]: add(r,kind,owner,[v],[q],'above-median relative wall thickness versus remaining participants; ischaemic stroke or systemic embolism')
# The abstract explicitly mentions quartile-based risk stratification, distinct from a Cox covariate.
q=passage(r,'In Kaplan-Meier analysis','incidence of ischaemic stroke/SE.')
add(r,'stratification','Kaplan-Meier analysis',['ordinal RWT quartiles'],[q],'stratification of ischaemic stroke/SE incidence')
r=use('strata',1)
q=passage(r,'Lower BMI and weight remained','only observed in women.')
add(r,'adjustment','adjusted association of lower BMI/weight with narrow angle',['height','age','sex','axial ocular biometric measures','education'],[q])
add(r,'stratification','BMI and narrow angle analysis stratified by sex',['sex'],[q],'BMI association only observed in women; adjustment for sex is supported in the separately reported adjusted analysis')
screen=dict(family={1:'Adjustment for severity specifies mortality only.',2:'selected',3:'Adjustment for mortality in one model only.',4:'selected'},separate={1:'No first-model adjustment given.',2:'selected'},crude={1:'Different factors for unadjusted and adjusted estimates.',2:'Different glaucoma exposure at the two stages.',3:'No adjusted numerical HR for the same exposure.',4:'selected'},strata={1:'selected'},initial={i+1:message for i,message in enumerate(['explicit crude','explicit first adjustment; no second point','explicit first adjustment; no second point','explicit first adjustment','explicit first adjustment','explicit first adjustment','first estimate explicitly adjusted','no second numerical point','explicit first adjustment','explicit first adjustment','explicit first adjustment','explicit first adjustment','explicit first adjustment','explicit first adjustment','both stages explicitly adjusted','subsequent p-value only','explicit first adjustment','no pair of numerical adjustment stages'])})
if __name__=='__main__':
    verify('selection-rule.json')
    assert not (D/'fresh/seal.json').exists()
    save(D/'fresh/inventory.json',targets);save(D/'fresh/screening.json',screen)
    (D/'fresh/corpus.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in papers))
