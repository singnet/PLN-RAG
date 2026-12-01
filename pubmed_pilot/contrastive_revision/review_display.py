"""Inspect a blinded trajectory without the program or arm label."""
from common import *
import re, sys
code=sys.argv[1]
data=rd(D/'fresh/audit-input'/(code+'.json'))
print(' '.join(f"{t['id']} {t['kind']} / {t['owner']} / {t['value']}" for t in data['targets']))
result=D/'fresh/first-pass'/(code+'.json')
if result.exists():
    j=rd(result)
    print('supported:',[(t['id'],t['paths']) for t in j['targets'] if t['paths']])
    print('errors:',[(e['ids'],e['status'],e['value'],e['reason']) for e in j['errors']])
pattern=sys.argv[2] if len(sys.argv)>2 else ''
for k,v in data['atoms'].items():
    if re.search(pattern,v,re.I): print(k,v)
