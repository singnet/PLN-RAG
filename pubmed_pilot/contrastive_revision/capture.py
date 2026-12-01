"""Capture independent whole-document trajectories; observe prompts and real retrieval without altering generation."""
import asyncio, concurrent.futures, gzip, os, subprocess, sys
from common import *
sys.path.insert(0,'/app')
from scripts import capture_senf_ingest as pilot
from storage.vector_store import VectorStore
from config import get_settings
def run(phase, arm, row):
    prior=rd(P/'readout_transfer/captures/protocol.json')
    for k,v in prior['settings'].items():
        if v is not None:os.environ[k.upper()]=str(v)
    os.environ['SENF_COLLECTIVE_MODEL_HINTS']='false'
    programs = {'previous': P/'contrastive_generation/program.json', 'revision': D/'program.json'}
    if arm in programs: os.environ['CANONICAL_PLN_NL2PLN_MODULE_PATH']=str(programs[arm])
    get_settings.cache_clear()
    cfg=pilot.protocol(D/phase/'corpus.jsonl','reserved')
    assert cfg['source_sha256']==prior['source_sha256'] and cfg['packages']==prior['packages']
    settings=dict(cfg['settings'])
    if arm in programs:settings['canonical_pln_nl2pln_module_path']=prior['settings']['canonical_pln_nl2pln_module_path']
    assert settings==prior['settings']
    assert cfg['parser_program_sha256']==(sha(programs[arm]) if arm in programs else prior['parser_program_sha256'])
    out=D/phase/'captures'/arm
    out.mkdir(exist_ok=True,parents=True)
    dest=out/row['pmid']
    assert not dest.exists()
    messages=[]
    old_usage=pilot.generation_usage
    def usage(entry):
        record=old_usage(entry)
        messages.append({'id':record['generation_id'],'messages':entry['messages'],'finish_reason':entry['response'].choices[0].finish_reason,'raw_text':entry['response'].choices[0].message.content})
        return record
    pilot.generation_usage=usage
    old_reset=VectorStore.reset
    def audited_reset(db):
        try:
            if db.count:
                n=db.count
                vector=db.retrieve_senf_context(row['text'],n)
                branch=db.retrieve_senf_branch_context('actual_root',n)
                key=lambda r:r['senf']['sentence_id']
                assert sorted(vector,key=key)==sorted(branch,key=key)
            else:vector=[]
            save(dest/'retrieved.json',sorted(vector,key=lambda r:r['senf']['sentence_id']))
        finally:old_reset(db)
    VectorStore.reset=audited_reset
    try:asyncio.run(pilot.capture(row,out))
    finally:
        if dest.exists():
            with gzip.open(dest/'messages.json.gz','wt') as f:json.dump(messages,f,ensure_ascii=False)
            save(dest/'config.json',cfg)
if __name__=='__main__':
    phase = sys.argv[1]
    assert phase in ('development', 'fresh')
    verify(phase + '/seal.json')
    rows = pilot.read_corpus(D/phase/'corpus.jsonl','reserved')
    if len(sys.argv) == 4:
        run(phase, sys.argv[2], next(r for r in rows if r['pmid'] == sys.argv[3]))
    else:
        arms = ['revision'] if phase == 'development' else ['baseline', 'previous', 'revision']
        jobs = [(a,r['pmid']) for i,r in enumerate(rows) for a in arms[i%len(arms):]+arms[:i%len(arms)]]
        def one(job):
            if (D/phase/'captures'/job[0]/job[1]/'complete.json').exists(): return 0
            return subprocess.run([sys.executable,__file__,phase,*job]).returncode
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            if any(list(pool.map(one,jobs))): sys.exit(1)
