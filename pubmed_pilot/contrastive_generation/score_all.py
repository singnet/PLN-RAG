"""Process completed blind packets while the last captures finish. No extraction retries."""
import time,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from common import *
from evaluate import one
from links import build,one as link_one
def main():
    active={};done=set();failed=[]
    with ThreadPoolExecutor(max_workers=10) as pool:
        for iteration in range(450):
            subprocess.run([sys.executable,'-B',str(D/'packets.py')],check=True)
            build()
            for folder,output,fn in [('blind','blind-scores',one),('blind-link-inputs','blind-links',link_one)]:
                for p in sorted((D/folder).glob('*.json')):
                    k=(folder,p.stem)
                    if k not in done and k not in active and not (D/output/p.name).exists():active[k]=pool.submit(fn,p)
            for k,f in list(active.items()):
                if f.done():
                    try:f.result()
                    except Exception as e:failed.append((k,str(e)))
                    done.add(k);del active[k]
            complete=len(list((D/'captures').glob('*/*/complete.json')))==2*len(rd(D/'inventory.json'))
            if complete and not active:
                build()
                if all((D/'blind-links'/p.name).exists() for p in (D/'blind-link-inputs').glob('*.json')) and not failed:break
                if failed:raise RuntimeError(failed)
            time.sleep(5)
        else:raise TimeoutError('Evaluation cycle exceeded time budget')
if __name__=='__main__':main()
