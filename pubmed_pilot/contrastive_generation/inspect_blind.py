from common import *
import sys,re
docs={r['text']:r['pmid'] for r in map(json.loads,(D/'corpus.jsonl').read_text().splitlines())}
rows={}
for path in sorted((D/'blind').glob('*.json')):
    data=rd(path);p=docs[data['abstract']];by=rows.setdefault(p,{})
    for k,body in data['atoms'].items():
        by.setdefault(body,[]).append(path.stem[:4])
for p,bodies in rows.items():
    if len(sys.argv)>1 and p not in sys.argv[1:]:continue
    print(p)
    for body,views in bodies.items():
        if re.search(r'adjust|hazard|control.*for|covariat|regress|familymember|stratif|matching|potential_confound|baseline_diff',body,re.I):
            print(','.join(views),body)
