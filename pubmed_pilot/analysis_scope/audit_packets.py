from scope_common import *
sys.path.insert(0,str(P/'count_provenance'))
from shared import link,values,project,EXP
from core.statement_validation import parse_expression

def main():
    verify()
    for target in read(D/'inventory.json'):
        pmid=target['pmid'];root=D/'capture'/pmid
        attempt=root/read(root/'complete.json')['attempt']
        trace=read(attempt/'ingest.json');tape=read(attempt/'generation.json')
        assert trace['complete'] and trace['pmid']==pmid==tape['metadata']['pmid']
        assert trace['text_sha256']==target['text_sha256']==tape['metadata']['text_sha256']
        frames={};atoms={};stages=[];missing=0
        for i,b in enumerate(trace['batches'],1):
            refs={}
            for j,atom in enumerate(b['accepted_atoms'],1):
                key=f'{i}.{j}';atoms[key]=atom;refs.setdefault(parse_expression(atom)[1],[]).append(key)
            stages.append(dict(batch=i,text=b['text_units'],generated=[s for c in tape['calls'][b['generation_start']:b['generation_stop']] for s in c['statements']],
                               parsed=b['parser_atoms'],accepted=b['accepted_atoms'],rejected=b['reasoner_rejected']))
            old=b.get('senf')
            if old is None:missing+=1;continue
            assert old==project(old,b,EXP)
            for j,f in enumerate(old['frames'],1):
                frames[f'F{i}.{j}']=dict(predicate=f['predicate_head'],fillers=values(f,old),roles=[r['name'] for r in f['roles']],
                       atoms=refs.get(f['source_atom_id'],[]),clause=f['clause_role'],polarity=f['polarity'],modality=f['modality'],
                       frame_id=f['frame_id'],context=f['context'],source_span=f['clause_span'],excerpt=link(f,old))
        save(D/'audit'/f'{pmid}.json',dict(pmid=pmid,contrast=target,stages=stages,atoms=atoms,frames=frames,missing_payloads=missing))
if __name__=='__main__':main()
