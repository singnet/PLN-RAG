"""Review the captured graph independently, then compare the two complete retrieved views."""
import csv, hashlib, json, sys
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'PLN-RAG-scope'))
from core.statement_validation import parse_expression
def read(p): return json.loads(p.read_text())
def lines(p):return list(map(json.loads,p.read_text().splitlines()))
def save(p,obj):p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def graph(pmid):
    path,=(D/'captures'/pmid).glob('*/ingest.json')
    out=[]
    for batch in read(path)['batches']:
        blob=batch.get('senf') or {}
        for atom in batch.get('accepted_atoms',[]):
            _,key,body,tv=parse_expression(atom)
            frames=[]
            for f in blob.get('frames',[]):
                if f['source_atom_id']!=key:continue
                span=f['clause_span'];text=f['source_text']
                frames.append(dict(id=f['frame_id'],head=f['predicate_head'],roles=f['roles'],excerpt=text[span['start']:span['end']] if span else None))
            out.append(dict(atom=atom,id=key,body=body,frames=frames))
    return out
def compare():
    old=lines(D/'previous.jsonl');new=lines(D/'repaired.jsonl')
    assert len(old)==len(new)==6
    out={}
    for a,b in zip(old,new):
        assert a['pmid']==b['pmid'] and a['skipped']==b['skipped']
        for run in (a,b):assert run['vector_sha256']==run['branch_sha256']
        assert len(a['records'])==len(b['records'])
        counts=Counter()
        extra=[]
        for l,r in zip(a['records'],b['records']):
            assert {k:v for k,v in r.items() if k!='senf_adjustments'}==l
            counts.update(batches=1,atoms=len(r['pln']),frames=len(r['senf']['frames']),roles=sum(len(f['roles']) for f in r['senf']['frames']))
            addition=r.get('senf_adjustments')
            if addition:extra.append(addition)
        out[a['pmid']]=dict(counts=dict(counts),extra=extra,skipped=a['skipped'],
                            hashes={v['arm']:dict(vector=v['vector_sha256'],branch=v['branch_sha256']) for v in (a,b)})
    save(D/'comparison.json',out)
if __name__=='__main__':
    if sys.argv[1]=='graph':
        for row in lines(D/'corpus.jsonl'):
            p=row['pmid']
            if list((D/'captures'/p).glob('*/ingest.json')):
                save(D/('graph-'+p+'.json'),graph(p))
    elif sys.argv[1]=='compare':compare()
