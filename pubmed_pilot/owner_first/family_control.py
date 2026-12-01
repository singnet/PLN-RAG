"""A separate narrowing control using an already-sealed family record and passage."""
from experiment import D,read,save,h,prior,validate,projection,decision,digest,now

def main():
    rows=read(D/'dev/decisions.json')
    original=next(r for r in rows if r['claim']=='(AdjustedFor linear_or_logistic_regression_models bmi)')
    record=original['owner_record']
    assert digest(D/'dev/owners'/(record+'.json'))==read(D/'dev/owner-seal.json')['records'][record]
    control=dict(claim='(AdjustedFor linear_regression_model bmi)',passages=original['passages'],
                 owner_record=record,expected_paper=True,expected_strict=False,
                 reason='The collective disjunction does not assign BMI separately to the linear alternative.')
    plan=D/'family-control-key.json'
    if not plan.exists():save(plan,dict(utc=now(),control=control))
    assert read(plan)['control']==control
    folder=D/'family-control'
    folder.mkdir(exist_ok=True)
    for stage in ('checker','compare'):
        dest=folder/(stage+'.txt')
        dest.write_bytes((D/(stage+'.txt')).read_bytes())
        assert digest(dest)==read(D/'design.json')['files'][stage+'.txt']
    import os
    if not os.environ.get('OPENAI_API_KEY'):
        env=D.parents[3]/'PLN-RAG and related experiments/PLN-RAG/.env'
        os.environ['OPENAI_API_KEY']=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in env.read_text().splitlines() if l.startswith('OPENAI_API_KEY='))
    prior.D=folder;prior.validate=validate
    prior.evaluate(('checker','item',dict(abstract='\n'.join(control['passages']),claim=control['claim'])))
    prior.evaluate(('compare','item',dict(records=original['owners'],claim=control['claim'])))
    cur=read(folder/'checker/item.json');m=read(folder/'compare/item.json')
    save(folder/'result.json',dict(**control,current=dict(paper=projection(cur,control['claim']),strict=cur['status']),candidate=decision(cur,m,control['claim']),comparison=m))
if __name__=='__main__':main()
