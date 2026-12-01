"""Grade blinded trajectories as each retrieval completes; each paper/arm has one capture."""
import time,sys
from concurrent.futures import ThreadPoolExecutor
from common import *
from grade import grade
from views import make
def main():
    verify('fresh/seal.json')
    root=D/'fresh';total=3*len(rd(root/'inventory.json'));active={};errors=[]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for _ in range(540):
            make('fresh')
            for path in (root/'audit-input').glob('*.json'):
                if path.stem not in active and not (root/'first-pass'/path.name).exists():
                    active[path.stem]=pool.submit(grade,path)
            completed=len(rd(root/'key.json'))
            if completed==total and all(f.done() for f in active.values()):break
            time.sleep(10)
        for tag,job in active.items():
            try:job.result()
            except Exception as exc:errors.append([tag,str(exc)])
    if errors:raise RuntimeError(errors)
if __name__=='__main__':main()
