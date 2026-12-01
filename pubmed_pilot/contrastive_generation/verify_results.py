"""Offline integrity, prompt, scoring, and cost verification for the sealed experiment."""
from collections import Counter
import gzip
import tempfile

from check_run import main as check_captures
from common import D, P, rd, save, verify
from evaluate import validate
from packets import packetize
from program import build
from results import main as tabulate


def main():
    check_captures()
    verify('judgment-seal.json')
    key = rd(D / 'private-key.json')
    examples = rd(D / 'synthetic-examples.json')
    baseline_file = P.parent / 'PLN-RAG-scope/data/simba_canonical_pln.json'
    with tempfile.TemporaryDirectory() as scratch:
        from pathlib import Path
        regenerated = Path(scratch) / 'program.json'
        build(baseline_file, regenerated)
        assert regenerated.read_bytes() == (D / 'program.json').read_bytes()
    totals = {}
    link_differences = []
    for arm, papers in key.items():
        counts = Counter()
        for pmid, paper in papers.items():
            restored = packetize(arm, pmid, (D / 'blind-salt.txt').read_text())
            assert restored == paper
            cap = D / 'captures' / arm / pmid
            with gzip.open(cap / 'messages.json.gz', 'rt') as stream:
                import json
                calls = json.load(stream)
            for call in calls:
                messages = call['messages']
                demos = '\n'.join(m['content'] for m in messages[1:-1])
                assert len(messages) == (26 if arm == 'baseline' else 38)
                for example in examples:
                    assert (example['sentences'][0] in demos) == (arm == 'examples')
                counts['actual_prompts'] += 1
                counts['finish_' + call['finish_reason']] += 1
            for stage in paper['stages'].values():
                filename = stage['code'] + '.json'
                packet = rd(D / 'blind' / filename)
                validate(rd(D / 'blind-scores' / filename), packet)
            fn = paper['stages']['retrieved']['code'] + '.json'
            adjudications = rd(D / 'adjudicated' / fn)['targets']
            excerpts = rd(D / 'adjudicated-links' / fn)
            data = rd(D / 'blind' / fn)
            refs = paper['refs']
            # Recheck support using the final adjudication's witnesses, independently
            # of the first-pass witness set used to prepare the excerpt-only packets.
            for target, checked in zip(adjudications, excerpts):
                assert target['id'] == checked['id']
                if not target['correct']:
                    continue
                frames = [frame for idx in target['witness'] for frame in refs[data['atoms'][idx]]]
                entities = {role['filler']['entity_id'] for f in frames for role in f['roles'] if 'entity_id' in role['filler']}
                shared = [f for fs in refs.values() for f in fs if any(r['filler'].get('entity_id') in entities for r in f['roles'])]
                level = 'missing'
                for label, group in [('direct', frames), ('shared', frames + shared)]:
                    quotes = [' '.join(f['quote'].lower().split()) for f in group]
                    if all(any(cue in q for q in quotes) for cue in checked['required_source_clauses']):
                        level = label
                        break
                if level != checked['level']:
                    link_differences.append(dict(arm=arm, pmid=pmid, target=target['id'], first=checked['level'], final=level))
        totals[arm] = dict(counts)
    evaluation = {}
    for folder, packets in [('blind-scores-calls', 'blind'), ('blind-links-calls', 'blind-link-inputs')]:
        ledger = [rd(p) for p in sorted((D / folder).glob('*.json'))]
        n = len(list((D / packets).glob('*.json')))
        evaluation[folder] = dict(packets=n, responses=len(ledger), validation_redraws=len(ledger)-n,
                                  usd=sum(r['usage']['cost'] for r in ledger))
    tabulate()
    save(D / 'verification.json', dict(prompts=totals, evaluation=evaluation,
                                       final_witness_link_differences=link_differences))


if __name__ == '__main__':
    main()
