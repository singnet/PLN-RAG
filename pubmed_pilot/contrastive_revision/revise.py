"""Replace the stage examples and append a stratification contrast to the prior program."""
from common import *
import sys
sys.path.insert(0, str(P.parent / 'PLN-RAG-scope'))
from core.statement_validation import validate_statements

previous = P / 'contrastive_generation'
assert sha(previous / 'program.json') == rd(previous / 'freeze.json')['files']['program.json']
program = rd(previous / 'program.json')
demos = program['nl2pln.predict']['demos']
template = demos[12]
edits = rd(D / 'examples.json')
for edit in edits:
    statements = [f'(: demo_{i} {fact} (STV 1.0 1.0))' for i, fact in enumerate(edit['terms'], 1)]
    assert not validate_statements(statements)[1]
    demo = dict(template, sentences=[edit['source']], reasoning=edit['reason'], statements=statements)
    if edit['position'] == len(demos):
        demos.append(demo)
    else:
        demos[edit['position']] = demo
assert demos[14:18] == rd(previous / 'program.json')['nl2pln.predict']['demos'][14:18]
save(D / 'program.json', program)
