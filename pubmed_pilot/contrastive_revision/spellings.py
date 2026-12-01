"""Map literal witnesses across raw and canonically singularized spellings only."""
import itertools,re,subprocess
from common import *
source=subprocess.check_output(['git','-C',str(P.parent/'PLN-RAG-scope'),'show',BASE+':core/symbol_normalization.py'],text=True)
pinned={}
exec(compile(source,'pinned/symbol_normalization.py','exec'),pinned)
def same(a,b):
    def tokens(body):
        return re.findall(r'[()]|[^()\s]+',body)
    x,y=tokens(a),tokens(b)
    if len(x)!=len(y):return False
    for i,(left,right) in enumerate(zip(x,y)):
        if left==right:continue
        if i==0 or x[i-1]=='(' or not re.fullmatch(r'[a-z][a-z0-9_]*',left) or not re.fullmatch(r'[a-z][a-z0-9_]*',right):return False
        if pinned['canonical_symbol'](left)!=right and pinned['canonical_symbol'](right)!=left:return False
    return True
def expand(out,atoms):
    lookup={k:[k]+[j for j,w in atoms.items() if j!=k and same(v,w)] for k,v in atoms.items()}
    for r in out['targets']:
        paths=set()
        for path in r['paths']:
            for alt in itertools.product(*(lookup[k] for k in path)):paths.add(tuple(sorted(set(alt))))
        r['paths']=[list(x) for x in sorted(paths)]
    errors=[]
    for e in out['errors']:
        ids=list(dict.fromkeys(e['ids']))
        if all(same(atoms[ids[0]],atoms[i]) for i in ids):ids=ids[:1]
        for alt in itertools.product(*(lookup[k] for k in ids)):
            errors.append(dict(e,ids=list(dict.fromkeys(alt))))
    out['errors']=errors
