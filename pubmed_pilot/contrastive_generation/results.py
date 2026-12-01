"""Decode already sealed judgments and produce paired counts and exact atom-level changes."""
import csv
from collections import Counter
from common import *
def view(bundle,stage):
    section=bundle['stages'][stage];name=section['code']+'.json'
    data=rd(D/'blind'/name);review=rd(D/'adjudicated'/name)
    def originals(ids):
        return list(dict.fromkeys(a for k in ids for a in section['originals'][data['atoms'][k]]))
    link={r['id']:r for r in rd(D/'adjudicated-links'/name)} if stage=='retrieved' else {}
    targets={r['id']:{**r,'atoms':originals(r['witness']), 'link':link.get(r['id'])} for r in review['targets']}
    errors={k:{**e,'atoms':originals(e['ids'])} for k,e in review['binding_errors'].items()}
    return targets,errors,data,review
def counterpart(p,key,terms):
    if key.startswith('cancer-site'):parts=['(AdjustedFor','cancer_site','matchingvariable']
    elif key=='curative-treatment-as-covariate':parts=['(StratifiedBy']
    else:parts=['(HazardRatio','(AdjustedHazardRatio']
    return [a for body,atoms in terms.items() if any(w.lower() in body.lower() for w in parts) and
            (not key.startswith('initial-stage') or key.rsplit('-',1)[1] in body) and
            (not key.startswith('cancer-site') or 'cancer_site' in body) for a in atoms][:6]
def main():
    verify('judgment-seal.json')
    key=rd(D/'private-key.json');inv=rd(D/'inventory.json')
    stats=[];pairs=[];changes=[];assertions=[]
    for p,items in inv.items():
        for stage in ('raw','accepted','retrieved'):
            views={side:view(key[side][p],stage) for side in ('baseline','examples')}
            counts=Counter()
            for target in items:
                k=target['id'];b=views['baseline'][0][k];v=views['examples'][0][k]
                pair=dict(pmid=p,stage=stage,target=target,baseline=b,examples=v)
                pairs.append(pair)
                counts['targets']+=1;counts['baseline_correct']+=b['correct'];counts['examples_correct']+=v['correct']
                counts['gained']+=v['correct'] and not b['correct'];counts['lost']+=b['correct'] and not v['correct']
                change=[]
                if b['correct']!=v['correct']:change.append('recovered' if v['correct'] else 'lost')
                if stage=='retrieved':
                    for side,r in [('baseline',b),('examples',v)]:
                        if r['correct'] and r['link']['level']!='missing':
                            counts[side+'_linked']+=1
                            counts[side+'_'+r['link']['level']]+=1
                    if b['link']['level']!=v['link']['level']:
                        change.append('excerpt '+b['link']['level']+' → '+v['link']['level'])
                if change:changes.append(dict(pmid=p,stage=stage,id=k,change=', '.join(change),passages=target['quotes'],baseline=b['atoms'],examples=v['atoms'],baseline_link=b['link'],examples_link=v['link']))
            for side,(_,e,packet,review) in views.items():
                counts[side+'_unsupported']=len(e)
                for err in e.values():counts[side+'_'+err['error']]+=1
                assertions.append(dict(pmid=p,stage=stage,arm=side,atoms=packet['atoms'],initial_scope_partition=review['assertions'],off_topic=review['off_topic'],adjudicated_binding_errors=e,uncertain=review['uncertain'],notes=review['notes']))
            be,ve=views['baseline'][1],views['examples'][1]
            counts['new_errors']=len(ve.keys()-be.keys());counts['removed_errors']=len(be.keys()-ve.keys())
            for k in sorted(be.keys()^ve.keys()):
                e=be.get(k) or ve[k]
                changes.append(dict(pmid=p,stage=stage,id=k,change='unsupported addition' if k in ve else 'unsupported removed',passages=e['quotes'],
                  baseline=be[k]['atoms'] if k in be else counterpart(p,k,key['baseline'][p]['stages'][stage]['originals']),
                  examples=ve[k]['atoms'] if k in ve else counterpart(p,k,key['examples'][p]['stages'][stage]['originals'])))
            stats.append(dict(pmid=p,stage=stage,**counts))
    save(D/'scored-targets.json',pairs);save(D/'assertion-audit.json',assertions);save(D/'changes.json',changes)
    fields=['pmid','stage','targets','baseline_correct','examples_correct','gained','lost','baseline_unsupported','examples_unsupported','new_errors','removed_errors','baseline_linked','examples_linked','baseline_direct','examples_direct','baseline_shared','examples_shared']
    with (D/'per-paper.tsv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',extrasaction='ignore');w.writeheader()
        for r in stats:w.writerow({k:r.get(k,0) if 'linked' not in k and 'direct' not in k and 'shared' not in k or r['stage']=='retrieved' else '' for k in fields})
    save(D/'metrics.json',stats)
    # Preserve every raw-to-accepted spelling separately in the machine-readable and readable appendix.
    with (D/'changes.md').open('w') as f:
        f.write('# Paired changes on sealed source targets\n\nEach block gives the verbatim source, original statement IDs and exact expressions. For removed or added errors, the other arm lists its nearest expression or an empty list. Excerpt changes refer to the stored witness set.\n')
        for r in changes:
            f.write(f"\n## PMID {r['pmid']} · {r['stage']} · {r['id']} · {r['change']}\n\n")
            for q in r['passages']:f.write('> '+q+'\n\n')
            for arm in ('baseline','examples'):
                f.write('**'+arm.title()+'**\n\n');f.write('\n'.join('- `'+a+'`' for a in r[arm])+'\n\n' if r[arm] else 'No corresponding assertion.\n\n')
                link=r.get(arm+'_link')
                if link:f.write('Stored support: '+link['level']+'.\n\n')
if __name__=='__main__':main()
