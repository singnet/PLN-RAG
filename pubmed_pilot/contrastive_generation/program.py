"""Opt-in addition to the frozen, compiled DSPy program. The original stays in place."""
from pathlib import Path
import json, hashlib, sys
D=Path(__file__).resolve().parent
BASE_SHA='98453b8d866ff0158c7850df7ebc30c733537d19a4b4558d3e85ef9e7047754e'

def build(base, destination):
    assert hashlib.sha256(base.read_bytes()).hexdigest()==BASE_SHA
    program=json.loads(base.read_text())
    demos=program['nl2pln.predict']['demos']
    for row in json.loads((D/'synthetic-examples.json').read_text()):
        statements=[f'(: demo_{i} {term} (STV 1.0 1.0))' for i,term in enumerate(row['terms'],1)]
        demos.append(dict(augmented=True,sentences=row['sentences'],context=[],
                          pln_spec='Use MeTTa facts with an STV and PointMass for reported point estimates.',
                          reasoning=row['interpretation'],statements=statements,queries=[]))
    destination.write_text(json.dumps(program,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))
