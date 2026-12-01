"""Resolve whitespace-normalized quotations against source; retain verbatim offsets in the audit."""
import re
from evaluate import *
repairs=[]
for p in sorted((D/'blind').glob('*.json')):
    dest=D/'blind-scores'/p.name
    if dest.exists():continue
    d=rd(p)
    for callfile in reversed(sorted((D/'blind-scores-calls').glob(p.stem+'-*.json'))):
        response=rd(callfile)['choices'][0]
        if response['finish_reason']!='stop':continue
        result=json.loads(response['message']['content'])
        changes=[]
        for row in result['targets']+result['assertions']:
            for i,q in enumerate(row['quotes']):
                if q in d['abstract']:continue
                pat=r'\s+'.join(map(re.escape,q.split()))
                hits=list(re.finditer(pat,d['abstract']))
                if hits and len({m[0] for m in hits})==1:
                    row['quotes'][i]=hits[0][0]
                    changes.append(dict(received=q,start=hits[0].start(),end=hits[0].end(),exact=hits[0][0]))
        try:validate(result,d)
        except Exception:continue
        save(dest,result);repairs.append(dict(packet=p.stem,response=callfile.name,changes=changes));break
if repairs:
    dest=D/'quote-repairs.json'
    save(dest,(rd(dest) if dest.exists() else [])+repairs)
