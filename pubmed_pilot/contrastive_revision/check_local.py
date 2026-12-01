"""Verify archived messages, readouts, score denominators and the optional DSPy patch."""
from common import *
import json, gzip, sys
from views import make
from summarize import main as summarize

def main():
    root=D/'fresh'; old=P/'contrastive_generation'
    verify('development/seal.json');verify('selection-rule.json');verify('fresh/seal.json');verify('fresh/judgments-seal.json')
    edits=rd(D/'examples.json');old_d=rd(old/'program.json')['nl2pln.predict']['demos']
    new_d=rd(D/'program.json')['nl2pln.predict']['demos']
    assert new_d[:12]==old_d[:12] and new_d[14:18]==old_d[14:18]
    for phase,arms in [('development',['revision']),('fresh',['baseline','previous','revision'])]:
        folder=D/phase;make(phase)
        for p in rd(folder/'inventory.json'):
            assert phase!='fresh' or p not in rd(D/'exclusions.json')
            for arm in arms:
                cap=folder/'captures'/arm/p
                if phase=='development' and not (cap/'complete.json').exists():
                    from verify_recovery import main as verify_recovery
                    verify_recovery();cap=D/'recovery/development/captures'/arm/p
                for msg in json.load(gzip.open(cap/'messages.json.gz')):
                    demos=[m['content'] for m in msg['messages'][1:-1]]
                    for edit in edits:
                        assert any(edit['source'] in item for item in demos)==(arm=='revision')
                    assert any('Poisson and linear regression models adjusted for age.' in item for item in demos)==(arm!='baseline')
    summarize()
    for entry in rd(root/'evidence.json'):
        assert not entry['correct'] or entry['originals']
        for q in entry['target']['quotes']:
            assert q in next(json.loads(line)['text'] for line in (root/'corpus.jsonl').read_text().splitlines() if json.loads(line)['pmid']==entry['pmid'])
    print('Verified frozen hashes, model prompts, source batching, retrieved frames, judgments and paired outputs.')
if __name__=='__main__':main()
