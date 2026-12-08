from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess, sys
jobs = [(paper.name, arm) for paper in sorted(Path('/saved/pubmed/fresh').iterdir()) for arm in 'AB'
        if (paper / f'{arm}.json').is_file()]
assert len(jobs) == 36
def run(job):
    with (Path('/exp') / ('log-'+'-'.join(job)+'.txt')).open('w') as log:
        result = subprocess.run([sys.executable,'/app/experiments/analysis_ownership/selector_replay.py',*job],stdout=log,stderr=subprocess.STDOUT)
    return (*job, result.returncode)
with ThreadPoolExecutor(4) as pool:
    results = list(pool.map(run, jobs))
print(results)
assert all(code == 0 for _,_,code in results)
