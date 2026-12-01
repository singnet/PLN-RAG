"""Code-blind adjudication of source scope and distinct target-family overstatements."""
from common import *
import re
def review(path):
    x=rd(path); code=path.stem
    atoms=x['atoms'];source=x['abstract'];inv={t['id']:t for t in x['inventory']}
    preliminary=rd(D/'blind-scores'/path.name)
    out={t['id']:dict(t) for t in preliminary['targets']}
    errors={};notes=[];uncertain=[]
    def find(pattern):
        return [k for k,v in atoms.items() if re.search(pattern,v,re.I)]
    def omit(ids,reason,wit):
        for i in ids:
            j=out[i];j.update(correct=False,witness=wit,quotes=inv[i]['quotes'],reason=reason)
    def err(name,kind,ids,quotes,reason):
        assert ids and all(q in source for q in quotes)
        errors[name]=dict(error=kind,ids=ids,quotes=quotes,reason=reason)
    if 'moyamoya disease' in source:
        # Distinguish an explicit claim of no adjustment from an anonymous initial estimate.
        for t,v in [('T04','2.92'),('T05','4.44')]:
            ids=find(r'^\(HazardRatio .*unadjusted_model .*'+re.escape(v))
            if ids:
                reason='The initial estimate is reported before the age/surgery estimate; its adjustment status is not specified.'
                omit([t],reason,ids)
                related=find(r'^\((?:ConfidenceInterval|PValue\w*) .*'+('sai ' if t=='T04' else 'mais ')+r'.*unadjusted_model')
                err('initial-stage-overstatement-'+v,'stage_specificity',ids+related,inv[t]['quotes'],reason)
    if 'prison population' in source:
        if find(r'^\(AdjustedFor cox_model_.* cancer_site\)'):
            for t,model,value in [('T11','matching','1.16'),('T12','stratified','1.05')]:
                ids=find(r'^\(AdjustedFor cox_model_'+model+r'_adjusted cancer_site\)')
                reason='Methods explicitly exclude cancer site from adjustment. The correct numeric point is attached to a model asserting this excluded adjustment.'
                err('cancer-site-'+model,'unsupported_covariate',ids,inv[t]['quotes'],reason)
                omit([t],reason,ids+find(r'^\(HazardRatioDist .*'+re.escape(value)))
        else:
            ids=find(r'^\(AdjustedHazardRatio .*\b(?:1\.16|1\.05)\b')
            assert len(ids)==2
            omit(['T11','T12'],'Both values use the identical association and model owner; no fact distinguishes the two stages.',ids)
            wrong=find(r'^\(AdjustedFor \S+ receipt_of_curative_treatment\)')
            if wrong:err('curative-treatment-as-covariate','unsupported_covariate',wrong,inv['T12']['quotes'],'Treatment receipt is the stratifier, not an added adjustment covariate.')
            uncertain.append('StatisticallySignificant on the undifferentiated HR has no unique stage.')
    if 'multiple U.S. sleep centers' in source:
        for i,var in [('T01','age'),('T02','sex')]:
            ids=find(r'^\(AdjustedFor .* '+var+r'\)')
            assert len(ids)==2
            omit([i],'The two individually owned adjustments do not encode the reported collective owner.',ids)
            for k in ids:
                name='logistic' if 'logistic' in atoms[k] else 'linear'
                err(name+'-'+var,'wrong_owner',[k],inv[i]['quotes'],'Member-specific assertion exceeds the level of attribution stated for the model family.')
        if find(r'TestedAssociation phq_9'):
            uncertain.append('Mapping the continuous PHQ-9 score to the linear model and its threshold to the logistic model is plausible, but these member-specific assignments are not explicitly stated.')
    if 'Swiss Childhood Cancer Survivor' in source:
        types=find(r'^\(IsA regression_analysis (?:linear|logistic)_regression\)')
        for i,t in inv.items():
            var=t['value'].replace(' ','_');adj=find(r'^\(AdjustedFor regression_analysis '+var+r'\)')
            if len(types)==2:
                out[i].update(correct=True,witness=adj+types+find(r'InvestigatedAssociation regression_analysis'),quotes=t['quotes'],reason='The shared adjustment owner itself is linked to both regression types and the two mental-health associations. Collective scope is recoverable despite coarse use of IsA.')
            else:
                omit([i],'Study-level method facts name the two techniques. Their owner is disconnected from the regression_analysis entity bearing the covariates.',adj+find(r'^\(UsedMethod this_study (?:linear|logistic)_regression\)'))
                uncertain.append('The broad regression_analysis assignment is compatible with the passage but does not itself establish which model family it denotes.')
    if 'incident HL' in source and find('AdjustedFor hl_depression_study'):
        notes.append('The paper-level pre-HL trajectory assertion is supported as study reporting by the aim and conclusion. It is not a second model-specific target.')
    # Preserve all first-pass decisions with an explicit disposition. Most concern
    # supported ancillary outputs; grade only target-family assertions as binding errors.
    rows=[]
    for a in preliminary['assertions']:
        disposition='initial assessment'
        if any(set(a['ids'])&set(e['ids']) for e in errors.values()):disposition='see adjudicated binding error(s)'
        elif a['status']=='unsupported':
            terms=' '.join(atoms[k] for k in a['ids'])
            if ('Biomarker' in terms or 'HasCohortStatus' in terms or 'GreaterThan or ' in terms
                or 'GreaterThan odds_ratio' in terms or 'GreaterThan hr ' in terms):
                disposition='outside target families; preserve flagged assertion'
            else:disposition='review auxiliary claim separately'
        rows.append({**a,'disposition':disposition})
    return dict(targets=list(out.values()),binding_errors=errors,uncertain=sorted(set(uncertain)),notes=notes,assertions=rows,off_topic=preliminary['off_topic'])
if __name__=='__main__':
    for path in sorted((D/'blind').glob('*.json')):
        if (D/'blind-scores'/path.name).exists():save(D/'adjudicated'/path.name,review(path))
