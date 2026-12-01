"""Index actual stored roles and accepted facts before binding sealed meanings to literal IDs."""
from search_pool import D,P,rd,sha
from run_check import ingest,context,save
import sys
sys.path.insert(0,str(P/'adjustment_membership'))
from blind import build
def index(p):
    facts=context(ingest(p));packet=build(D/'captures'/p)
    expressions=[dict(term=x['term'],raw=bool(x['raw']),accepted=bool(x['accepted']),frames=list(x['frames'])) for x in packet.values()]
    adj=[f for f in facts if f['expr'][0]=='AdjustedFor']
    for f in adj:
        siblings=[y for y in facts if y['batch']==f['batch'] and f['entities'][0] and f['entities'][0] in y['entities']]
        f['method_references']=[y['atom'] for y in siblings if y['expr'][0]=='AnalysisModel' and y['entities'][1:2]==f['entities'][:1]]
        f['association_references']=[y['atom'] for y in siblings if y['expr'][0]=='AssessedAssociation' and y['entities'][:1]==f['entities'][:1] and y['excerpt']==f['excerpt']]
    return dict(expressions=expressions,adjustment_frames=adj,context_facts=[f for f in facts if f['expr'][0]!='AdjustedFor'])
if __name__=='__main__':
    for marker in sorted((D/'captures').glob('*/complete.json')):
        p=marker.parent.name;dst=D/'precheck'/(p+'.json')
        if not dst.exists():save(dst,index(p))
        d=rd(dst)
        print(p,[e['term'] for e in d['expressions'] if e['term'].startswith('(AdjustedFor ')])
