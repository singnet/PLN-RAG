"""Summarize the two frozen readouts and separately recorded claim-level field checks."""
import csv
from collections import Counter,defaultdict
from decimal import Decimal
from challenge import D,prior,projection,read,save,verify

def main():
    verify()
    key=read(D/'key.json')
    jobs={r['code']:r for r in read(D/'requests.json')}
    notes=read(D/'field-review.json')
    assert jobs.keys()==key.keys()==notes.keys()
    rows=[];counts=defaultdict(Counter)
    for code,k in key.items():
        term=jobs[code]['claim']
        r=read(D/'checker'/(code+'.json'))
        prior.validate('checker',r,dict(abstract=jobs[code]['abstract']))
        review=notes[code]
        assert set(review)=={'report_quote','scope_quote','owner','kind','note'}
        assert all(type(review[f]) is bool for f in ('report_quote','scope_quote','owner','kind'))
        span=any(f['excerpt'] for f in k['frame'].values())
        outcome=dict(paper=projection(r,term),strict=r['status'])
        group=k['group']
        rows.append(dict(code=code,claim=term,**k,checker=r,field_review=review,readouts=outcome,excerpt_admits=span))
        pop='natural_errors' if group=='natural_error' else 'challenge'
        for name in outcome:
            truth=k[name+'_supported']
            typ='original' if group=='original' else ('valid_variant' if truth else 'unsupported_variant') if group=='constructed' else ('valid_natural' if truth else 'unsupported_natural')
            for method,decision in [('checker',outcome[name]),('excerpt','supported' if span else 'unsupported')]:
                for dim,val in [('all','all'),('paper',k['pmid']),('edit',k['edit'])]:
                    metric=counts[pop,dim,val,name,method,typ]
                    metric['n']+=1;metric[decision]+=1
    save(D/'scored-claims.json',rows)
    with (D/'scores.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['population','breakdown','value','readout','method','claim_group','n','admitted','flagged','abstained'])
        for labels,m in sorted(counts.items()):
            w.writerow([*labels,m['n'],m['supported'],m['unsupported'],m['unresolved']])
    with (D/'field-scores.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        fields=['report_quote','scope_quote','owner','kind']
        w.writerow(['group','breakdown','value','n',*fields])
        for group in ['original','constructed','natural_error']:
            for dim in ['all','pmid','edit']:
                groups=defaultdict(list)
                for row in rows:
                    if row['group']==group:groups[row.get(dim,'all')].append(row)
                for val,items in groups.items():w.writerow([group,dim,val,len(items),*[sum(r['field_review'][f] for r in items) for f in fields]])
    for pid in {r['pair'] for r in rows}:
        a,b=[r for r in rows if r['pair']==pid and r['group']!='natural_error']
        assert a['frame']==b['frame'] and jobs[a['code']]['abstract']==jobs[b['code']]['abstract']
    uses=[read(p)['usage'] for p in (D/'calls/checker').glob('*.json')]
    save(D/'usage.json',dict(responses=len(uses),unique_requests=len(jobs),usd=str(sum(Decimal(str(x['cost'])) for x in uses)),prompt_tokens=sum(x['prompt_tokens'] for x in uses),completion_tokens=sum(x['completion_tokens'] for x in uses)))
if __name__=='__main__':main()
