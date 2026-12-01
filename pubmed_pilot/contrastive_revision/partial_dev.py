"""Read completed retrievals from an interrupted run without treating it as a complete draw."""
from common import *
from views import prev
root=D/'development'
p='38697154'
locs=[d for d in (root/'captures/revision'/p,root/'interrupted/revision'/p) if (d/'retrieved.json').exists()]
loc=next(d for d in locs if any(not rd(s)['complete'] for s in d.glob('*/ingest.json')))
f=next(s for s in loc.glob('*/ingest.json') if not rd(s)['complete'])
batches=rd(f)['batches'];tape=rd(f.parent/'generation.json')['calls']
seen={r['senf']['sentence_id']:r for r in rd(loc/'retrieved.json')}
graph=[]
for b in batches:
    if not b.get('senf'):continue
    record=seen[b['senf']['sentence_id']]
    assert record['pln']==b['accepted_atoms'] and record['senf']==b['senf']
    frames={f['frame_id']:f for f in record['senf']['frames']}
    ent={e['entity_id']:e['canonical_symbol'] for e in record['senf']['entities']}
    for a in record['pln']:
        label,body=prev.parts(a)
        if any(f['source_atom_id']==label and f['polarity'] and f['clause_role']=='fact' and not f['modality'] and prev.frame_body(f,frames,ent)==body for f in frames.values()):graph.append(a)
save(root/'interrupted-trace.json',dict(pmid=p,attempt=f.parent.name,complete=False,failed_source=batches[-1]['text_units'],reason=rd(f)['result']['error'],raw=[a for c in tape for a in c['statements']],accepted=[a for b in batches for a in b.get('accepted_atoms',[])],retrieved=graph,saved_batches=len(tape)))
