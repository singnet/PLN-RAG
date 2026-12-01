"""Read all completed generations and frames. No inventory or auditor decisions are used."""
import re
import sys
from pathlib import Path
from evaluate import D,save,read,digest,now
sys.path.insert(0,str(D.parent/'adjustment_membership'))
from blind import build, parse_expression

def main():
    import json
    hashes={}
    for line in (D/'corpus.jsonl').read_text().splitlines():
        p=json.loads(line)['pmid']; root=D/'captures'/p
        attempt=root/read(root/'complete.json')['attempt']
        claims,other,nested={},{},[]
        for item in build(root).values():
            term=item['term']
            try:
                expr=parse_expression(term)
            except ValueError:
                expr=None
            if isinstance(expr,list) and len(expr)==3 and expr[0]=='AdjustedFor' and '$' not in term:
                claims[f'C{len(claims)+1:03}']=item
            else:
                other[f'A{len(other)+1:03}']=term
                if 'AdjustedFor' in term:nested.append(term)
        path=D/'packets'/(p+'.json')
        save(path,dict(claims=claims,other_expressions=other,nested=nested))
        for f in [root/'complete.json',attempt/'generation.json',attempt/'ingest.json',path]:hashes[str(f.relative_to(D))]=digest(f)
    save(D/'capture-seal.json',dict(utc=now(),files=hashes))
if __name__=='__main__':main()
