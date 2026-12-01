"""Actual store write and both native retrieval calls in the selected revision."""
import hashlib, json, sys, time, uuid
from pathlib import Path
sys.path.insert(0, '/app')
from core.parser import ParseResult
from core.senf.features import FeatureBatch
from core.service import PLNRAGService
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
from storage.vector_store import VectorStore

D=Path(__file__).resolve().parent
arm=sys.argv[1]
assert arm in ('previous','repaired')
load=lambda p:json.loads(p.read_text())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior=load(D/'captures/protocol.json')['source_sha256']
repair=load(D.parent/'adjustment_readout/manifest.json')['files']
for p,h in prior.items():
    assert digest(Path('/app')/p)==(repair.get('PLN-RAG-scope/'+p,h) if arm=='repaired' else h),p
if arm=='repaired':
    for path,h in repair.items():assert digest(Path('/app')/Path(path).relative_to('PLN-RAG-scope'))==h
for corpus in map(json.loads,(D/'corpus.jsonl').read_text().splitlines()):
    pmid=corpus['pmid']
    root=D/'captures'/pmid
    deadline=time.monotonic()+600
    while not list(root.glob('*/ingest.json')) and time.monotonic()<deadline:
        time.sleep(2)
    paths=list(root.glob('*/ingest.json'))
    assert len(paths)==1,pmid
    capture=load(paths[0])
    assert capture['text_sha256']==corpus['text_sha256']
    db=VectorStore()
    db._collection='senf_transfer_'+uuid.uuid4().hex
    db.embed=lambda _:[1.0,0.0]
    parser=CanonicalSENFPLNParser()
    service=object.__new__(PLNRAGService)
    service._parser=parser
    expected={}
    skipped=[]
    try:
        for i,b in enumerate(capture['batches']):
            atoms=b.get('accepted_atoms',[])
            old=b.get('senf')
            if not old:
                skipped.append({'batch':i+1,'accepted':atoms,'generation_calls':b.get('generation_stop',0)-b.get('generation_start',0)})
                continue
            text=' '.join(b['text_units'])
            key=old['sentence_id']
            event=ParseResult(parser_state=(key,text,FeatureBatch.empty()))
            args=[event,atoms]
            if arm=='repaired':args.append(corpus['text'])
            metadata, prepared=service._prepare_parser_ingest(*args)
            assert prepared and metadata['senf']==old,key
            expected[key]=(atoms,text,old)
            db.store(text,atoms,[1.0,0.0],metadata=metadata)
        def ordered(items):return sorted(items,key=lambda r:r['senf']['sentence_id'])
        vector=ordered(db.retrieve_senf_context('model adjustment',len(expected))) if expected else []
        branch=ordered(db.retrieve_senf_branch_context('actual_root',len(expected))) if expected else []
        assert vector==branch and len(vector)==len(expected)
        for record in vector:
            assert parser._validated_recalled_senf(record)
            assert (record['pln'],record['nl'],record['senf'])==expected[record['senf']['sentence_id']]
        def hash_records(rows):return hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        print(json.dumps(dict(pmid=pmid,arm=arm,complete=capture['complete'],skipped=skipped,
                              vector_sha256=hash_records(vector),branch_sha256=hash_records(branch),records=vector),ensure_ascii=False,sort_keys=True))
    finally:
        db.reset()
        db.close()
