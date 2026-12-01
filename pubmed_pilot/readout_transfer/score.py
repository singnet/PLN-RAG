"""Combine sealed source targets, the accepted-fact review, and the retrieved-record audit."""
import csv
from collections import Counter
from audit import D, read, save, sha, lines
def main():
    inventory=read(D/'inventory.json')
    review=read(D/'judgments.json')
    comparison=read(D/'comparison.json')
    assert sha(D/'inventory.json')==read(D/'inventory-seal.json')['files']['inventory.json']
    assert set(review)=={t['id'] for t in inventory}
    output=[];summary={}
    for t in inventory:
        item=review[t['id']]
        assert all(item[k] in ('correct','unresolved','wrong') for k in ('previous','repaired'))
        p=t['pmid'];rows=read(D/('graph-'+p+'.json'))
        evidence=[]
        for key in item['atoms']:
            matches=[r for r in rows if r['id']==key]
            assert matches,(p,key)
            evidence.extend(matches)
        output.append({**t,**item,'frames_and_atoms':evidence})
        for group in ('all',t['stratum'],p):
            for denom in ('all_targets','recoverable'):
                if denom=='recoverable' and not item['recoverable']:continue
                counts=summary.setdefault(group,{}).setdefault(denom,Counter())
                counts['targets']+=1
                for arm in ('previous','repaired'):counts[arm+'_'+item[arm]]+=1
                counts['gains']+=int(item['previous']!='correct' and item['repaired']=='correct')
                counts['losses']+=int(item['previous']=='correct' and item['repaired']!='correct')
    save(D/'scored-targets.json',output)
    save(D/'summary.json',summary)
    with (D/'per-target.tsv').open('w') as f:
        fields=['id','pmid','stratum','owner','endpoint','stage','covariate','estimate','recoverable','previous','repaired','first_failure','reason']
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',extrasaction='ignore')
        w.writeheader();w.writerows(output)
if __name__=='__main__':main()
