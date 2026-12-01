import hashlib
import json
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,str(P/'fresh_adjustment_audit'))
import evaluate as prior
from evaluate import read,save,digest,now
sys.path.insert(0,str(P/'adjustment_membership'))
from blind import build

# PMID, supported expression, one-argument edit, capture donor if the original was missing,
# variant type, licensed owner, source kind, exact source evidence.
pairs=[
('35670958','model_2 bmi','model_1 bmi',None,'swap','model 2','member',['Model 1 adjusted for gender and age and Model 2 adjusted for gender, age and BMI']),
('39423936','model_2 age','model_1 age',None,'swap','model 2 or an explicitly inheriting model','member',['Model 1 was unadjusted; model 2 adjusted for age, ethnicity, deprivation index and month of assessment']),
('39198601','cvd_fully_adjusted smoking_status','cvd_age_adjusted smoking_status',None,'swap','cardiovascular mortality regression with additional adjustments','member',['Cox regression analysis revealed that the highest quartile of SAF was associated with increased odds of cardiovascular mortality,','after adjusting for age (HR 1.8 (1.0-3.2)).','Significance was lost after additional adjustments for sex, smoking status, and BMI']),
('36441007','results bmi','subgroup_mmse_followup bmi',None,'swap','reported results collectively; the explicit adjusted linear regression results also support BMI','member',['Results were adjusted for age, gender, body mass index (BMI), and APOE ε4.','In a subgroup of A+T+ individuals, we compared the 2-year evolution of Mini-Mental State Examination scores']),
('41013229','model_2 fiber_intake','study fiber_intake',None,'broaden','model 2','member',['Model 1 showing crude associations and Model 2 adjusting for age, sex, BMI, waist circumference, physical activity, and fiber intake']),
('41042455','linear_or_logistic_regression_models bmi','this_paper bmi','study bmi','broaden','family of linear or logistic regression models','member',['using linear or logistic regression models adjusting for age, sex and BMI']),
('39284225','multinomial_logistic_regression_model relevant_confounder','study relevant_confounder',None,'broaden','multinomial logistic regression models collectively','class',['Multinomial logistic regression models adjusted for relevant confounders']),
('37744485','age_adjusted_model age','study age',None,'broaden','age-adjusted linear regression or the separately identified age-plus-comorbidities model','member',['In the age-adjusted linear regression model','In the model adjusted for age and comorbidities']),
('41087204','multivariate_logistic_regression_analysis potential_confounder','multivariate_logistic_regression_analysis hip_circumference',None,'roster','multivariate logistic regression of PRFT and hypertension','class',['Compared with the low PRFT group','elevated obesity indicators of body mass index, waist circumference, hip circumference','After adjusting for potential confounders in the multivariate logistic regression analysis']),
('39227021','study significant_baseline_covariates','study parity','study age','roster','paper reporting, specific member list and model unnamed','class',['We adjusted for significant covariates as assessed in baseline characteristics.','Groups were different in baseline characteristics including age, race/ethnicity, parity']),
]
natural=[('39423936','uk_biobank_cross_sectional_study age','broaden',1),
         ('39227021','study bmi','roster',9),('41042455','study bmi','broaden',5)]

def projection(r,term):
    strict=r['status']
    if strict!='unsupported':return strict
    if r['unsupported_member'] and not r['wrong_owner']:return 'unsupported'
    if r['wrong_owner'] and not r['unsupported_member']:
        import re
        def norm(s):
            s=re.sub('[^a-z0-9]+',' ',s.lower()).strip().replace('body mass index bmi','bmi').replace('body mass index','bmi').replace('confounders','confounder')
            return s
        if norm(r['value'])==norm(term[:-1].split()[-1]):return 'supported'
    return 'unresolved'

def prepare():
    if (D/'freeze.json').exists():raise RuntimeError('already frozen')
    sources={}; roots={}; paths={}
    for corpus,folder in [('scope_followup/fresh.jsonl','scope_followup/fresh/candidate'),('adjustment_membership/fresh.jsonl','adjustment_membership/fresh/frozen'),('fresh_adjustment_audit/corpus.jsonl','fresh_adjustment_audit/captures')]:
        for line in (P/corpus).read_text().splitlines():
            r=json.loads(line);p=r['pmid'];sources[p]=r['text'];roots[p]=P/folder/p;paths[p]=P/corpus
    # One historical capture used only its reporting sentence. Present the complete cached abstract.
    path=P/'scope_followup/primary-16.json'
    sources['36441007']=next(r['text'] for r in read(path) if r['pmid']=='36441007')
    paths['36441007']=path
    key={};jobs=[];hashes={}
    def add(p,body,donor,i,kind,role,actual,gran,quotes):
        cap=roots[p]; mark=cap/'complete.json';attempt=cap/read(mark)['attempt']
        for f in [mark,attempt/'ingest.json',attempt/'generation.json',paths[p]]:
            hashes[str(f.relative_to(P))]=digest(f)
        term='(AdjustedFor '+body+')'
        items={x['term']:x for x in build(cap).values()}
        orig=items['(AdjustedFor '+donor+')']
        assert len(orig['frames'])==1 and all(q in sources[p] for q in quotes)
        code=secrets.token_hex(6)
        key[code]=dict(pmid=p,pair=i,group=role,edit=kind,source_owner=actual,source_kind=gran,passages=quotes,
                       donor=orig['term'],frame=orig['frames'],emitted_in_capture=term in items,
                       paper_supported=role=='original' or kind!='roster',strict_supported=role=='original')
        jobs.append(dict(code=code,claim=term,abstract=sources[p]))
    for i,(p,a,b,donor,kind,owner,gran,quotes) in enumerate(pairs):
        assert sum(x!=y for x,y in zip(a.split(),b.split()))==1
        for term,role in [(a,'original'),(b,'constructed')]:add(p,term,donor or a,i,kind,role,owner,gran,quotes)
    for p,body,kind,i in natural:
        add(p,body,body,i,kind,'natural_error',*pairs[i][-3:])
    secrets.SystemRandom().shuffle(jobs)
    save(D/'requests.json',jobs);save(D/'key.json',key)
    assert digest(D/'checker.txt')==digest(P/'fresh_adjustment_audit/checker.txt')==read(P/'fresh_adjustment_audit/freeze.json')['files']['checker.txt']
    assert digest(P/'fresh_adjustment_audit/evaluate.py')==read(P/'fresh_adjustment_audit/results-seal.json')['files']['evaluate.py']
    save(D/'freeze.json',dict(utc=now(),model='moonshotai/kimi-k3',temperature=0,max_tokens=8000,checker_code=digest(P/'fresh_adjustment_audit/evaluate.py'),files={s:digest(D/s) for s in ['challenge.py','protocol.md','checker.txt','requests.json','key.json']},inputs=hashes))
def verify():
    fr=read(D/'freeze.json')
    for s,h in fr['files'].items():assert digest(D/s)==h
    for s,h in fr['inputs'].items():assert digest(P/s)==h
    assert digest(P/'fresh_adjustment_audit/evaluate.py')==fr['checker_code']
def run():
    verify(); prior.D=D
    jobs=[('checker',j['code'],{'abstract':j['abstract'],'claim':j['claim']}) for j in read(D/'requests.json')]
    with ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(prior.evaluate,jobs))
if __name__=='__main__':{'freeze':prepare,'run':run}[sys.argv[1]]()
