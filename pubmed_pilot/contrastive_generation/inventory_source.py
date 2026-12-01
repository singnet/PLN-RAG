from common import *
targets={};papers=[]
def paper(stream,rank):
    row=rd(D/(stream+'-pool.json'))['rows'][rank-1]
    assert row['pmid'] not in rd(D/'exclusions.json')
    papers.append(row);targets[row['pmid']]=[]
    return row
def q(row,start,end):
    text=row['text'];i=text.index(start);return text[i:text.index(end,i)+len(end)]
def add(row,kind,owner,value,quotes,scope):
    a=targets[row['pmid']]
    a.append(dict(id=f'T{len(a)+1:02}',kind=kind,owner=owner,value=value,scope=scope,quotes=quotes))
r=paper('stages',1)
a=q(r,'Compared to the NAI','(HR, 4.44; 95% CI, 2.10-9.41; p < 0.001) were associated with higher risk of ACEs recurrences.')
b=q(r,'In analysis adjusted','several potential confounders.')
for v in ['age','surgery modalities']:add(r,'adjustment','age and surgery adjusted ACE recurrence analysis',v,[a,b],'infarction patterns versus NAI after bypass')
add(r,'qualified class','further adjusted ACE recurrence analysis','several potential confounders',[b],'no specific further members identified')
for stage,vals in [('initial, adjustment unspecified',['2.92','4.44']),('age and surgery modalities',['2.90','4.10'])]:
    for contrast,val in zip(['SAI vs NAI','MAIs vs NAI'],vals):add(r,'stage HR',stage,val,[a,b],contrast+'; recurrent ACEs, not stroke alone')
r=paper('stages',2)
a=q(r,'Matching was done','cancer site, and disease stage.')
b=q(r,'the receipt of treatment with curative intent (2012','the receipt of any treatment with curative intent.')
c=q(r,'Being diagnosed in prison was associated','[0·93-1·18]).')
for owner in ['logistic regression for curative treatment','Cox proportional hazards model for overall survival']:
    for v in ['5-year age group','gender','diagnosis year','disease stage','route to diagnosis']:
        add(r,'adjustment',owner,v,[a,b],'prison vs general population, excludes cancer site; curative treatment is a Cox stratifier')
for stage,value in [('matching variables excluding cancer site','1.16'),('further diagnosis route, stratified by curative treatment','1.05')]:
    add(r,'stage HR',stage,value,[b,c],'death/overall survival, prison diagnosis versus matched general population')
r=paper('families',1);s=q(r,'Associations between ORP metrics','adjusting for age and sex.')
for v in ['age','sex']:add(r,'collective adjustment','linear and logistic regressions',v,[s],'ORP versus depression severity')
r=paper('families',2);s=q(r,'Regression analysis (linear and logistic)','time since death).')
for v in ['age','sex','time since death']:add(r,'collective adjustment','regression analysis (linear and logistic)',v,[s],'resilience association with psychological distress and prolonged grief; avoid extending the adjustment to every determinant analysis')
r=paper('classes',1);s=q(r,'Linear mixed-effects models','baseline covariates.')
add(r,'adjustment','linear mixed-effects models','pre-HL depressive trajectories',[s],'acute change and post-HL rate of depressive symptoms')
add(r,'qualified class','linear mixed-effects models','baseline covariates',[s],'no individual members stated')
r=paper('members',1);s=q(r,'Regression analysis revealed','body mass index (BMI).')
for v in ['age','smoking','waist-hip ratio','BMI']:add(r,'adjustment','PCOS association regression analysis',v,[s],'GHQ, Mediterranean diet adherence and PMS')
if __name__=='__main__':
    verify('freeze.json');assert not (D/'inventory-seal.json').exists()
    save(D/'inventory.json',targets)
    (D/'corpus.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in papers))
    save(D/'screening.json',dict(stage_ranks=[1,2],family_ranks=[1,2],class_rank=1,member_rank=1,sentinel=papers[-2]['pmid'],zero_target_papers=[],decision='First entries qualified. Baseline characteristics in the specificity sentinel include age but do not establish age as an adjustment.'))
    save(D/'inventory-seal.json',dict(utc=now(),files={f:sha(D/f) for f in ['freeze.json','inventory.json','corpus.jsonl','screening.json',*(s+'-pool.json' for s in ['stages','families','classes','members'])]}))
