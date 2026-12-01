from select_papers import D, read, sha, save, json, datetime, timezone
rows = {r['pmid']:r for f in ('family-supplement.json','stage-pool.json') for r in read(D/f)['rows']}
targets=[]
def quote(p,a,b):
    text=rows[p]['text']
    start=text.index(a); end=text.index(b,start)+len(b)
    return dict(start=start,end=end,text=text[start:end])
def family(p,owner,endpoint,passages,stages):
    for stage, covariates in stages:
        for cov in covariates:
            targets.append(dict(pmid=p,stratum='family',owner=owner,endpoint=endpoint,stage=stage,covariate=cov,estimate=None,passages=passages))
def stages(p,endpoint,contrast,passages,models):
    for stage,estimate in models:
        targets.append(dict(pmid=p,stratum='stage',owner=contrast,endpoint=endpoint,stage=stage,estimate=estimate,passages=passages))
p='41285125'
family(p,'multivariable linear regression models','positive mental health scores versus nature exposure',[quote(p,'Multivariable linear','health at baseline.')],[('collective adjustment',['gender','age','PA level','financial well-being','positive mental health at baseline'])])
p='40749780'
family(p,'all Cox regression models','osteoporosis versus fertility factors',[quote(p,'Cox regression models','time-varying covariate of age at natural menopause.')],[('first, fixed covariates',['race','education level','smoking status','alcohol intake','body mass index','physical activity level','age at menarche']),('then, time-varying covariate',['age at natural menopause'])])
p='41148145'
family(p,'logistic regression models for dietary-factor associations','Parkinson\'s disease versus dietary factors',[quote(p,'Logistic regression models','for comparison.'),quote(p,'These associations remained significant','risk/protective factors.')],[('subsequent adjustment',['other known non-dietary risk/protective factors'])])
p='33983438'
stages(p,'breast cancer mortality','African American versus White patients with nonmetastatic TNBC',[quote(p,'Using logistic regression','with White patients.'),quote(p,'The HR of breast cancer mortality','1.06-1.25).')],[('sociodemographic and county-level factors','1.28'),('further clinicopathological and treatment factors','1.16')])
p='37898163'
stages(p,'mortality','increment in HOMA-IR among nondiabetic older persons',[quote(p,'Multivariate regression models','basic adjustment model.'),quote(p,'A 1-logaritmic','of the association.'),quote(p,'HOMA-IR was inversely','of the association.')],[('basic adjustment: age, sex, Charlson index and number of medications','0.66'),('basic plus total fat mass','0.74'),('basic plus trunk fat mass (alternative to total fat mass)','0.80')])
p='34675015'
stages(p,'all-cause 1-year mortality after ischaemic stroke','non-Western men versus Danish-born men',[quote(p,'All-cause 1-year','among ischaemic stroke cases.')],[('initially adjusted, variables unspecified','1.38'),('additional adjustment for comorbidities','0.85')])
if __name__=='__main__':
    assert not (D/'inventory-seal.json').exists()
    ids=list(dict.fromkeys(t['pmid'] for t in targets))
    for i,t in enumerate(targets,1): t['id']=f'T{i:02}'
    save(D/'inventory.json',targets)
    (D/'corpus.jsonl').write_text(''.join(json.dumps(rows[p],ensure_ascii=False)+'\n' for p in ids))
    save(D/'screening.json',{'family':{'source':'supplement','screened':7,'included':ids[:3],'excluded':{'41201991':'adjusted and unadjusted analyzed, no shared adjustment set','40456919':'bare confounders, no named or qualified set','41346037':'adjusted estimates only','41109616':'variables unspecified'}},'stage':{'screened':4,'included':ids[3:],'excluded':{'37130366':'further attenuation without a second estimate'}}})
    save(D/'inventory-seal.json',dict(utc=datetime.now(timezone.utc).isoformat(),files={f:sha(D/f) for f in ['freeze.json','supplement-freeze.json','inventory.json','corpus.jsonl','screening.json','family-pool.json','stage-pool.json','family-supplement.json']}))
