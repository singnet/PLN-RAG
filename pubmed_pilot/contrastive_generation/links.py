"""Blind assessment of passage coverage, independent of semantic correctness."""
import json,sys
from concurrent.futures import ThreadPoolExecutor
from common import *
from evaluate import call
INSTRUCTIONS="""Assess the supplied target using only the numbered stored excerpts for that target. Does this set establish the specific model owner, variable/class or exact stage, contrast, endpoint and point estimate to the extent required by that target? A roster alone cannot establish adjustment. Returning a number in a CI is insufficient. A reference to 'the HR' without a recoverable antecedent is insufficient. direct means the direct witness excerpts suffice; shared means only the union with an explicit shared-entity frame's excerpts suffices; missing means neither suffices. Off-topic text in the same batch is unavailable. Return JSON {"rows":[{"id":"T01","level":"direct|shared|missing","used":["q1"],"reason":"short why"}]}. Cite only existing excerpt IDs for that target, and at least one for positive judgments."""
def build():
    key=rd(D/'private-key.json')
    for side in key.values():
        for p,bundle in side.items():
            code=bundle['stages']['retrieved']['code']
            sfile=D/'blind-scores'/(code+'.json')
            if not sfile.exists():continue
            data=rd(D/'blind'/(code+'.json'))
            ref=bundle['refs'];all_frames=[f for fs in ref.values() for f in fs]
            inputs=[]
            for t,j in zip(data['inventory'],sorted(rd(sfile)['targets'],key=lambda x:x['id'])):
                assert t['id']==j['id']
                witness=[f for a in j['witness'] for f in ref.get(data['atoms'][a],[])]
                direct={f['quote'] for f in witness if f['quote']}
                # Only explicit entities within the witness, with dataset-scoped SENF IDs.
                ids={r['filler']['entity_id'] for f in witness for r in f['roles'] if 'entity_id' in r['filler']}
                related={f['quote'] for f in all_frames if f['quote'] and any(r['filler'].get('entity_id') in ids for r in f['roles'])}
                quotes={f'q{i}':q for i,q in enumerate(sorted(direct|related),1)}
                inputs.append(dict(target={k:v for k,v in t.items() if k!='quotes'},excerpts=quotes,direct=[k for k,v in quotes.items() if v in direct]))
            save(D/'blind-link-inputs'/(code+'.json'),dict(rows=inputs))
def one(p):
    data=rd(p)
    def validate(out):
        assert sorted(r['id'] for r in out['rows'])==sorted(r['target']['id'] for r in data['rows'])
        items={r['target']['id']:r for r in data['rows']}
        for r in out['rows']:
            item=items[r['id']]
            assert r['level'] in ('direct','shared','missing') and set(r['used'])<=set(item['excerpts'])
            if r['level']!='missing':assert r['used']
            if r['level']=='direct':assert set(r['used'])<=set(item['direct'])
    call(p.stem,[dict(role='system',content=INSTRUCTIONS),dict(role='user',content=json.dumps(data,ensure_ascii=False))],'blind-links',validate)
if __name__=='__main__':
    build()
    with ThreadPoolExecutor(max_workers=8) as ex:list(ex.map(one,sorted((D/'blind-link-inputs').glob('*.json'))))
