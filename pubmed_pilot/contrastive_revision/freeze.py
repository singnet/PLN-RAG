"""Bind the dev conclusions and source-only fresh inventory to the three programs."""
import sys
from common import *
old=P/'contrastive_generation'
def fresh():
    verify('development/seal.json');verify('selection-rule.json')
    assert (D/'development/report.md').is_file() and len(rd(D/'development/prefreeze-paired-traces.json'))==3
    assert not (D/'fresh/captures').exists() and not (D/'fresh/seal.json').exists()
    paths=['development/seal.json','development/prefreeze-paired-traces.json','development/report.md','selection-rule.json','protocol.md',
           'select_papers.py','inventory.py','examples.json','program.json','capture.py','views.py','grade.py','grade-instructions.txt',
           'links.py','link-instructions.txt','summarize.py','run.sh','fresh/inventory.json','fresh/corpus.jsonl','fresh/screening.json',
           '../contrastive_generation/freeze.json','../contrastive_generation/program.json']
    paths += [str(f.relative_to(D)) for f in sorted((D/'pools').glob('*.json'))]
    prior=rd(old/'freeze.json')
    save(D/'fresh/seal.json',dict(utc=now(),commit=BASE,programs={'baseline':prior['capture']['parser_program_sha256'],'previous':sha(old/'program.json'),'revision':sha(D/'program.json')},generation=prior['model_kwargs'],model=prior['capture']['settings']['openai_model'],image='sha256:4ff0a1c4069ceaeb20460f7ca6981454c7ac59fda6e88ead5a8d7f40520f67aa',active_analysis_scope_hint=True,collective_hint=False,files={f:sha(D/f) for f in paths}))
if __name__=='__main__':fresh()
