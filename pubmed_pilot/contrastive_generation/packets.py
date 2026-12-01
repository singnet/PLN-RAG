"""Build anonymous scoring packets. The scorer has no access to this local key."""
import secrets, sys
from common import *
sys.path.insert(0,str(P.parent/'PLN-RAG-scope'))
from core.statement_validation import parse_expression,render_expression
def parts(atom):
    try:
        arr=parse_expression(atom)
        if len(arr)==4 and arr[0]==':':return arr[1],render_expression(arr[2])
    except (ValueError,TypeError):pass
    return None,atom
def token(salt,text):return hashlib.sha256((salt+'|'+text).encode()).hexdigest()
def frame_body(frame,frames,entities):
    vals=[]
    for role in sorted(frame['roles'],key=lambda r:r['position']):
        f=role['filler']
        if 'entity_id' in f:val=entities.get(f['entity_id'])
        elif 'frame_id' in f:val=frame_body(frames[f['frame_id']],frames,entities)
        elif 'canonical_symbol' in f:val=f['canonical_symbol']
        else:val=f.get('value')
        if val is None:return ''
        vals.append(str(val))
    return '('+' '.join([frame['predicate_head'],*vals])+')'
def packetize(arm,p,salt):
    cap=D/'captures'/arm/p
    path=cap/rd(cap/'complete.json')['attempt']
    raw=[s for c in rd(path/'generation.json')['calls'] for s in c['statements']]
    ingest=rd(path/'ingest.json')
    accepted=[s for b in ingest['batches'] for s in b['accepted_atoms']]
    retrieved=rd(cap/'retrieved.json')
    expected={b['senf']['sentence_id']:(b['senf'],b['accepted_atoms']) for b in ingest['batches'] if b.get('senf')}
    assert expected=={r['senf']['sentence_id']:(r['senf'],r['pln']) for r in retrieved}
    graph=[];refs={}
    for r in retrieved:
        blob=r['senf'];frames={f['frame_id']:f for f in blob['frames']};entities={v['entity_id']:v['canonical_symbol'] for v in blob['entities']}
        for atom in r['pln']:
            ident,body=parts(atom)
            for f in frames.values():
                if f['source_atom_id']!=ident or f['clause_role']!='fact' or f['polarity'] is not True or f['modality']:continue
                if frame_body(f,frames,entities)!=body:continue
                span=f['clause_span'];quote=f['source_text'][span['start']:span['end']] if span else ''
                refs.setdefault(body,[]).append(dict(frame=f['frame_id'],quote=quote,roles=f['roles'],predicate=f['predicate_head']))
                graph.append(atom)
    corpus=next(r for r in map(json.loads,(D/'corpus.jsonl').read_text().splitlines()) if r['pmid']==p)
    stages={}
    for stage,atoms in [('raw',raw),('accepted',accepted),('retrieved',graph)]:
        by_body={}
        for atom in atoms:by_body.setdefault(parts(atom)[1],[]).append(atom)
        ordered=sorted(by_body,key=lambda s:token(salt,p+s))
        ids={f'a{n}':body for n,body in enumerate(ordered,1)}
        code=token(salt,p+json.dumps(ids,sort_keys=True))[:18]
        data=dict(abstract=corpus['text'],inventory=rd(D/'inventory.json')[p],atoms=ids)
        dest=D/'blind'/f'{code}.json'
        if dest.exists():assert rd(dest)==data
        else:save(dest,data)
        stages[stage]=dict(code=code,originals=by_body)
    return dict(stages=stages,refs=refs)
if __name__=='__main__':
    verify('inventory-seal.json')
    saltfile=D/'blind-salt.txt'
    if not saltfile.exists():saltfile.write_text(secrets.token_hex(32))
    keyfile=D/'private-key.json'
    key=rd(keyfile) if keyfile.exists() else {}
    for mark in sorted((D/'captures').glob('*/*/complete.json')):
        arm=mark.parent.parent.name;p=mark.parent.name
        if p not in key.get(arm,{}):
            key.setdefault(arm,{})[p]=packetize(arm,p,saltfile.read_text())
    save(keyfile,key)
