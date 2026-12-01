"""Stateless whole-abstract evaluation, with exact quotation validation and a response ledger."""
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

D=Path(__file__).resolve().parent
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
    tmp.replace(p)
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def key():
    if os.environ.get('OPENAI_API_KEY'):return os.environ['OPENAI_API_KEY']
    env=D.parents[3]/'PLN-RAG and related experiments/PLN-RAG/.env'
    return next(line.split('=',1)[1].strip().strip('"').strip("'") for line in env.read_text().splitlines() if line.startswith('OPENAI_API_KEY='))
def validate(stage,result,data):
    def quotes(r):
        assert r['quotes'] and all(q and q in data['abstract'] for q in r['quotes']), 'Use short verbatim fragments, preserving punctuation and spaces'
        assert r['reason']
    def judgment(r):
        quotes(r)
        assert r['status'] in ('supported','unsupported','unresolved')
        assert all(type(r[k])==bool for k in ('unspecified_event','unsupported_member','wrong_owner'))
    if stage=='inventory':
        assert isinstance(result['targets'],list)
        for i,r in enumerate(result['targets'],1):
            assert r['id']==f'T{i:02}' and r['kind'] in ('member','class','unspecified') and r['owner'] and r['value']
            quotes(r)
    elif stage=='checker':
        judgment(result)
        assert result['kind'] in ('member','class','unspecified','unknown') and result['owner'] and result['value']
    else:
        ids={t['id'] for t in data['inventory']}
        assert sorted(r['id'] for r in result['rows'])==sorted(data['claims'])
        for r in result['rows']:
            judgment(r)
            assert set(r['targets'])<=ids and (not r['targets'] or r['status']=='supported')
        for a in result['alternate']:
            assert a['target'] in ids and a['ids'] and set(a['ids'])<=set(data['other_expressions']) and a['reason']
        assert isinstance(result['inventory_issues'],list)
def evaluate(job):
    stage,label,data=job
    out=D/stage/(label+'.json')
    if out.exists():
        validate(stage,read(out),data)
        return
    messages=[dict(role='system',content=(D/(stage+'.txt')).read_text()),dict(role='user',content=json.dumps(data,ensure_ascii=False))]
    for attempt in range(1,5):
        path=D/'calls'/stage/f'{label}-{attempt}.json'
        if path.exists():r=read(path)
        else:
            body=dict(model='moonshotai/kimi-k3',temperature=0,max_tokens=8000,response_format={'type':'json_object'},messages=messages)
            req=Request('https://openrouter.ai/api/v1/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key(),'Content-Type':'application/json'})
            for retry in range(3):
                try:
                    with urlopen(req,timeout=400) as resp:r=json.load(resp)
                    break
                except (HTTPError,URLError,TimeoutError) as exc:
                    save(D/'transport'/stage/f'{label}-{attempt}-{retry}.json',dict(utc=now(),error=str(exc)))
                    if retry==2 or isinstance(exc,HTTPError) and 400<=exc.code<429:raise
                    time.sleep(2**retry)
            save(path,r)
        try:
            choice=r['choices'][0]
            assert choice['finish_reason']=='stop','response incomplete'
            result=json.loads(choice['message']['content'])
            validate(stage,result,data)
            save(out,result)
            return
        except (ValueError,KeyError,AssertionError,TypeError) as exc:
            if attempt==4:raise
            messages=messages[:2]+[dict(role='assistant',content=r.get('choices',[{}])[0].get('message',{}).get('content','') or ''),dict(role='user',content='Correct the JSON using the same evidence and instructions. '+str(exc))]
def main(stage):
    for name,expected in read(D/'freeze.json')['files'].items():assert digest(D/name)==expected
    for name,expected in read(D/'selection-seal.json')['files'].items():assert digest(D/name)==expected
    rows=[json.loads(x) for x in (D/'corpus.jsonl').read_text().splitlines()]
    jobs=[]
    for row in rows:
        p=row['pmid']; data={'abstract':row['text']}
        if stage=='inventory':jobs.append((stage,p,data));continue
        terms=read(D/'packets'/(p+'.json'))
        if stage=='checker':
            jobs.extend((stage,p+'-'+k,{**data,'claim':v['term']}) for k,v in terms['claims'].items())
        elif stage=='reference':
            seal=read(D/'inventory-seal.json')
            ref=D/'inventory'/(p+'.json')
            assert digest(ref)==seal['files'][p]
            jobs.append((stage,p,{**data,'inventory':read(ref)['targets'],'claims':{k:v['term'] for k,v in terms['claims'].items()},'other_expressions':terms['other_expressions']}))
        else:raise ValueError(stage)
    with ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(evaluate,jobs))
    if stage=='inventory' and not (D/'inventory-seal.json').exists():
        save(D/'inventory-seal.json',dict(utc=now(),files={r['pmid']:digest(D/stage/(r['pmid']+'.json')) for r in rows}))
if __name__=='__main__':main(sys.argv[1])
