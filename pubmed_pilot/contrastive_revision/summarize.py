"""Decode sealed judgments and compare exact target identities in each paper."""
import csv
from collections import Counter
from itertools import combinations
from common import *
arms=['baseline','previous','revision']
def export(path,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w') as out:
        writer=csv.DictWriter(out,fieldnames=fields,delimiter='\t',lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
def main():
    root=D/'fresh'
    verify('fresh/seal.json')
    verify('fresh/judgments-seal.json')
    key=rd(root/'key.json')
    assert len(key)==3*len(rd(root/'inventory.json'))
    scores={};evidence=[];errors=[];by_paper=[];paired=[]
    for code,k in key.items():
        a,p=k['arm'],k['pmid']
        data=rd(root/'audit-input'/(code+'.json'));judged=rd(root/'audited'/(code+'.json'))
        links={r['id']:r for r in rd(root/'final-links'/(code+'.json'))['rows']}
        target_index={r['id']:r for r in data['targets']}
        for stage,ids in k['stages'].items():
            g=set(ids);found=set();types=Counter();errset=set();direct=set();shared=set()
            for r in judged['targets']:
                one=target_index[r['id']];paths=[path for path in r['paths'] if set(path)<=g]
                if paths:found.add(r['id']);types[one['kind']]+=1
                ref=links.get(r['id'],{}) if stage=='retrieved' and paths else {}
                if ref.get('level')=='direct':direct.add(r['id'])
                if ref.get('level')=='shared':shared.add(r['id'])
                witnesses=list(dict.fromkeys(t for x in paths for t in x)) or [i for i in r.get('near',[]) if i in g]
                evidence.append(dict(pmid=p,arm=a,stage=stage,id=r['id'],target=one,correct=bool(paths),reason=r['reason'],source_quote=r['quote'],originals=[v for i in witnesses for v in k['originals'][stage][i]],link=ref))
            for r in judged['errors']:
                if not set(r['ids'])<=g:continue
                identity=r.get('identity',r['owner']+'|'+r['value']+'|'+r['error'])
                if r['status']=='unsupported':errset.add(identity)
                errors.append(dict(pmid=p,arm=a,stage=stage,**r,originals=[v for i in r['ids'] for v in k['originals'][stage][i]]))
            scores[p,a,stage]=dict(found=found,errors=errset,direct=direct,linked=direct|shared)
            by_paper.append(dict(pmid=p,arm=a,stage=stage,targets=len(target_index),correct=len(found),unsupported=len(errset),**({'direct':len(direct),'direct_or_shared':len(direct|shared)} if stage=='retrieved' else {}),**types))
    for p,items in rd(root/'inventory.json').items():
        kinds={x['kind'] for x in items}
        for stage in ['raw','accepted','retrieved']:
            for a,b in combinations(arms,2):
                u,v=scores[p,a,stage],scores[p,b,stage]
                for kind in sorted(kinds|{'all'}):
                    f={x['id'] for x in items if kind in ('all',x['kind'])}
                    before=u['found']&f;after=v['found']&f
                    paired.append(dict(pmid=p,stage=stage,distinction=kind,comparator=a,candidate=b,opportunities=len(f),correct_before=len(before),correct_after=len(after),gains=','.join(sorted(after-before)),losses=','.join(sorted(before-after)),available_to_fix=len(f-before)))
    export(root/'per-paper.tsv',sorted(by_paper,key=lambda x:(x['pmid'],arms.index(x['arm']),x['stage'])))
    export(root/'paired.tsv',paired);save(root/'evidence.json',evidence);save(root/'errors.json',errors)
    costs={}
    for p,vs in rd(root/'usage.json').items():
        for a,r in vs.items():
            c=costs.setdefault(a,Counter())
            c.update({k:v for k,v in r.items() if isinstance(v,(int,float))})
    save(root/'aggregate-generation-usage.json',costs)
if __name__=='__main__':main()
