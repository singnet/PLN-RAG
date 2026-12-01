"""Offline wiring test for rehearsal and an empty-prefix source-free probe."""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from render_checked_replay import main as prepare

root=Path(__file__).resolve().parent
revision='c1899de289a04d12100db370d81485cdf75e47ca'
probes=[
    ('The additional analyses accounted for which measure?', ' Body mass index.'),
    ('Which participant characteristics were covariates in the adjusted linear regression?', ' Sociodemographic characteristics.'),
]
def historical_functions(notebook):
    raw=notebook.read_bytes()
    cell=next(''.join(c['source']) for c in json.loads(raw)['cells'] if ''.join(c['source']).startswith('%%writefile gpt2cap23av2.py'))
    tree=ast.parse(cell.partition('\n')[2])
    names={'window_logits','learn','token_lp'}
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in selected}==names
    scope=dict(torch=torch,DEV='cpu',F=torch.nn.functional)
    exec(compile(ast.Module(body=selected,type_ignores=[]),'gpt2cap23av2.py','exec'),scope)
    return scope,sha256(raw).hexdigest(),sha256(cell.encode()).hexdigest()

class SmokeExpert:
    def __init__(self, model):
        self.model=model
        for p in model.parameters():p.requires_grad_(False)
        self.weights=list(model.model.norm.parameters())
        for p in self.weights:p.requires_grad_(True)
        self.opt=torch.optim.SGD(self.weights,lr=0.001)
    def logits(self,ids):return (self.model(input_ids=ids,use_cache=False).logits.float(),)
    def params(self):return self.weights

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--notebook',type=Path,default=Path.home()/'Downloads/pct_sleep_colab30ness.ipynb')
    ap.add_argument('--model',type=Path,default=Path.home()/'.cache/huggingface/hub/models--Qwen--Qwen3-0.6B/snapshots'/revision)
    args=ap.parse_args()
    prepare()
    fn,nbhash,cellhash=historical_functions(args.notebook)
    torch.manual_seed(42);torch.set_num_threads(2)
    tok=AutoTokenizer.from_pretrained(str(args.model),local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(str(args.model),local_files_only=True,torch_dtype=torch.float32).eval()
    expert=SmokeExpert(model);empty=torch.empty((1,0),dtype=torch.long)
    def ids(text):return tok.encode(text,add_special_tokens=False)
    def probe():
        results=[]
        for stem,answer in probes:
            input_ids=ids(stem);answer_ids=ids(answer)
            window=torch.tensor([input_ids+answer_ids])
            lp=fn['token_lp'](expert,window,empty,1)[0,-len(answer_ids):]
            assert torch.isfinite(lp).all()
            results.append(dict(question=stem,scored_completion=answer,answer_tokens=len(answer_ids),mean_answer_log_probability=lp.mean().item()))
        return results
    before=probe();weights=[p.detach().clone() for p in expert.params()];steps=[]
    for sentence in (root/'rehearsal.txt').read_text().splitlines():
        window=torch.tensor([ids(sentence)])
        loss=fn['learn'](expert,window,1,1.0,empty,mode='text')
        assert torch.isfinite(torch.tensor(loss))
        steps.append(dict(tokens=window.numel(),cross_entropy=loss))
    delta=sum((p.detach()-w).abs().sum().item() for p,w in zip(expert.params(),weights))
    assert delta>0 and len(steps)==2
    after=probe()
    report=dict(scope='CPU integration smoke, two licensed replay sentences, one paper, one seed, no performance inference',model='Qwen/Qwen3-0.6B',snapshot=args.model.name,notebook_sha256=nbhash,learner_cell_sha256=cellhash,torch=torch.__version__,store_prefix_tokens=0,trainable_parameters=sum(p.numel() for p in expert.params()),optimizer='SGD on final normalization only',seed=42,optimizer_steps=steps,parameter_change_l1=delta,before=before,after=after,checkpoint_saved=False)
    (root/'learner-result.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Two replay optimizer steps and two independent empty-prefix probes completed.')
if __name__=='__main__':main()
