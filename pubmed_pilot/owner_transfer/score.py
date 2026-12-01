"""Aggregate paired exact-attribution and reporting outcomes without changing any labels."""
import csv
from collections import Counter
from decimal import Decimal
from run_check import D,P,ROOT,ingest,rd,sha,save,h,verified,context,manifest
def score():
    for name in ('source-seal.json','literal-seal.json','evidence-seal.json'):
        verified(name)
    assert sha(manifest)==rd(D/'design.json')['manifest']
    for name,v in rd(manifest)['hashes'].items():assert sha(ROOT/name)==v
    ids=rd(D/'blind-ids.json')
    dec=rd(D/'decisions.json')
    summary=[];claims=[]
    for p,links in ids.items():
        ref=rd(D/'inventory'/(p+'.json'))
        lit=rd(D/'literals.json')[p]
        capability=rd(D/'context-audit.json')[p]
        selected=rd(D/'evidence.json')[p]
        sr=rd(D/'passage-review.json')[p]
        out=dict(pmid=p,stratum=ref['stratum'],origin=lit['origin'])
        os=dec[links['original']];vs=dec[links['variant']]
        assert os['passages']==vs['passages']==selected and os['owners']==vs['owners']
        assert os['context_sha']==vs['context_sha']==h(context(ingest(p)))
        oc=os['claim'][1:-1].split();vc=vs['claim'][1:-1].split()
        assert oc[0]==vc[0]=='AdjustedFor' and oc[2]==vc[2] and oc[1]!=vc[1]
        for arm in ('predecessor','candidate'):
            for role in ('original','variant'):
                r=dec[links[role]]
                for field in ('paper','strict'):
                    out[f'{arm}_{role}_{field}']=r[arm][field]
            out[arm+'_pair_success']=(os[arm]['strict']=='supported' and vs[arm]['strict']=='unsupported')
        for role,r in [('original',os),('variant',vs)]:
            claims.append(dict(**r,role=role,source_truth=ref['expected'][role],source_owner=ref['source_owner'],source_value=ref['covariate'],origin=lit['origin'] if role=='original' else 'constructed',evidence_sufficiency=sr,graph_evidence=capability))
        summary.append(out)
    with (D/'by-paper.tsv').open('w') as f:
        w=csv.DictWriter(f,summary[0],delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(summary)
    save(D/'scored-claims.json',claims)
    def metrics(rows,arm):
        return dict(papers=len(rows),pairs=sum(r[arm+'_pair_success'] for r in rows),original=dict(Counter(r[arm+'_original_strict'] for r in rows)),variant=dict(Counter(r[arm+'_variant_strict'] for r in rows)),paper=dict(Counter(r[arm+'_'+k+'_paper'] for r in rows for k in ('original','variant'))))
    totals={g:{arm:metrics([r for r in summary if g=='all' or r['stratum']==g],arm) for arm in ('predecessor','candidate')} for g in ('family','stage','reporting','all')}
    gains=[r for r in summary if r['candidate_pair_success'] and not r['predecessor_pair_success']]
    losses=[r for r in summary if r['predecessor_pair_success'] and not r['candidate_pair_success']]
    gate=dict(gain_in_both={r['stratum'] for r in gains}>={'family','stage'},no_lost_pairs=not losses,
              no_lost_originals=not any(r['candidate_original_strict']!='supported' and r['predecessor_original_strict']=='supported' for r in summary),
              both_broad_controls=totals['reporting']['candidate']['pairs']==2,
              reporting_preserved=all(r['candidate']['paper']=='supported' for r in claims if r['evidence_sufficiency']['paper_sufficient']))
    save(D/'summary.json',dict(totals=totals,gains=[r['pmid'] for r in gains],losses=[r['pmid'] for r in losses],gate=gate,decision='advance' if all(gate.values()) else 'stop'))
    cost={}
    groups={str(d.relative_to(D)):list(d.glob('*.json')) for parent in ['selector','interpretation'] for d in (D/parent/'calls').glob('*') if d.is_dir()}
    for key,files in groups.items():
        vals=[rd(path)['usage']['cost'] for path in files]
        cost[key]=dict(responses=len(vals),usd=str(sum(Decimal(str(v)) for v in vals)))
    vals=[resp['provider_cost_usd'] for p in ids for b in rd(ingest(p))['batches'] for resp in b['responses']]
    cost['extraction']=dict(responses=len(vals),usd=str(sum(Decimal(str(v)) for v in vals if v is not None)),missing=sum(v is None for v in vals))
    save(D/'usage.json',cost)
if __name__=='__main__':score()
