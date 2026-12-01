"""Resume a transport-interrupted trajectory without redrawing its completed prefix."""
import gzip, json, sys
from types import SimpleNamespace
import capture
from common import *
from benchmark_replay import GenerationBackend, content_hash
phase,arm,p=sys.argv[1:4]
verify(phase+'/seal.json')
root=D/phase
dest=root/'captures'/arm/p
archive=dest
assert not (archive/'complete.json').exists()
capture.D=D/'recovery'
(capture.D/phase).mkdir(parents=True,exist_ok=True)
for source,copy in [(D/'program.json', capture.D/'program.json'), (root/'corpus.jsonl',capture.D/phase/'corpus.jsonl')]:
    if not copy.exists():copy.write_bytes(source.read_bytes())
    assert sha(source)==sha(copy)
dest=capture.D/phase/'captures'/arm/p
assert not dest.exists()
old,=archive.glob('*/ingest.json')
prev=rd(old); tape=rd(old.parent/'generation.json')['calls']
assert not prev['complete'] and tape and all('senf' in b for b in prev['batches'][:len(tape)])
original=GenerationBackend.generate
def resume(self,**kw):
    i=self._indices[self.phase]
    if i<len(tape):
        entry=tape[i]
        assert entry['sentences']==list(kw['sentences']) and entry['context_sha256']==content_hash(kw['context']) and entry['pln_spec_sha256']==content_hash(str(kw['pln_spec']))
        kw['live']=lambda **_:SimpleNamespace(statements=entry['statements'],queries=entry['queries'])
    return original(self,**kw)
GenerationBackend.generate=resume
row=next(r for r in capture.pilot.read_corpus(root/'corpus.jsonl','reserved') if r['pmid']==p)
capture.run(phase,arm,row)
new=dest/rd(dest/'complete.json')['attempt']
record=rd(new/'ingest.json')
assert rd(new/'generation.json')['calls'][:len(tape)]==tape
for before,after in zip(prev['batches'][:len(tape)],record['batches']):
    assert before['accepted_atoms']==after['accepted_atoms'] and not after['responses']
    after['responses']=before['responses']
    after['generation_seconds']=before['generation_seconds']
save(new/'ingest.json',record)
with gzip.open(archive/'messages.json.gz','rt') as f:old_messages=json.load(f)
with gzip.open(dest/'messages.json.gz','rt') as f:new_messages=json.load(f)
with gzip.open(dest/'messages.json.gz','wt') as f:json.dump(old_messages+new_messages,f,ensure_ascii=False)
save(dest/'resume.json',dict(utc=now(),prefix_batches=len(tape),live_responses=len(new_messages),archived_attempt=old.parent.name,first_failure=prev['result']['error']))
