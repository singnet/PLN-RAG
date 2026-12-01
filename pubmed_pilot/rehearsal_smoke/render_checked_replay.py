"""Prepare the existing matched PLN case for the independent NSDT learner smoke test."""
import hashlib
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
pilot = root.parent
sys.path.insert(0, str(pilot.parent / 'PLN-RAG-scope'))
from core.statement_validation import parse_expression

def render(owner, covariate):
    owners = {'supplementary_analysis': 'supplementary analyses',
              'adjusted_linear_regression_analysis': 'adjusted linear regression analyses'}
    labels = {'body_mass_index': 'body mass index',
              'sociodemographic_characteristic': 'sociodemographic characteristics'}
    return f"The paper reports that the {owners[owner]} adjusted for {labels[covariate]}."

def main():
    path = pilot / 'scope_followup/matched-pln.json'
    data = json.loads(path.read_text())
    paper = next(row for row in map(json.loads, (pilot/'analysis_scope/corpus.jsonl').read_text().splitlines()) if row['pmid']==data['pmid'])
    arms = {}
    ancestry = []
    for name, arm in data['arms'].items():
        replay = []
        assert [o['proof'] for o in arm['outcomes']] == [True, False, True]
        for outcome in arm['outcomes']:
            if not outcome['proof']:
                assert not outcome['traces']
                continue
            trace, = outcome['traces']
            _, proof, claim, _ = parse_expression(trace)
            assert claim == parse_expression(outcome['query'])[2] and claim[0] == 'ReportsAdjustment'
            assert proof[0] == parse_expression(data['rule'])[1]
            owner, covariate = claim[1:]
            premise, = [p for p in arm['premises'] if parse_expression(p['fact'])[1] == proof[1]]
            assert parse_expression(premise['fact'])[2] == ['AdjustedFor', owner, covariate]
            assert premise['excerpt'] and premise['excerpt'] in paper['text']
            replay.append(render(owner, covariate))
            ancestry.append(dict(arm=name,pmid=data['pmid'],sentence=replay[-1],premise=premise,source=trace))
        arms[name] = replay
    assert arms['senf'] == arms['typed_triple'] and len(arms['senf']) == 2
    (root/'rehearsal.txt').write_text('\n'.join(arms['senf'])+'\n')
    (root/'trace.json').write_text(json.dumps(dict(matched_trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),rule=data['rule'],source_papers=1,distinct_sentences=2,arms=arms,ancestry=ancestry),indent=2)+'\n')
    print('Verified and rendered two proved claims per arm from one paper.')
if __name__ == '__main__':
    main()
