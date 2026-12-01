"""Join retrieved model and outcome facts in PeTTaChainer and compare replay texts."""
import hashlib
import json
import re
import sys
from pathlib import Path

D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,'/app')
from core.statement_validation import parse_expression as parse,render_expression as fmt
from pettachainer.pettachainer import PeTTaChainer

def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,data):(D/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

RULES={
 'stage': ('(ObservedHR $m $case $h $r $v) (MeasuredOutcome $m $o)','(StageHR $m $case $h $r $o $v)'),
 'adjusted': ('(StageHR $m $case $h $r $o $v) (AdjustedFor $m $c)','(CovariateHR $m $case $h $r $o $c $v)'),
 'point': ('(NumericalResult $ob $metric $ex $end $m $v)','(ReportedPoint $ob $metric $ex $end $m $v)'),
 'interval': ('(ReportedPoint $ob $metric $ex $end $m $v) (ExactInterval $ob $v $lo $hi)','(ReportedInterval $ob $metric $ex $end $m $v $lo $hi)'),
}
def rule(name):
    premise,head=RULES[name]
    return f'(: rule_{name} (Implication (Premises {premise}) (Conclusions {head})) (STV 1 1))'

def literal(atom):
    return fmt(atom) if isinstance(atom,list) else atom

def project(atom):
    _,sid,body,tv=parse(atom)
    if len(body)==3:
        return dict(mode='binary',edges=[[literal(body[1]),body[0],literal(body[2])]],tv=tv)
    return dict(mode='reified', edges=[[sid,'hasPredicate',body[0]]]+[[sid,f'arg{i}',literal(v)] for i,v in enumerate(body[1:])],tv=tv)

def decode_triples(data):
    edges=data['edges']
    if data['mode']=='binary':
        h,r,t=edges[0];return r,[h,t]
    return edges[0][2],[e[2] for e in edges[1:]]

def decode_frame(frame,senf):
    entities={e['entity_id']:e['canonical_symbol'] for e in senf['entities']}
    frames={f['frame_id']:f for f in senf['frames']}
    def value(f):
        if 'entity_id' in f:return entities[f['entity_id']]
        if 'frame_id' in f:
            h,slots=decode_frame(frames[f['frame_id']],senf);return '('+' '.join([h,*slots])+')'
        return str(f.get('canonical_symbol',f.get('value')))
    return frame['predicate_head'],[value(r['filler']) for r in sorted(frame['roles'],key=lambda r:r['position'])]

def excerpt(f):
    span=f['clause_span']
    return f['source_text'][span['start']:span['end']] if span else ''

def magnitude(expr,head):
    v=parse(expr);assert v[0]==head and len(v)==(3 if head=='ParticleFromNormal' else 2)
    return v[1]

def inspect(pm):
    row=load(D/'retrieved.json')[pm]
    assert row['vector_and_branch_equal']
    assert digest(P/row['source'])==row['source_sha256']
    corpus=P/{'34675015':'readout_transfer','38907183':'contrastive_generation','35818308':'analysis_scope'}[pm]/'corpus.jsonl'
    source=next(r['text'] for r in map(json.loads,corpus.read_text().splitlines()) if r['pmid']==pm)
    return row['records'],source,dict(path=row['source'],sha256=row['source_sha256'])

def selected(head,args,pm):
    if pm=='34675015':
        return head in ['AdjustedMortalityHazardRatio','MeasuredOutcome','AdjustedFor','ConfidenceInterval95'] and args[0].startswith('ischaemic_stroke_non_western_men_')
    if pm=='38907183':return head=='AssociationOddsRatio' and args[:2]==['pcos','lower_mediterranean_diet_adherence']
    return head=='OddsRatio' and args[:3]==['raw_model','potential_acid_load','adhd']

def linked_interval(head,args,fr,b,source):
    # One linked excerpt must establish the contrast/endpoint, adjustment context
    # where relevant, and a single explicitly paired point estimate and interval.
    # Shared entity traversal grants access to text only, never to a rule's truth.
    ids={r['filler'].get('entity_id') for r in fr['roles']}-{None}
    for other in [fr]+b['senf']['frames']:
        shared=ids & {r['filler'].get('entity_id') for r in other['roles']}
        if other!=fr and not shared:continue
        q=excerpt(other)
        if not q or q not in source:continue
        text=q.lower().replace('·','.')
        if head=='AssociationOddsRatio':
            if not all(t in text for t in ['pcos is associated','after adjusting for']):continue
            point=args[-1];prefix=r'lower adherence to the md diet \(or:\s*'
            pat=prefix+r'([\d.]+);\s*95% ci:\s*([\d.]+);\s*([\d.]+)'
        else:
            if not all(t in text for t in ['incident adhd','each unit increase','potential acid load','raw model']):continue
            point=args[-1]
            pat=r'odds of incident adhd .*?raw model .*?\(or\s*=\s*([\d.]+), 95% ci: ([\d.]+), ([\d.]+),'

        hits=re.findall(pat,text)
        if len(hits)==1 and hits[0][0]==point:
            _,lo,hi=hits[0]
            assert float(lo)<=float(point)<=float(hi)
            return dict(quote=q,source_start=source.index(q),via=other['frame_id'],target=fr['frame_id'],shared_entity_ids=sorted(shared),lo=lo,hi=hi,point=point)
    return None

def reason(pm,arm):
    bs,source,origin=inspect(pm)
    ch=PeTTaChainer();prem=[];questions=[];obs=[];links=[]
    def add(sid,body,source_ids,tv):
        a=f'(: {sid} {body} {fmt(tv)})';ch.add_atom(a);prem.append(dict(atom=a,origins=source_ids))
    def ask(body,expect):
        query=f'(: $proof {body} $tv)'
        proofs=[str(x) for x in (ch.query(query,timeout_sec=12) or [])]
        assert bool(proofs)==expect,(pm,arm,query,proofs)
        questions.append(dict(query=query,proofs=proofs));return parse(proofs[0])[2] if proofs else None
    relevant=[];bounds={}
    for b in bs:
        for a in b['pln']:
            _,sid,body,tv=parse(a)
            if not isinstance(body,list) or not selected(body[0],list(map(literal,body[1:])),pm):continue
            frames=[f for f in b['senf']['frames'] if f['source_atom_id']==sid and f['predicate_head']==body[0] and f['polarity'] and not f['modality'] and f['clause_role']=='fact']
            assert len(frames)==1,(pm,sid);fr=frames[0]
            encoded=project(a)
            head,args=decode_triples(encoded) if arm=='typed_triple' else decode_frame(fr,b['senf'])
            assert [head,*args]==[body[0],*map(literal,body[1:])]
            quote=excerpt(fr);assert not quote or quote in source
            origin_id=f"{b['senf']['sentence_id']}/{sid}"
            obs.append(dict(key=origin_id,original=a,projection=encoded if arm=='typed_triple' else fr,frame_id=fr['frame_id'],linked_excerpt=quote if arm=='senf' else None))
            if head=='AdjustedMortalityHazardRatio':
                model,case,h,r,mass=args;v=magnitude(mass,'PointMass')
                add(sid,f'(ObservedHR {model} {case} {h} {r} {v})',[origin_id],tv);relevant.append((model,case,h,r,v))
            elif head in ('AdjustedFor','MeasuredOutcome','ConfidenceInterval95'):
                if head=='ConfidenceInterval95':
                    limits=[magnitude(x,'PointMass') for x in args[-2:]]
                    bounds[tuple(args[:4])]=limits
                    add(sid,'('+' '.join(['ObservedCI',*args[:4],*limits])+')',[origin_id],tv)
                else:add(sid,'('+' '.join([head,*args])+')',[origin_id],tv)
            else:
                if head=='AssociationOddsRatio':
                    ex,end,v=args;metric='odds_ratio';model='reported_analysis'
                else:
                    model,ex,end,v=args;metric='odds_ratio'
                ob='ob_'+sid;terms=' '.join([ob,metric,ex,end,model,v])
                add(sid,f'(NumericalResult {terms})',[origin_id],tv);relevant.append((terms,v))
                if arm=='senf':
                    ev=linked_interval(head,args,fr,b,source)
                    assert ev
                    links.append(ev)
                    add('linked_interval_'+sid,f"(ExactInterval {ob} {v} {ev['lo']} {ev['hi']})",[origin_id,ev['via']],tv)
    names=['stage','adjusted'] if pm=='34675015' else ['point','interval']
    for name in names:ch.add_atom(rule(name))
    sentences=[]
    if pm=='34675015':
        assert len(relevant)==2
        for m,case,h,r,v in relevant:
            endpoint='all_cause_1_year_mortality'
            conclusion=ask(f'(StageHR {m} {case} {h} {r} {endpoint} {v})',True)
            bound=bounds[m,case,h,r];ask(f'(ObservedCI {m} {case} {h} {r} '+ ' '.join(bound)+')',True)
            lo,hi=bound
            extra=ask(f'(CovariateHR {m} {case} {h} {r} {endpoint} comorbidity {v})',m.endswith('_comorbidity_model'))
            assert extra or m.endswith('_initial_model')
            for other in relevant:
                if other[0]!=m:ask(f'(StageHR {m} {case} {h} {r} {endpoint} {other[-1]})',False)
            ask(f'(StageHR {m} {case} {r} {h} {endpoint} {v})',False)
            stage='after additional adjustment for comorbidities' if extra else 'in the initial adjusted model'
            sentences.append(f'Among men with ischaemic stroke, the hazard ratio for one-year all-cause mortality in non-Western versus Danish-born men was {conclusion[-1]} {stage} (95% CI {lo} to {hi}).')
    else:
        assert len(relevant)==1
        terms,v=relevant[0];point=ask(f'(ReportedPoint {terms})',True)
        bound=' '.join([links[0]['lo'],links[0]['hi']]) if links else '$lo $hi'
        interval=ask(f'(ReportedInterval {terms} {bound})',arm=='senf')
        if pm=='38907183':
            s=f'The reported odds ratio for the association between PCOS and lower Mediterranean diet adherence was {point[-1]}'
        else:
            s=f'In the raw model, the odds ratio for ADHD associated with potential acid load was {point[-1]}'
        sentences.append(s+(f' (95% CI {interval[-2]} to {interval[-1]}).' if interval else '.'))
    return dict(pmid=pm,arm=arm,retrieval=origin,observations=obs,premises=prem,rules=[rule(n) for n in names],excerpt_bindings=links,queries=questions,sentences=sentences)

if __name__=='__main__':
    import subprocess,tempfile
    if len(sys.argv)==4:
        Path(sys.argv[3]).write_text(json.dumps(reason(sys.argv[1],sys.argv[2])));sys.exit(0)
    result={}
    with tempfile.TemporaryDirectory() as tmp:
        for pm in ['34675015','38907183','35818308']:
            result[pm]={}
            for arm in ['typed_triple','senf']:
                path=Path(tmp)/f'{pm}-{arm}.json'
                subprocess.run([sys.executable,__file__,pm,arm,str(path)],check=True)
                result[pm][arm]=load(path)
    assert result['34675015']['typed_triple']['sentences']==result['34675015']['senf']['sentences']
    for p in ['38907183','35818308']:
        rows,_,_=inspect(p)
        ev,=result[p]['senf']['excerpt_bindings']
        atom_text=' '.join(a for b in rows for a in b['pln'])
        assert not any(re.search(r'(?<![\d.])'+re.escape(x)+r'(?![\d.])',atom_text) for x in (ev['lo'],ev['hi']))
    save('pln-trace.json',result)
    save('before-training.json',{p:{a:t['sentences'] for a,t in rs.items()} for p,rs in result.items()})
