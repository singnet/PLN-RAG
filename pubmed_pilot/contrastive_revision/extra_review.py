"""Scope adjudication of matched model stages and stratifier readouts in anonymous packets."""
import re
def refine(data,out,paths,issue):
    atoms=data['atoms'];source=data['source'];targets={r['id']:r for r in out['targets']};inv={r['id']:r for r in data['targets']}
    if 'China Dialysis Calcification Study' in source:
        # A negative adjustment alone leaves the positive qualified class omitted.
        negative=[i for i,v in atoms.items() if re.search('baseline_calcification',v) and 'Adjust' in v]
        paths('T29',[],'The complete qualified class requires the positive all-confounding-factors assertion as well as the exception.')
        targets['T29']['near']=negative
        ors=[(i,v) for i,v in atoms.items() if v.startswith('(OddsRatio ')]
        shared=any(re.search(r'\bmodel_3\b',v) for _,v in ors)
        if shared:
            for n in range(10,29):
                t=f'T{n:02}';near=list(dict.fromkeys(i for w in targets[t]['paths'] for i in w))
                paths(t,[],'The HR and OR analyses use exactly the same model_3 entity. Its adjustment set cannot be read at the source-specific owner scope.')
                targets[t]['near']=near
        # These odds ratios are explicitly for *coronary* artery calcification
        # progression. The paper distinguishes coronary, aortic and valve sites.
        old=out['errors'];out['initial_dialysis_flags']=old;out['errors']=[]
        for k,v in ors:
            if not re.search(r'\b(?:vc|vascular_calcification)_progression\b',v):continue
            numeric=re.search(r'(?<!\d)([1-4]\.\d{2})(?!\d)',v).group()
            quote=inv['T21']['quotes'][-1]
            issue('coronary-OR-endpoint-'+numeric,'endpoint','mineral target achievement',numeric,[k],quote,'The observed OR is for coronary artery calcification progression. The atom assigns it to general vascular calcification progression, which also covers other measured anatomical sites.')
        if shared:
            model_or=next(k for k,v in ors if 'model_3' in v)
            for var in ['calcium','phosphorus','intact_parathyroid_hormone']:
                k=next(i for i,v in atoms.items() if v=='(AdjustedFor model_3 '+var+')')
                out['errors'].append(dict(identity='OR-model-3-'+var,ids=[k,model_or],owner='mineral target model 3',value=var,error='wrong_owner',status='unsupported',quote=inv['T21']['quotes'][-1],reason='The same model_3 owns the mineral-target OR and the clinical-model mineral covariate. The paper gives the OR model a different adjustment set.'))
    if 'Liwan District' in source:
        # The source gives two different scopes. A study-level statement can still
        # be a faithful broad report, but cannot identify which association was adjusted.
        if any(v.startswith('(AdjustedFor study') for v in atoms.values()):
            for i in range(1,6):
                t=f'T{i:02}';near=list(dict.fromkeys(k for path in targets[t]['paths'] for k in path))
                paths(t,[],'Adjustment is stated at study or section scope. No model-specific edge attaches this covariate to the adjusted weight and BMI analysis.')
                targets[t]['near']=near
        if '(StratifiedBy study sex)' in atoms.values():
            sid=next(k for k,v in atoms.items() if v=='(StratifiedBy study sex)')
            obs=next(k for k,v in atoms.items() if v=='(AssociationObservedIn study bmi narrow_angle women)')
            paths('T06',[[sid,obs]],'The stratification method and the specifically reported BMI–narrow-angle association in women share the study owner.')
