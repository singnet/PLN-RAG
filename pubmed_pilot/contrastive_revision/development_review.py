"""Print paired regression atoms for review and verify source batching against both prior runs."""
import re, sys
from common import *
from views import make
def main():
    make('development')
    root=D/'development';prior=P/'contrastive_generation'
    rows={}
    for k,meta in rd(root/'key.json').items():
        p=meta['pmid']
        regex={'35392499':r'HazardRatio|2\.92|4\.44|ComparedTo|unadjusted|crude',
               '38697154':r'Stratif|AdjustedFor|HazardRatio|curative_treatment|1\.16|1\.05',
               '40759939':r'Regression|AdjustedFor|[Mm]odel|time_since_death'}[p]
        inventories=rd(root/'inventory.json')[p]
        dest={}
        for arm,caproot in [('baseline',prior),('examples',prior),('revision',root)]:
            cap=caproot/'captures'/arm/p
            attempt=cap/rd(cap/'complete.json')['attempt']
            calls=rd(attempt/'generation.json')['calls'];batches=rd(attempt/'ingest.json')['batches']
            batch_order=[(b['text_units'],c['sentences']) for b,c in zip(batches,calls)]
            if arm=='baseline':order=batch_order
            else:assert order==batch_order
            if arm=='revision':
                graph={stage:meta['originals'][stage].values() for stage in meta['stages']}
            else:
                graph={stage:x['originals'].values() for stage,x in rd(prior/'private-key.json')[arm][p]['stages'].items()}
            dest[arm]={s:[a for same in groups for a in same if re.search(regex,a,re.I)] for s,groups in graph.items()}
        rows[p]=dict(source_inventory=inventories,arms=dest)
    save(root/'paired-traces.json',rows)
if __name__=='__main__':main()
