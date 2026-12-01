"""Stateless, blinded, source-grounded scoring. Save each metered response and retry."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
from urllib.error import URLError
import os,time,sys
from common import *
MODEL='moonshotai/kimi-k3'
def secret():
    if os.getenv('OPENAI_API_KEY'):return os.environ['OPENAI_API_KEY']
    path=P.parents[2]/'PLN-RAG and related experiments/PLN-RAG/.env'
    return next(s.split('=',1)[1].strip().strip('"').strip("'") for s in path.read_text().splitlines() if s.startswith('OPENAI_API_KEY='))
def validate(result,data):
    keys=set(data['atoms']);seen=set(result['off_topic'])
    assert seen<=keys,'unknown off-topic ID'
    assert sorted(t['id'] for t in result['targets'])==sorted(t['id'] for t in data['inventory']),'target IDs'
    def check(q):assert q and all(isinstance(s,str) and s and s in data['abstract'] for s in q),'use exact substring quotes'
    for t in result['targets']:
        assert type(t['correct']) is bool and set(t['witness'])<=keys
        if t['correct']:assert t['witness'];check(t['quotes'])
    for r in result['assertions']:
        assert r['ids'] and set(r['ids'])<=keys and not set(r['ids'])&set(result['off_topic'])
        seen.update(r['ids'])
        assert r['status'] in ('supported','unsupported','ambiguous')
        assert r['error'] in ('none','wrong_owner','wrong_endpoint','stage_swap','class_refinement','other')
        check(r['quotes'])
    assert seen==keys,'unreviewed atoms '+str(sorted(keys-seen))
def call(code,messages,folder,validator):
    dest=D/folder/(code+'.json')
    if dest.exists():return
    for i in range(1,5):
        file=D/(folder+'-calls')/f'{code}-{i}.json'
        if not file.exists():
            body=dict(model=MODEL,temperature=0,max_tokens=16000,reasoning={'effort':'low'},response_format={'type':'json_object'},messages=messages)
            req=Request('https://openrouter.ai/api/v1/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+secret(),'Content-Type':'application/json'})
            for t in range(3):
                try:
                    with urlopen(req,timeout=480) as resp:response=json.load(resp)
                    if 'choices' not in response:raise ValueError(str(response.get('error','missing choices'))[:240])
                    break
                except (URLError,TimeoutError,ValueError) as err:
                    save(D/(folder+'-transport')/f'{code}-{i}-{t}.json',dict(error=str(err),utc=now()))
                    if t==2:raise
                    time.sleep(t+2)
            save(file,response)
        r=rd(file)['choices'][0]
        try:
            assert r['finish_reason']=='stop'
            out=json.loads(r['message']['content']);validator(out);save(dest,out);return
        except (TypeError,KeyError,ValueError,AssertionError) as err:
            if i==4:raise RuntimeError(f'{code}: validation: {err}') from err
            messages=messages[:2]+[dict(role='assistant',content=r['message']['content'] or ''),dict(role='user',content='Fix this JSON using the original data. '+str(err))]
def one(path):
    data=rd(path)
    call(path.stem,[dict(role='system',content=(D/'scoring.txt').read_text()),dict(role='user',content=json.dumps(data,ensure_ascii=False))],'blind-scores',lambda x:validate(x,data))
if __name__=='__main__':
    verify('freeze.json');verify('inventory-seal.json')
    jobs=sorted((D/'blind').glob('*.json'))
    with ThreadPoolExecutor(max_workers=8) as ex:list(ex.map(one,jobs))
