"""Align the sealed source concepts to accepted atoms without access to checker responses."""
import json, secrets
from collect import index
from run_check import D,rd,sha,save,verified,ingest,h
from search_pool import now
def main():
    verified('source-seal.json')
    assert not (D/'literal-seal.json').exists()
    choices=rd(D/'bindings.json')
    literals={};audit={};blind={};hashes={}
    for p,c in choices.items():
        source=rd(D/'inventory'/(p+'.json'))
        d=index(p)
        out=D/'precheck'/(p+'.json');save(out,d)
        a,b,v=c['owner'],c['variant'],c['value']
        term=f'(AdjustedFor {a} {v})'
        orig=next((x for x in d['expressions'] if x['term']==term),None)
        origin=('emitted_persisted' if orig and orig['frames'] and orig['accepted'] else 'emitted_raw_only' if orig and orig['raw'] else 'source_authored')
        assert c['expected_origin']==origin,(p,origin)
        literals[p]=dict(original=term,variant=f'(AdjustedFor {b} {v})',origin=origin,frame_ids=orig['frames'] if orig else [],binding_reason=c['reason'])
        audit[p]=dict(stratum=source['stratum'],finding=c['graph_finding'],
            explicit_family_frame=[{k:f[k] for k in ('expr','frame','entities','excerpt','method_references','association_references')} for f in d['adjustment_frames'] if f['expr']==['AdjustedFor',a,v]],
            stored_model_of=[f['expr'] for f in d['context_facts'] if f['expr'][0]=='ModelOf'],
            stored_hazard_ratio=[f['expr'] for f in d['context_facts'] if f['expr'][0]=='HazardRatio'],
            accepted_estimates=[e['term'] for e in d['expressions'] if e['accepted'] and e['term'].startswith('(HazardRatio ')])
        blind[p]={k:secrets.token_hex(8) for k in ('original','variant')}
        path=ingest(p)
        for f in [path,path.parent/'generation.json',D/'captures'/p/'complete.json',out]:
            hashes[str(f.relative_to(D))]=sha(f)
    save(D/'literals.json',literals);save(D/'context-audit.json',audit);save(D/'blind-ids.json',blind)
    for name in ['literals.json','context-audit.json','bindings.json','blind-ids.json','source-seal.json','scoring-seal.json','captures/protocol.json']:
        hashes[name]=sha(D/name)
    save(D/'literal-seal.json',dict(utc=now(),files=hashes))
if __name__=='__main__':main()
