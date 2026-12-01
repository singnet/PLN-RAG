"""Source-grounded, arm-blind check of necessary clauses in stored frame excerpts."""
from common import *
def requirements(source,t):
    n=int(t['id'][1:])
    if 'arthroplasty utilization' in source:return ['multiple linear and logistic regression analyses','models were adjusted for sex, insurance, education']
    if 'network stressors' in source:
        if n==1:return ['linear and logistic regression models examined','after adjusting for relevant covariates']
        if n in (2,3):return ['in age and sociodemographic-adjusted models','network stressors were significantly associated with daytime']
        return ['network stressors were significantly associated with daytime','associations persisted after adjustment for cardiovascular and psychosocial risk factors']
    if 'Liwan District' in source:
        if n==6:return ['in analyses stratified by sex','association between bmi and narrow angle']
        return ['lower bmi and weight remained significantly associated with narrow angle after adjustment',t['value'].lower()]
    if 'Fushimi AF Registry' in source:
        if n<5:return ['on multivariate cox regression analysis, including the components','high rwt was independently associated with ischaemic stroke/se']
        if n==5:return ['rwt above the median','in the high-rwt group [unadjusted hazard ratio (hr), 1.91']
        if n==6:return ['rwt above the median','on multivariate cox regression analysis','ischaemic stroke/se (adjusted hr, 1.81']
        return ['in kaplan-meier analysis, ordinal rwt quartiles stratified the incidence of ischaemic stroke/se']
    assert 'China Dialysis' in source
    first='progression of cac was associated with a higher risk of all-cause death'
    m1='model 1 [adjusted for age, sex, and body mass index]'
    m2='model 2 [adjusted for all factors in model 1 plus smoking status, history of diabetes, and mean arterial pressure]'
    m3='model 3 [adjusted for all factors in model 2 plus calcium, phosphorus'
    if n<=3:return [first,m1]
    if n<=9:return [first,m1,m2]
    if n<=20:return [first,m1,m2,m3,'fibroblast growth factor 23 levels and calcium-based phosphate binder use]']
    if n<=28:
        cues=['patients who achieved no target levels','for this analysis, adjusted for all factors in model 2 plus fibroblast growth factor 23 level and calcium-based phosphate binder use','higher odds of cac progression']
        if n<=26:cues += [m1,m2]
        return cues
    if n==29:return [first,'adjusting for all confounding factors except the presence of baseline calcification']
    cues=[first]
    if n<=32:
        cues += [[m1,'hazard ratio [hr], 1.97'],[m2,'hr, 1.89'],[m3,'hr, 1.92']][n-30]
    else:cues+=['the composite of all-cause death and nonfatal cv events',f'model {n-32}: hr, '+t['value']]
    return cues
def main():
    root=D/'fresh'
    for f in sorted((root/'link-input').glob('*.json')):
        data=rd(root/'audit-input'/f.name);src=data['source'];results=[]
        for item in rd(f):
            cues=requirements(src,item['target'])
            assert all(x in src.lower() for x in cues),cues
            assert all(q in src for q in item['excerpts'].values())
            level='missing';used=[]
            for label,group in [('direct',item['direct']),('shared',list(item['excerpts']))]:
                matches=[[k for k in group if cue in item['excerpts'][k].lower()] for cue in cues]
                if all(matches):
                    level=label;used=sorted({m[0] for m in matches});break
            results.append(dict(id=item['target']['id'],level=level,used=used,clauses=cues,excerpts=[item['excerpts'][k] for k in used]))
        save(root/'final-links'/f.name,dict(rows=results))
if __name__=='__main__':main()
