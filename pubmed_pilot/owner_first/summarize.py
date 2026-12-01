"""Offline paired scoring, including evidence sufficiency inherited from the prior challenge."""
import csv
from collections import Counter, defaultdict
from decimal import Decimal
from experiment import D,P,read,save,digest,h,now

def table(name,rows):
    with (D/name).open('w') as f:
        w=csv.DictWriter(f,rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
    design=read(D/'design.json')
    for f,v in design['files'].items():assert digest(D/f)==v
    orig=P/'adjustment_scope_challenge/scored-claims.json'
    assert digest(orig)==design['source']
    gold={r['code']:r for r in read(orig)}
    jobs=read(D/'dev/decisions.json')
    records=read(D/'dev/owner-seal.json')['records']
    owner_review=read(D/'owner-review.json')
    assert set(owner_review)==set(records)
    owner_rows=[]
    for k,review in owner_review.items():
        path=D/'dev/owners'/(k+'.json')
        assert digest(path)==records[k]
        recs=read(path)['records']
        items=[j for j in jobs if j['owner_record']==k]
        owner_rows.append(dict(key=k,pmid=gold[items[0]['code']]['pmid'],items=len(items),quality=review['quality'],note=review['note'],
                               levels=' | '.join(r['level'] for r in recs),owner_words=' | '.join(' / '.join(r['owner_words']) for r in recs)))
    table('owner-identification.tsv',owner_rows)
    ledger=[];counts=defaultdict(Counter)
    for j in jobs:
        r=gold[j['code']]
        assert j['claim']==r['claim'] and j['passages']==r['checker']['quotes']
        k=j['owner_record']
        assert k==h(j['passages']) and j['owners']==read(D/'dev/owners'/(k+'.json'))['records']
        assert j['current']['kind']==j['candidate']['kind']
        entry=dict(**j,pmid=r['pmid'],group=r['group'],edit=r['edit'],expected_paper=r['paper_supported'],expected_strict=r['strict_supported'],
            sufficient_paper=r['field_review']['report_quote'],sufficient_strict=r['field_review']['scope_quote'],source_kind=r['source_kind'],
            owner_record_quality=owner_review[k]['quality'])
        ledger.append(entry)
        for arm in ('current','candidate'):
            for readout in ('paper','strict'):
                actual=entry[arm][readout];valid=entry['expected_'+readout]
                for dim,val in [('study',r['pmid']),('error_type',r['edit']),('all','all')]:
                    counts[dim,val,r['group'],readout,arm,valid][actual]+=1
    table('scores.tsv',[dict(breakdown=dim,value=val,group=g,readout=ro,arm=a,valid=v,admitted=t['supported'],flagged=t['unsupported'],abstained=t['unresolved']) for (dim,val,g,ro,a,v),t in sorted(counts.items())])
    save(D/'paired.json',ledger)
    usage={}
    for phase in ('checker','owners','compare'):
        calls=[read(f)['usage'] for f in (D/'dev/calls'/phase).glob('*.json')]
        usage[phase]=dict(provider_responses=len(calls),usd=str(sum(Decimal(str(x['cost'])) for x in calls)))
    save(D/'usage.json',usage)
if __name__=='__main__':main()
