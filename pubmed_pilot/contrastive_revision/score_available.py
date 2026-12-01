"""Consume blinded packets from the local capture watcher; do not regenerate trajectories."""
import time
from concurrent.futures import ThreadPoolExecutor
from grade import grade
from common import *
root=D/'fresh';verify('fresh/seal.json')
total=3*len(rd(root/'inventory.json'))
with ThreadPoolExecutor(max_workers=8) as pool:
    jobs={}
    for _ in range(540):
        for p in sorted((root/'audit-input').glob('*.json')):
            if p.name not in jobs:jobs[p.name]=pool.submit(grade,p)
        if len(jobs)==total and all(j.done() for j in jobs.values()):break
        time.sleep(8)
    failed=[]
    for k,j in jobs.items():
        try:j.result()
        except Exception as exc:failed.append([k,str(exc)])
    if failed:raise RuntimeError(failed)
