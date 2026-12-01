"""Recheck data provenance, frozen source expectations, origin labels and all paired denominators."""
from pathlib import Path
import json
from run_check import D,ROOT,P,rd,sha,verified,manifest,ingest
def main():
    for name in ('source-seal.json','literal-seal.json','evidence-seal.json','scoring-seal.json'):verified(name)
    for f,v in rd(D/'design.json')['hashes'].items():assert sha(D/f)==v
    for f,v in rd(manifest)['hashes'].items():assert sha(ROOT/f)==v
    corpus={r['pmid']:r for r in map(json.loads,(D/'corpus.jsonl').read_text().splitlines())}
    exclusions=set(rd(D/'exclusions.json'))
    assert len(corpus)==6 and not corpus.keys()&exclusions
    assert set(corpus)==set(rd(D/'literals.json'))==set(rd(D/'passage-review.json'))
    assert rd(D/'source-seal.json')['utc'] < rd(D/'literal-seal.json')['utc'] < rd(D/'evidence-seal.json')['utc'] < rd(D/'owner-seal.json')['utc']
    for p,r in corpus.items():
        inv=rd(D/'inventory'/(p+'.json'))
        assert inv['quote'] in r['text']
        assert all(q in r['text'] for q in rd(D/'evidence.json')[p])
        b=rd(ingest(p))['batches']
        assert b and all(x['parser_atoms'] and x['senf'] for x in b)
    assert len(rd(D/'scored-claims.json'))==12
    lit=rd(D/'literals.json')
    assert sum(r['origin']=='emitted_persisted' for r in lit.values())==4
    assert sum(r['origin']=='source_authored' for r in lit.values())==2
    for r in rd(D/'scored-claims.json'):
        assert r['candidate']['paper']==r['predecessor']['paper'] and r['candidate']['kind']==r['predecessor']['kind']
    print('Verified candidate hashes, six unseen PMIDs, source/evidence seals and twelve paired decisions.')
if __name__=='__main__':main()
