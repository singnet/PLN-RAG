"""Verify the resumed capture and separate any additional terminal-batch findings."""
from collections import Counter
import gzip
from common import *
from views import prev
def main():
    phase=D/'development';p='38697154'
    root=D/'recovery/development';cap=root/'captures/revision'/p
    if not (cap/'resume.json').exists():raise FileNotFoundError('Recovery audit is pending')
    old=phase/'captures/revision'/p
    orig=rd(cap/'resume.json');first=old/orig['archived_attempt'];new=cap/rd(cap/'complete.json')['attempt']
    old_batches=rd(first/'ingest.json')['batches'];new_batches=rd(new/'ingest.json')['batches']
    n=orig['prefix_batches']
    assert len(new_batches)==len(old_batches)==5 and n==4
    assert rd(first/'generation.json')['calls']==rd(new/'generation.json')['calls'][:n]
    assert [b['responses'] for b in new_batches[:n]]==[b['responses'] for b in old_batches[:n]]
    assert [b['text_units'] for b in new_batches]==[b['text_units'] for b in old_batches]
    refs=rd(cap/'retrieved.json')
    assert {r['senf']['sentence_id']:(r['pln'],r['senf']) for r in refs}=={b['senf']['sentence_id']:(b['accepted_atoms'],b['senf']) for b in new_batches}
    responses=[r for b in new_batches for r in b['responses']]
    msgs=json.load(gzip.open(cap/'messages.json.gz'))
    assert [r['generation_id'] for r in responses]==[m['id'] for m in msgs]
    assert len({m['id'] for m in msgs})==len(msgs)==5
    entry=dict(saved_calls=n,new_calls=len(msgs)-n,terminal_raw=rd(new/'generation.json')['calls'][-1]['statements'],terminal_accepted=new_batches[-1]['accepted_atoms'],terminal_retrieved=next(r['pln'] for r in refs if r['senf']['sentence_id']==new_batches[-1]['senf']['sentence_id']),usage={k:sum(r[k] for r in responses) for k in ['prompt_tokens','completion_tokens','provider_cost_usd']})
    save(phase/'recovery-audit.json',entry)
if __name__=='__main__':main()
