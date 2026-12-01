"""Blind source-key review of the available linked excerpts; never change retrieved spans."""
import re
from common import *
def norm(s):return ' '.join(s.lower().split())
def main():
    items=list((D/'blind-link-inputs').glob('*.json'))
    assert len(items)==12
    for path in items:
        data=rd(D/'blind'/path.name);source=data['abstract']
        rows=[]
        for entry in rd(path)['rows']:
            t=entry['target'];n=int(t['id'][1:])
            if 'moyamoya disease' in source:
                cues=['compared to the nai cohort']
                if n not in (4,5):cues+=['in analysis adjusted for age and surgery modalities']
            elif 'prison population' in source:
                if n in (11,12):cues=['being diagnosed in prison was associated','adjusted hr']
                else:
                    cues=['regression adjusted for matching variables' if n<6 else 'hazards model adjusted for matching variables']
                    if n not in (5,10):cues+=['matching was done in a 1:5 ratio']
            elif 'multiple U.S. sleep centers' in source:cues=['using linear and logistic regressions, adjusting for age and sex']
            elif 'Swiss Childhood Cancer Survivor' in source:cues=['regression analysis (linear and logistic)','adjusted for age, sex, and time since death']
            elif 'incident HL' in source:cues=['linear mixed-effects models','adjusting for pre-hl trajectories and baseline covariates']
            else:cues=['regression analysis revealed','after adjusting for age, smoking, waist-hip ratio, and body mass index']
            level='missing';used=[]
            for tag,subset in [('direct',entry['direct']),('shared',list(entry['excerpts']))]:
                hits=[[k for k in subset if cue in norm(entry['excerpts'][k])] for cue in cues]
                if all(hits):
                    level=tag;used=sorted({h[0] for h in hits});break
            rows.append(dict(id=t['id'],level=level,used=used,required_source_clauses=cues,excerpts=[entry['excerpts'][k] for k in used]))
        save(D/'adjudicated-links'/path.name,rows)
if __name__=='__main__':main()
