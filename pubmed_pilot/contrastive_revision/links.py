"""Compute exact direct and shared-entity evidence available for each valid witness."""
from common import *
import sys
sys.path.append(str(P/'contrastive_generation'))
from evaluate import call
from concurrent.futures import ThreadPoolExecutor

def build():
    root=D/'fresh'
    for key, meta in rd(root/'key.json').items():
        resultfile=root/'audited'/(key+'.json')
        if not resultfile.exists(): continue
        judgments=rd(resultfile)
        frame_refs=meta['refs']
        packet=rd(root/'audit-input'/(key+'.json'))
        given=[]
        for target in judges(packet,judgments):
            fact=target['judgment']
            paths=[path for path in fact['paths'] if set(path)<=set(meta['stages']['retrieved'])]
            if not paths:continue
            witness=set(i for path in paths for i in path)
            frames=[f for i in witness for f in frame_refs[i]]
            def entities(frame):return {r['filler']['entity_id'] for r in frame['roles'] if 'entity_id' in r['filler']}
            entity_ids={symbol for f in frames for symbol in entities(f)}
            direct={f['quote'] for f in frames if f['quote']}
            shared={f['quote'] for fs in frame_refs.values() for f in fs if f['quote'] and (entities(f)&entity_ids)}
            quotes={f'q{i}':q for i,q in enumerate(sorted(direct|shared),1)}
            given.append(dict(target={k:v for k,v in target['source'].items() if k!='quotes'},direct=[i for i,q in quotes.items() if q in direct],excerpts=quotes))
        save(root/'link-input'/(key+'.json'),given)
def judges(packet,result):
    return [dict(source=t,judgment=next(x for x in result['targets'] if x['id']==t['id'])) for t in packet['targets']]
def one(file):
    items=rd(file);index={r['target']['id']:r for r in items}
    def validate(obj):
        assert sorted(r['id'] for r in obj['rows'])==sorted(index)
        for r in obj['rows']:
            item=index[r['id']]
            assert r['level'] in ('direct','shared','missing') and set(r['used'])<=set(item['excerpts'])
            if r['level']!='missing':assert r['used'] and (r['level']!='direct' or set(r['used'])<=set(item['direct']))
    if not items:save(D/'fresh/link-scores'/file.name,dict(rows=[]));return
    call(file.stem,[dict(role='system',content=(D/'link-instructions.txt').read_text()),dict(role='user',content=json.dumps(items,ensure_ascii=False))],'fresh/link-scores',validate)
if __name__=='__main__':
    build()
    with ThreadPoolExecutor(max_workers=12) as pool:list(pool.map(one,sorted((D/'fresh/link-input').glob('*.json'))))
