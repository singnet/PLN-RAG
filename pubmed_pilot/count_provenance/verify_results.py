"""Recompute and compare the delivered outputs without rewriting container-owned captures."""
import re
from collections import Counter
from unittest.mock import patch
import report
import fresh
from shared import *

def main():
    verify()
    checked=[]
    def compare(p,obj):
        assert p.read_bytes()==(json.dumps(obj,indent=2,ensure_ascii=False)+"\n").encode(),p
        checked.append(p)
    def compare_table(p,rows):
        with p.open() as stream: old=list(csv.DictReader(stream,delimiter="\t"))
        assert [{k:str(v) for k,v in row.items()} for row in rows]==old
        checked.append(p)
    with patch.object(fresh,"save",compare):fresh.main("replay")
    with patch.object(report,"save",compare),patch.object(report,"write_tsv",compare_table):report.summarize()
    proof=read(D/'matched-pln.json')
    for stage,expected in [('fresh',(6,26)),('development',(4,16))]:
        cnt=Counter()
        for pair in proof[stage].values():
            x,y=pair['a'],pair['b']
            assert x['premises']==y['premises'] and x['queries']==y['queries']
            for q in x['queries']:
                assert bool(q['traces'])==q['expected']
                if q['expected']:assert any('source_join' in t for t in q['traces'])
                cnt[q['expected']]+=1
        assert (cnt[True],cnt[False])==expected
    assert len(list((D/'capture').glob('*/*/ingest.json')))==6
    assert sum(len(s['targets']) for s in read(D/'inventory.json')['studies'])==read(D/'totals.json')['targets']==15
    for ref in re.findall(r'\]\(([^)]+)\)',(D/'results.md').read_text()):assert (D/ref).exists(),ref
    files=[p for p in D.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='output-manifest.json']
    save(D/'output-manifest.json',dict(revision=read(D/'freeze.json')['revision'],checked_outputs=len(checked),sha256={str(p.relative_to(D)):sha(p) for p in sorted(files)}))
    print("Verified",len(checked),"recomputed outputs, six single captures, proof traces and report links.")
if __name__=='__main__':main()
