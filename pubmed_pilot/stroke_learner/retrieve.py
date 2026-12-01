"""Replay already captured payloads through both inherited Qdrant consumers."""
import json,sys,uuid,hashlib
from pathlib import Path
sys.path.insert(0,'/app')
from storage.vector_store import VectorStore
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
D=Path(__file__).resolve().parent;P=D.parent
def read(path):return json.loads(path.read_text())
def main():
    results={}
    for pm in ['34675015','38907183','35818308']:
        if pm=='34675015':
            source=P/'readout_transfer/previous.jsonl'
            assert hashlib.sha256(source.read_bytes()).hexdigest()==read(P/'readout_transfer/results-seal.json')['files']['previous.jsonl']
            records=next(r['records'] for r in map(json.loads,source.read_text().splitlines()) if r['pmid']==pm)
        elif pm=='38907183':
            source=P/'contrastive_generation/captures/baseline'/pm/'retrieved.json';records=read(source)
        else:
            cap=P/'analysis_scope/capture'/pm;source=cap/read(cap/'complete.json')['attempt']/'ingest.json'
            records=[dict(pln=b['accepted_atoms'],senf=b['senf'],nl=b['senf']['frames'][0]['source_text']) for b in read(source)['batches'] if b['senf']]
        db=VectorStore();db._collection='senf_stroke_learner_'+uuid.uuid4().hex;db.embed=lambda _:[1.,0.]
        key=lambda r:r['senf']['sentence_id']
        try:
            for r in records:db.store(r['nl'],r['pln'],[1.,0.],{'senf':r['senf'],'senf_branch_ids':[branch['branch_id'] for branch in r['senf']['branches']]})
            vector=sorted(db.retrieve_senf_context('study findings',len(records)),key=key)
            branch=sorted(db.retrieve_senf_branch_context('actual_root',len(records)),key=key)
            assert vector==branch==sorted(records,key=key)
            results[pm]=dict(source=str(source.relative_to(P)),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),vector_and_branch_equal=True,records=vector)
        finally:
            db.reset();db.close()
    (D/'retrieved.json').write_text(json.dumps(results,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
