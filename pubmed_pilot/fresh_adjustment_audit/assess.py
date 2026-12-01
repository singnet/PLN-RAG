"""Run two independent assessments after every capture is sealed."""
from concurrent.futures import ThreadPoolExecutor
from evaluate import D,read,digest,main

if __name__=='__main__':
    for path,h in read(D/'capture-seal.json')['files'].items():
        assert digest(D/path)==h
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(main,('checker','reference')))
