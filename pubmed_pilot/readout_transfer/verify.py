"""Check freezes, source offsets, non-overlap, complete capture and matched evidence."""
from datetime import datetime, timezone
from audit import D, read, lines, sha, save, compare
def main():
    freeze=read(D/'freeze.json')
    base=D.parent.parent
    pins=D.parent/'adjustment_readout/manifest.json'
    assert sha(pins)==freeze['repair_manifest']
    for f,h in read(pins)['files'].items():assert sha(base/f)==h,f
    for f,h in freeze['hashes'].items():assert sha(D/f)==h,f
    for f,h in read(D/'inventory-seal.json')['files'].items():assert sha(D/f)==h,f
    checker=D.parent/'owner_context_revision/resolve.py'
    assert sha(checker)==read(D.parent/'adjustment_readout/reference.json')['checker']
    corpus={r['pmid']:r for r in lines(D/'corpus.jsonl')}
    assert len(corpus)==6 and not (set(corpus)&set(read(D/'exclusions.json')))
    for t in read(D/'inventory.json'):
        doc=corpus[t['pmid']]['text']
        for s in t['passages']:assert s['text']==doc[s['start']:s['end']]
    stamp=datetime.fromisoformat(read(D/'inventory-seal.json')['utc']).timestamp()
    responses=[]
    for p in corpus:
        cap,=(D/'captures'/p).glob('*/ingest.json')
        assert cap.stat().st_mtime>stamp and read(cap)['text_sha256']==corpus[p]['text_sha256']
        for b in read(cap)['batches']:responses.extend(b['responses'])
    compare()
    usage=dict(responses=len(responses),provider_cost_usd=sum(r['provider_cost_usd'] for r in responses),checker_calls=0,replay_model_calls=0)
    save(D/'usage.json',usage)
    print('Verified source seals, prior exclusions, implementation and checker pins, paired retrieval and complete payload equality.')
if __name__=='__main__':main()
