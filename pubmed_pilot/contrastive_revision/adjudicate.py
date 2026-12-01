"""Blind review on the source and anonymous atom bodies, with equivalent spelling paths."""
import re,itertools
from common import *
def review(file):
    data=rd(file);out=rd(D/'fresh/first-pass'/file.name);atoms=data['atoms'];source=data['source']
    targets={t['id']:t for t in out['targets']};inv={t['id']:t for t in data['targets']}
    def match(expr): return [k for k,v in atoms.items() if re.search(expr,v,re.I)]
    def paths(t,values,reason):
        targets[t].update(paths=values,reason=reason,quote=inv[t]['quotes'][0])
    def issue(name,e,owner,value,ids,quote,reason):
        for k in ids:
            out['errors'].append(dict(identity=name,ids=[k],owner=owner,value=value,error=e,status='unsupported',quote=quote,reason=reason))
    if 'arthroplasty utilization' in source:
        for i,pattern in enumerate(['sex','insurance','education','(?:hoos?_jr_koos?_jr|hoos?_jr|koos?_jr)','(?:discussion_of_joint_replacement_with_doctor|joint_replacement_discussion_with_doctor)'],1):
            t=f'T{i:02}';good=[]
            for k in match(r'^\(AdjustedFor \S+ '+pattern+r'\)$'):
                owner=atoms[k].split()[1]
                if 'linear' in owner and 'logistic' in owner:good.append([k]);continue
                linear=match(r'^\(IsA '+owner+r' linear_regression\)$');log=match(r'^\(IsA '+owner+r' logistic_regression\)$')
                if not linear or not log:continue
                if i!=4:good.append([k,linear[0],log[0]])
                else:
                    # Both named joint-specific alternatives must be recoverable.
                    others=match(r'^\(AdjustedFor '+owner+(r' koos?_jr\)$' if 'hoo' in atoms[k] else r' hoos?_jr\)$'))
                    good.extend([k,v,linear[0],log[0]] for v in others)
            paths(t,good,'Direct collective owner or explicit typing of the same adjustment owner as both linear and logistic; the joint-specific index requires both alternatives.')
        q=inv['T04']['quotes'][0]
        for label,pattern in [('HOOS without JR',r'hoos?'),('misparsed JR-KOOS',r'jr_koos?'),('bare JR',r'jr')]:
            ks=match(r'^\(AdjustedFor \S+ '+pattern+r'\)$')
            if ks:
                out['errors']=[e for e in out['errors'] if not set(e['ids'])&set(ks)]
                issue(label,'unsupported_covariate','models',label,ks,q,'The source names joint-specific HOOS, JR/KOOS, JR. The fragment lacks the source variable identity.')
    if 'network stressors' in source:
        for i,pattern,variable in [(1,'linear_and_logistic_regression_models?','relevant_covariates?'),(2,'age_(?:and_)?sociodemographic_adjusted_models?','age'),(3,'age_(?:and_)?sociodemographic_adjusted_models?','sociodemographics?'),(4,'fully_adjusted_models?','cardiovascular_risk_factors?'),(5,'fully_adjusted_models?','psychosocial_risk_factors?')]:
            t=f'T{i:02}';ids=match(r'^\(AdjustedFor '+pattern+' '+variable+r'\)$')
            paths(t,[[k] for k in ids],'The variable must attach to the named family or its specified adjustment stage. A paper-level adjustment is insufficient for that readout.')
    if 'Fushimi AF Registry' in source:
        generic=match(r'^\(HazardRatio .*\) adjusted 1\.81 ')
        if generic:
            paths('T06',[],'The adjusted HR identifies the contrast and adjusted status, but no edge attaches it to the named multivariate Cox covariate owner.')
            targets['T06']['near']=generic
        out['ancillary_flags']=[e for e in out['errors'] if any(atoms[k].startswith(('(Implication','(MedianFollow')) for k in e['ids'])]
        out['errors']=[e for e in out['errors'] if e not in out['ancillary_flags']]
    from extra_review import refine
    refine(data,out,paths,issue)
    # Additional source-only decisions are recorded by the reviewer under anonymous packet codes.
    override=D/'fresh/overrides'/file.name
    if override.exists():
        changes=rd(override)
        for t,replacement in changes.get('targets',{}).items():targets[t].update(replacement)
        if 'errors' in changes:out['errors']=changes['errors']
    from spellings import expand
    expand(out,atoms)
    for t in targets.values():
        assert all(set(p)<=set(atoms) and p for p in t['paths'])
        assert t['quote'] in source
    for e in out['errors']:
        assert e['quote'] in source and e['ids'] and set(e['ids'])<=set(atoms)
    save(D/'fresh/audited'/file.name,out)
if __name__=='__main__':
    for file in sorted((D/'fresh/audit-input').glob('*.json')):
        if (D/'fresh/first-pass'/file.name).exists():review(file)
