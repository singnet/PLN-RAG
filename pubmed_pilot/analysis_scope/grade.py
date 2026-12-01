from scope_common import *
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
sys.path.insert(0,str(P/'sample_size_pilot'))
import evaluator as client
client.D=D
FLAGS={'positive_specific':'positive_frames','wrong_attribution':'wrong_frames','explicit_comparator_exclusion':'exclusion_frames','unscoped_adjustment':'generic_frames'}
def run(t):
    p=t['pmid'];a=read(D/'audit'/f'{p}.json');frames=a['frames']
    contrast={k:t[k] for k in ('pmid','positive','comparator','covariate')}
    symbolic={k:{n:f[n] for n in ('predicate','fillers','roles','atoms','clause','polarity','modality','frame_id')} for k,f in frames.items()}
    def valid(r):
        for flag,key in FLAGS.items():
            assert type(r[flag]) is bool and isinstance(r[key],list) and set(r[key])<=frames.keys()
            assert bool(r[key])==r[flag],flag+" requires matching frame evidence"
        for key in ('context_frames','adjustment_frames'): assert set(r[key])<=frames.keys()
        for key in ('both_analyses_identifiable','propagation_hazard'):assert type(r[key]) is bool
        assert r['reason']
    sem=client.request('semantic',p,dict(reference=contrast,accepted_atoms=a['atoms'],frames=symbolic),valid)
    ids=sorted(set(sem['adjustment_frames']+sem['generic_frames']+sem['wrong_frames']+sem['positive_frames']))
    quotes={k:frames[k]['excerpt'] for k in ids}
    def vlinks(r):
        assert sorted(j['id'] for j in r['judgments'])==ids
        for j in r['judgments']:
            assert type(j['supports_positive_scope']) is bool and (not j['supports_positive_scope'] or quotes[j['id']])
    links=client.request('citation',p,dict(reference=contrast,stored_excerpts=quotes),vlinks) if ids else {'judgments':[]}
    return dict(pmid=p,semantic=sem,links=links)
if __name__=='__main__':
    verify()
    for name,h in read(D/'scoring-freeze.json')['files'].items():assert sha(D/name)==h
    with ThreadPoolExecutor(max_workers=3) as pool:save(D/'judgments.json',list(pool.map(run,read(D/'inventory.json'))))
