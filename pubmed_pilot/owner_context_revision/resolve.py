"""Resolve an attested owner using only selected evidence and positive, accepted contextual facts."""
import re
from decimal import Decimal

HR = re.compile(r'\bHR\s*\)?\s*[:=]?\s*(\d+(?:\.\d+)?)\b', re.I)
ADJUST = re.compile(r'\b(?:after\s+)?(?:(?:additional|further)\s+)?(?:adjustments?|adjusting|adjusted)\s+for\s+([^();.]+)', re.I)
CONTINUATION = re.compile(r'\band\s+after\s+adjust|\b(?:additional|further)\s+adjust', re.I)

def words(s):
    return re.findall(r'[\w]+', s.replace('_',' ').casefold())

def family_name(s):
    tokens = words(s)
    if tokens and tokens[-1] == 'models':
        tokens[-1] = 'model'
    return tokens

def quoted_wording(text, symbol):
    pattern = r'\b' + r'[\s-]+'.join(map(re.escape, words(symbol))) + r'\b'
    return re.search(pattern, text, re.I)

def family_resolution(owner, value, families, facts):
    # A lexically complete plural name is already explicit. The repair handles singular symbols.
    if not owner.endswith('_model'):
        return None
    matching = [w for r in families for w in r['owner_words'] if family_name(w)==family_name(owner)]
    if not matching:
        return None
    adjustments = [f for f in facts if f['expr']==['AdjustedFor',owner,value] and
                   f['roles'][:2]==['AnalysisSource','Covariate'] and f['values'][:2]==[owner,value]]
    for adj in adjustments:
        entity = adj['entities'][0]
        for wording in matching:
            if not entity or wording.casefold() not in adj['excerpt'].casefold():
                continue
            # Join by stored entity identity, not by coincidentally similar names across frames.
            siblings = [f for f in facts if f['batch']==adj['batch'] and entity in f['entities']]
            method = any(f['expr'][0]=='AnalysisModel' and f['values'][1:2]==[owner]
                         and f['entities'][1:2]==[entity] for f in siblings)
            scoped = {tuple(f['values'][1:]) for f in siblings if f['expr'][0]=='AssessedAssociation'
                      and f['entities'][:1]==[entity] and f['excerpt']==adj['excerpt']}
            if method and scoped:
                return ('supported','The full family wording, the adjustment frame and the shared method and association references identify the collective owner.',
                        dict(owner_words=wording,entity=entity,atom=adj['atom'],frame=adj['frame'],associations=sorted(scoped)))
    return ('unresolved','The spelling matches the family, but the available accepted context does not distinguish a collective referent from a single model.',dict(family_wording=matching))

def stage_records(passages, endpoints):
    stages=[]
    for passage in passages:
        matches=list(HR.finditer(passage))
        if len(matches)<2 or not re.search(r'\b(additional|further)\s+adjust',passage,re.I):
            continue
        last=0
        endpoint=None
        cumulative=[]
        for m in matches:
            prefix=passage[last:m.start()]
            named=[(e,quoted_wording(prefix,e)) for e in endpoints]
            named=[(e,match.group()) for e,match in named if match]
            carries=bool(CONTINUATION.search(prefix))
            previous=endpoint
            if len(named)==1:
                endpoint=named[0]
            elif named or not carries:
                endpoint=None
            adjustment=list(ADJUST.finditer(prefix))
            clause=adjustment[-1] if adjustment else None
            addition=bool(clause and re.search(r'\b(additional|further)\b',clause.group(),re.I))
            stated=clause.group().strip() if clause else None
            if not addition or not endpoint or endpoint!=previous:
                cumulative=[]
            if stated:
                cumulative.append(stated)
            stages.append(dict(endpoint=endpoint[0] if endpoint else None,endpoint_words=endpoint[1] if endpoint else None,
                               estimate=m[1],estimate_words=m.group(),adjustment_words=stated,
                               linked_adjustment_clauses=list(cumulative),additional=addition))
            last=m.end()
    return stages

def stage_resolution(owner,value,passages,facts):
    models={}
    ratios={}
    for f in facts:
        e=f['expr']
        if len(e)==3 and e[0]=='ModelOf' and isinstance(e[1],str) and isinstance(e[2],str):
            models.setdefault(e[1],set()).add(e[2])
        if len(e)==3 and e[0]=='HazardRatio' and isinstance(e[1],str) and isinstance(e[2],list) and len(e[2])==2 and e[2][0]=='PointMass' and re.fullmatch(r'\d+(?:\.\d+)?',e[2][1]):
            ratios.setdefault(e[1],set()).add(Decimal(e[2][1]))
    if owner not in models or owner not in ratios:
        return None
    stages=stage_records(passages,set.union(*models.values()))
    if not stages:
        return None
    evidence=dict(stages=stages,recorded_endpoints=sorted(models[owner]),recorded_ratios=sorted(map(str,ratios[owner])))
    if len(models[owner])!=1 or len(ratios[owner])!=1:
        return 'unresolved','The accepted model has conflicting endpoint or estimate bindings.',evidence
    endpoint,=models[owner]; ratio,=ratios[owner]
    if not any(s['endpoint']==endpoint for s in stages):
        return 'unresolved','The accepted endpoint is absent from the selected sequence; the numeric estimate alone cannot identify the analysis.',evidence
    peers=[symbol for symbol,ends in models.items() if endpoint in ends and ratio in ratios.get(symbol,set())]
    matched=[s for s in stages if s['endpoint']==endpoint and Decimal(s['estimate'])==ratio]
    if len(matched)!=1 or len(peers)!=1:
        return 'unresolved','Endpoint and estimate do not identify a unique stage and captured owner.',evidence
    s,=matched
    evidence['matched_estimate']=s['estimate']
    if any(quoted_wording(clause,value) for clause in s['linked_adjustment_clauses']):
        return 'supported','The recorded model and selected estimate agree on endpoint and hazard ratio, and the stage-specific adjustment wording includes the covariate.',evidence
    # Never turn absence from an open or abbreviated list into a new negative judgment.
    return 'unresolved','The matched stage does not explicitly establish the attested covariate.',evidence

def resolve(claim,passages,owners,comparison,prior,facts):
    result=dict(prior)
    if not comparison['attested'] or prior['paper']!='supported':
        return result,None
    _,owner,value=claim[1:-1].split()
    families=[r for r in owners if r['level']=='model_family']
    update=family_resolution(owner,value,families,facts) or stage_resolution(owner,value,passages,facts)
    if update is None:return result,None
    status,reason,evidence=update
    result['strict']=status
    return result,dict(reason=reason,evidence=evidence)
