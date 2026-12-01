"""Verify the advancement gate, missing-evidence controls and the frozen candidate."""
import json
from collections import Counter
from replay import D,P,ROOT,PREVIOUS,CHALLENGE,read,save,digest,now,decision_rows
from resolve import resolve

def check(rows,facts):
    originals=[r for r in rows if r['group']=='original']
    variants=[r for r in rows if r['group']=='constructed']
    natural=[r for r in rows if r['group']=='natural_error']
    narrowing,=[r for r in rows if r['group']=='narrowing_control']
    assert len(originals)==len(variants)==10 and len(natural)==3
    status=lambda r:r['revised']['strict']
    assert all(status(r)=='supported' for r in originals)
    assert Counter(r['edit'] for r in variants if status(r)=='unsupported')=={'broaden':4,'swap':3,'roster':2}
    uncertain,=[r for r in variants if status(r)=='unresolved']
    assert uncertain['pmid']=='39198601' and uncertain['claim']=='(AdjustedFor cvd_age_adjusted smoking_status)'
    assert all(s['endpoint'] is None for s in uncertain['resolution']['evidence']['stages'])
    assert all(status(r)=='unsupported' for r in natural+[narrowing])
    assert narrowing['revised']['paper']=='supported'
    assert all((r['revised']['paper']=='supported')==r['expected_paper'] for r in rows)
    changed=[r for r in rows if r['prior']!=r['revised']]
    assert sorted(r['pmid'] for r in changed)==['39198601','39284225']
    assert all(r['group']=='original' and r['revised']['kind']==r['prior']['kind'] for r in changed)
    stages=next(r['resolution']['evidence']['stages'] for r in changed if r['pmid']=='39198601')
    assert [(s['endpoint'],s['estimate']) for s in stages]==[('cardiovascular_mortality',n) for n in ['12.6','1.8','1.4']]
    assert [s['adjustment_words'] for s in stages]==[None,'after adjusting for age','after additional adjustments for sex, smoking status, and BMI']
    # Detached spelling or a captured assertion alone must not identify a family.
    dev=read(PREVIOUS/'dev/decisions.json')
    family=next(r for r in dev if r['claim']=='(AdjustedFor multinomial_logistic_regression_model relevant_confounder)')
    for contextual in [[],[f for f in facts['39284225'] if f['expr'][0]=='AdjustedFor']]:
        result,_=resolve(family['claim'],family['passages'],family['owners'],family['comparison'],family['candidate'],contextual)
        assert result['strict']=='unresolved'
    return dict(originals_retained=10,broadenings_rejected=4,roster_variants_rejected=2,swaps_rejected=3,swaps_unresolved=1,natural_errors_rejected=3,narrowing_control_rejected=True,changed_decisions=len(changed))

def main():
    rows,facts=decision_rows()
    assert json.loads(json.dumps(rows))==read(D/'paired.json')
    gate=check(rows,facts)
    pinned=[D/f for f in ('resolve.py','replay.py','verify_freeze.py','protocol.md','input-pin.json','paired.json','changed-decisions.json','referent-traces.json','by-item.tsv')]
    pinned.extend(PREVIOUS/f for f in ('protocol.md','owners.txt','checker.txt','compare.txt','experiment.py','design.json','result-seal.json'))
    pinned.extend([P/'fresh_adjustment_audit/evaluate.py',CHALLENGE/'challenge.py'])
    hashes={str(f.relative_to(ROOT)):digest(f) for f in pinned}
    path=D/'candidate-freeze.json'
    if path.exists():
        assert read(path)['hashes']==hashes and read(path)['gate']==gate
    else:
        save(path,dict(utc=now(),status='frozen for unseen paired passages',hashes=hashes,gate=gate,
                       base='previous owner-first, with unchanged paper-reporting, covariate membership and type',
                       contract='Apply resolve() to previous owner-first output with the unchanged selector passages, attestation and accepted context for that paper only. Use context() to project positive frames and matching accepted facts. No challenge keys or judgments as model inputs.'))
    print('Verified 24 development items and two missing-context probes. Candidate frozen.')
if __name__=='__main__':main()
