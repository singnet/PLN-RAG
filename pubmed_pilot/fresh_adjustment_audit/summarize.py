"""Join sealed, read-only captures to checker decisions and independent source scores."""
import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal
from evaluate import D,now,read,save,digest
from packets import build

def dollars(x):
    return str(sum((Decimal(str(v)) for v in x if v is not None), Decimal(0)))

def main():
    for path,expected in read(D/'capture-seal.json')['files'].items():assert digest(D/path)==expected
    ref_seal=read(D/'inventory-seal.json')
    sources={r['pmid']:r['text'] for r in map(json.loads,(D/'corpus.jsonl').read_text().splitlines())}
    rows=[];ledger=[];targets=[];cost={};usage=[];stages=[]
    for p,abstract in sources.items():
        assert digest(D/'inventory'/(p+'.json'))==ref_seal['files'][p]
        packet=read(D/'packets'/(p+'.json'))
        rs=read(D/'reference'/(p+'.json'))
        assert len(rs['rows'])==len(packet['claims'])
        exact=set();exact_stored=set()
        prior=read(D/'captures'/p/'complete.json')
        ingest=read(D/'captures'/p/prior['attempt']/'ingest.json')
        assert ingest['complete']
        for batch in ingest['batches']:
            usage.extend(batch['responses'])
        stages.append(dict(pmid=p,batches=len(ingest['batches']),no_parsed_atoms=sum(not b['parser_atoms'] for b in ingest['batches']),missing_senf=sum(not b['senf'] for b in ingest['batches']),nested_outside=packet['nested']))
        groups=Counter()
        for ref in rs['rows']:
            cid=ref['id'];claim=packet['claims'][cid]
            check=read(D/'checker'/(p+'-'+cid+'.json'))
            span=any(f['excerpt'] for f in claim['frames'].values())
            groups['claims']+=1
            groups['ref_'+ref['status']]+=1
            if ref['status']=='unsupported':
                for cat in ('wrong_owner','unsupported_member'):
                    if ref[cat]:groups[cat]+=1
                if not ref['wrong_owner'] and not ref['unsupported_member']:groups['other_unsupported']+=1
            for method,status in [('checker',check['status']),('span','supported' if span else 'unsupported')]:
                if status=='unresolved':groups[method+'_abstained']+=1
                if ref['status']=='unsupported' and status=='supported':groups[method+'_false_admit']+=1
                if ref['status']=='supported' and status=='unsupported':groups[method+'_false_flag']+=1
            exact.update(ref['targets'])
            if claim['frames']:exact_stored.update(ref['targets'])
            ledger.append(dict(pmid=p,id=cid,term=claim['term'],frames=claim['frames'],raw=bool(claim['raw']),accepted=bool(claim['accepted']),span_admit=span,checker=check,reference=ref))
        originals={i['term']:i for i in build(D/'captures'/p).values()}
        alternatives=defaultdict(list)
        for a in rs['alternate']:
            terms=[packet['other_expressions'][k] for k in a['ids']]
            alternatives[a['target']].append(dict(terms=terms,accepted=all(originals[t]['accepted'] for t in terms),reason=a['reason']))
        for t in read(D/'inventory'/(p+'.json'))['targets']:
            tid=t['id'];alternates=alternatives[tid]
            stored=tid in exact_stored
            any_saved=stored or any(a['accepted'] for a in alternates)
            groups['source_targets']+=1
            groups['omitted_exact_stored']+=int(not stored)
            groups['omitted_all_accepted']+=int(not any_saved)
            targets.append(dict(pmid=p,**t,exact_emitted=tid in exact,exact_stored=stored,alternate=alternates,omitted_all_accepted=not any_saved))
        rows.append(dict(pmid=p,**groups))
    fields=['pmid','claims','ref_supported','ref_unsupported','ref_unresolved','wrong_owner','unsupported_member','other_unsupported','checker_false_admit','span_false_admit','checker_false_flag','span_false_flag','checker_abstained','span_abstained','source_targets','omitted_exact_stored','omitted_all_accepted']
    with (D/'by-paper.tsv').open('w') as f:
        w=csv.DictWriter(f,fields,delimiter='\t',restval=0,lineterminator='\n');w.writeheader();w.writerows(rows)
    for stage in ('inventory','checker','reference','extraction'):
        if stage=='extraction':
            stats=usage;costs=[x.get('provider_cost_usd') for x in stats]
        else:
            stats=[read(f)['usage'] for f in sorted((D/'calls'/stage).glob('*.json'))]
            costs=[x.get('cost') for x in stats]
        cost[stage]=dict(calls=len(stats),usd=dollars(costs),missing_cost=costs.count(None),
            prompt_tokens=sum(x.get('prompt_tokens') or 0 for x in stats),completion_tokens=sum(x.get('completion_tokens') or 0 for x in stats))
    save(D/'claims.json',ledger);save(D/'target-coverage.json',targets);save(D/'cost.json',cost);save(D/'capture-coverage.json',stages)
if __name__=='__main__':main()
