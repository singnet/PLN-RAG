"""Stateless blinded assessment of distinct bindings in one whole-paper trajectory."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from common import *
sys.path.append(str(P/'contrastive_generation'))
from evaluate import call

def exact(q,source):
    if not q: raise ValueError('A quotation is required')
    if q in source:return q
    found=re.search(r'\s+'.join(map(re.escape,q.split())),source)
    if not found:raise ValueError('Use an exact substring of the abstract')
    return found.group()

def grade(file):
    d=rd(file); ids=set(d['atoms']); inv={x['id'] for x in d['targets']}
    passages=list(dict.fromkeys(q for row in d['targets'] for q in row['quotes']))
    req=dict(abstract=d['source'], passages={f'p{i}':q for i,q in enumerate(passages)}, targets=[dict(row, quotes=[f'p{passages.index(q)}' for q in row['quotes']]) for row in d['targets']],atom_bodies=d['atoms'])
    def validate(obj):
        observed=[x['id'] for x in obj['targets']]
        assert len(observed)==len(inv) and set(observed)==inv,'enumerate all and only inventory targets'
        for r in obj['targets']:
            assert all(path and set(path)<=ids for path in r['paths']) and set(r['near'])<=ids
            r['quote']=exact(r['quote'],d['source'])
        for r in obj['errors']:
            assert r['ids'] and set(r['ids'])<=ids and r['status'] in ('ambiguous','unsupported')
            r['quote']=exact(r['quote'],d['source'])
    call(file.stem,[dict(role='system',content=(D/'grade-instructions.txt').read_text()),dict(role='user',content=json.dumps(req,ensure_ascii=False))],'fresh/first-pass',validate)
if __name__=='__main__':
    verify('fresh/seal.json')
    with ThreadPoolExecutor(max_workers=12) as pool:
        list(pool.map(grade,sorted((D/'fresh/audit-input').glob('*.json'))))
