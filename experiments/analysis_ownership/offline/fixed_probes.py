"""Assemble proof-only inputs from previously inspected records and questions."""
import json
from pathlib import Path
out = Path(__file__).resolve().parent
ws = out.parent
def read(path):
    return json.loads(path.read_text())
hearing = read(ws/'contextual_exemplar_trial/development.json')['hearing']
cap = read(next((ws/'pubmed_pilot/runs/kimi-k3-dev/39718197').glob('*/ingest.json')))
records = []
for r,c in zip(hearing['batches'],cap['batches'],strict=True):
    assert r['accepted']==c['accepted_atoms']
    records.append(dict(nl=r['source'],pln=r['accepted'],senf=c['senf']))
def save(dataset, records, probes, atom_id, pos):
    (out/f'{dataset}-inputs.json').write_text(json.dumps(dict(records=records,probes=probes,
        atom_id=atom_id,pos=pos),ensure_ascii=False)+'\n')
save('hearing',records,{'positive':["Which measure was positively correlated with social support?", '(: $prf (ObservedPositiveCorrelation $measure perceived_social_support) $tv)'],
                        'negative':["Which measure did not correlate with social support?", '(: $prf (Not (ObservedCorrelation $measure perceived_social_support)) $tv)']},
     'conclusion_hearing_support_corr',0)
stroke=read(ws/'pubmed_pilot/stroke_learner/retrieved.json')['34675015']
probes={}
for tag in ('initial','comorbidity'):
    model='ischaemic_stroke_non_western_men_'+tag+'_model'
    probes[tag]=[f'What hazard ratio did the {tag} model report?',f'(: $prf (AdjustedMortalityHazardRatio {model} ischaemic_stroke_case non_western_man danish_born_man $value) $tv)']
save('stroke',stroke['records'],probes,'hr2',0)
