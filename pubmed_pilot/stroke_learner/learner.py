"""Replay one store-off Run-30 verbal update from a pinned, executable notebook."""
import argparse
import ast
import contextlib
import copy
import gc
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch
import torch.nn.functional as F
import transformers
from transformers import GPT2Model, GPT2TokenizerFast
from checkpoint import DEST, REVISION

D = Path(__file__).resolve().parent
NOTEBOOK = Path(os.environ.get("RUN30_NOTEBOOK", Path.home() / "Downloads/pct_sleep_colab30ness.ipynb"))
EXPECTED_NOTEBOOK = "1e52af3895cb4d7105e2c87270c0a9cb0181213a4a29954f646859bac93fd0eb"
CONFIG = dict(ft_lr=3e-5, clip=1., batch=16, prefix_len=96, ctx_tokens=128, max_tgt_tokens=8,
              window=256, verbal=0.5, pool=1024, seeds=[0, 1])
ARMS = ("typed_triple", "senf")
CASES = {"stroke": ["34675015"], "intervals": ["38907183", "35818308"]}
SOURCE_DIRS = dict(zip(sum(CASES.values(), []), ["readout_transfer", "contrastive_generation", "analysis_scope"]))
# Select plain source statements common to both arms. No target values enter the stated pool.
STATED = {
    "34675015": ["We calculated the risk of poststroke mortality using Cox proportional hazard regression.",
                 "The study was conducted using Danish nationwide registers."],
    "38907183": ["A case-control observational study in Palestine included 100 PCOS patients and 200 healthy women.",
                 "The General Health Questionnaire (12-GHQ) was used to evaluate the state of mental health."],
    "35818308": ["Dietary intake was assessed by a semi-quantitative food frequency questionnaire.",
                 "Patients were clinically diagnosed according to the Diagnostic and Statistical Manual-5th Edition criteria."],
}
PROBES = {
    "stroke": [
        ("initial", "Before adding comorbidities, the estimated one-year mortality hazard ratio comparing non-Western men with Danish-born men following ischaemic stroke was", "1.38", "0.85"),
        ("additional", "After comorbidity adjustment, the one-year death hazard ratio for non-Western relative to Danish-born male ischaemic stroke patients was", "0.85", "1.38"),
    ],
    "intervals": [
        ("38907183-lower", "For the PCOS association with lower adherence to the Mediterranean diet, the lower 95% confidence limit was", "0.76", "0.98"),
        ("38907183-upper", "For the PCOS association with lower adherence to the Mediterranean diet, the upper 95% confidence limit was", "0.98", "0.76"),
        ("35818308-lower", "For childhood ADHD odds per unit of dietary potential acid load in the raw model, the lower 95% confidence limit was", "1.072", "1.125"),
        ("35818308-upper", "For childhood ADHD odds per unit of dietary potential acid load in the raw model, the upper 95% confidence limit was", "1.125", "1.072"),
    ],
}

def save(file, data):
    temp = file.with_suffix(".part")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    temp.replace(file)

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def tensor_sha(tensor):
    return hashlib.sha256(tensor.contiguous().numpy().tobytes()).hexdigest()

def notebook_functions():
    assert sha(NOTEBOOK) == EXPECTED_NOTEBOOK
    cells = json.loads(NOTEBOOK.read_text())["cells"]
    env = dict(torch=torch, F=F, contextlib=contextlib, copy=copy, DEV="cpu", AUTOCAST=False,
               SAY={"rendered": "X Y"}, TPL_TRAIN=("{h} {r} {t}.",))
    selected = {6: ["_ac", "Expert", "arm_lr", "make_expert"],
                7: ["window_logits", "learn", "probe_lp"], 15: ["say", "_clause", "verbalize_facts"]}
    hashes = {}
    for cell, names in selected.items():
        src = "".join(cells[cell]["source"]).split("\n", 1)[1]
        nodes = [n for n in ast.parse(src).body if getattr(n, "name", "") in names]
        assert len(nodes) == len(names)
        for node in nodes:
            hashes[node.name] = hashlib.sha256(ast.get_source_segment(src, node).encode()).hexdigest()
        exec(compile(ast.Module(nodes, []), f"Run30-cell-{cell}", "exec"), env)
    return env, hashes

def fact(sentence):
    h, t = sentence.removesuffix(".").rsplit(" ", 1)
    return dict(h=h, r="rendered", t=t)

def batch(group, arm, seed, rendered, tok, env):
    pmids = CASES[group]
    for pm in pmids:
        corpus = D.parent / SOURCE_DIRS[pm] / "corpus.jsonl"
        source = next(x["text"] for x in map(json.loads, corpus.read_text().splitlines()) if x["pmid"] == pm)
        assert all(s in source for s in STATED[pm])
    gen = torch.Generator().manual_seed(seed)
    pools = [[(pm, s) for pm in pmids for s in STATED[pm]],
             [(pm, s) for pm in pmids for s in rendered[pm][arm]]]
    # Use the notebook's literal template to preserve the already rendered scientific clauses.
    parts = []
    for pool in pools:
        items = [fact(s) for _, s in pool]
        assert [env["say"](d) for d in items] == [s for _, s in pool]
        parts.append(env["verbalize_facts"](items, tok, 256, tok.eos_token_id, 256, gen))
    combined = torch.cat(parts)
    # Same sampled indices even when longer facts advance the packing RNG differently.
    indices = torch.randperm(len(combined), generator=torch.Generator().manual_seed(1000 + seed))[:16]
    x = combined[indices]
    rows = []
    for index, tokens in zip(indices.tolist(), x.tolist()):
        pool = pools[int(index >= 256)]
        matches = []
        for pm, sentence in pool:
            ids = tok(" " + sentence)["input_ids"]
            positions = [i for i in range(1+len(tokens)-len(ids)) if tokens[i:i+len(ids)] == ids]
            matches.extend(dict(pmid=pm, sentence=sentence, start=i, end=i+len(ids),
                                first_token_supervised=i>0) for i in positions)
        rows.append(dict(pool="derived" if index>=256 else "stated", pool_index=index, token_ids=tokens,
                         decoded=tok.decode(tokens, clean_up_tokenization_spaces=False), complete_occurrences=matches))
    seen = {m["sentence"] for row in rows for m in row["complete_occurrences"]}
    assert all(s in seen for _, s in pools[1])
    return x, dict(batch_sha256=tensor_sha(x), rows=rows, dtype="int64", blank_prefix=[tok.eos_token_id]*96,
                   inputs="blank prefix + token_ids[:-1]", labels="token_ids[1:], aligned to last 256 logits",
                   targets_per_update=4096)

@torch.no_grad()
def probe(expert, group, tok, env):
    rows = []
    for key, prompt, correct, foil in PROBES[group]:
        ctx = ([tok.eos_token_id]*128 + tok.encode(prompt))[-128:]
        prefix = torch.full((1, 96), tok.eos_token_id)
        entry = dict(id=key, prompt=prompt, correct=correct, foil=foil)
        for label, answer in [("correct",correct), ("foil",foil)]:
            target = torch.tensor([tok.encode(" "+answer)])
            assert target.size(1)<=8
            mean, first, acc = env["probe_lp"](expert, dict(ctx=torch.tensor([ctx]), tgt=target,
                      mask=torch.ones_like(target)), 1, prefix)
            entry[label+"_mean_logp"] = mean.item()
            entry[label+"_token_ids"] = target[0].tolist()
        ids = torch.cat([prefix,torch.tensor([ctx])],1)
        generated = []
        for _ in range(len(entry["correct_token_ids"])):
            nxt=expert.logits(ids,last=True)[0][0,-1].argmax().item()
            generated.append(nxt)
            ids=torch.cat([ids,torch.tensor([[nxt]])],1)
        entry["greedy"] = tok.decode(generated,clean_up_tokenization_spaces=False)
        entry["correct_minus_foil"] = entry["correct_mean_logp"] - entry["foil_mean_logp"]
        rows.append(entry)
    return rows

class Accumulating:
    """The enclosing step zeros, clips and applies Adam once across the 16-row batch."""
    def zero_grad(self, **kwargs): pass
    def step(self): pass

def update(expert, x, eos, env):
    optimizer = expert.opt
    optimizer.zero_grad(set_to_none=True)
    expert.opt = Accumulating()
    losses = []
    consumed = []
    try:
        for micro in x.split(2):
            consumed.append(micro.clone())
            losses.append(env["learn"](expert, micro, 16, 0, torch.full((len(micro),96),eos)))
    finally:
        expert.opt=optimizer
    assert torch.equal(torch.cat(consumed),x)
    norm = torch.nn.utils.clip_grad_norm_(expert.params(),1.)
    optimizer.step()
    optimizer.zero_grad(set_to_none=True)
    return dict(mean_cross_entropy=sum(losses)/len(losses), grad_norm_before_clip=norm.item(),
                kernel_input_sha256=tensor_sha(torch.cat(consumed)), adam_steps=1)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=D/"training")
    out=parser.parse_args().out
    out.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(6)
    torch.set_num_interop_threads(1)
    env, hashes=notebook_functions()
    tok=GPT2TokenizerFast.from_pretrained(DEST,local_files_only=True)
    rendered=json.loads((D/"before-training.json").read_text())
    assert rendered["34675015"][ARMS[0]]==rendered["34675015"][ARMS[1]]
    assert all(rendered[p][ARMS[0]]!=rendered[p][ARMS[1]] for p in CASES["intervals"])
    schedule=[("stroke","integration_control",0)]+[("intervals",arm,s) for s in CONFIG["seeds"] for arm in ARMS]
    batches={}
    for group,label,seed in schedule:
        arm=ARMS[0] if group=="stroke" else label
        key=f"{group}-{label}-{seed}"
        x,record=batch(group,arm,seed,rendered,tok,env)
        if group=="stroke":
            assert torch.equal(x,batch(group,"senf",seed,rendered,tok,env)[0])
        save(out/(key+"-batch.json"), record)
        batches[key]=x
    manifest=dict(created_utc=datetime.now(timezone.utc).isoformat(),notebook_sha256=sha(NOTEBOOK),
                  function_hashes=hashes, model="openai-community/gpt2",revision=REVISION,
                  checkpoint_sha256=sha(DEST/"model.safetensors"), torch=torch.__version__,transformers=transformers.__version__,
                  device="cpu",precision="float32",arm="stated_derived/full",config=CONFIG,probes=PROBES,
                  template="{h} {r} {t}.",stage="one isolated verbal batch per fresh keeper",
                  files={p.name:sha(p) for p in [D/"before-training.json",D/"pln-trace.json",D/"retrieved.json",Path(__file__)]},
                  batches={k:tensor_sha(t) for k,t in batches.items()})
    save(out/"input-manifest.json",manifest)
    trunk=GPT2Model.from_pretrained(DEST,local_files_only=True,attn_implementation="sdpa").eval()
    trunk.requires_grad_(False)
    for group, label, seed in schedule:
        key=f"{group}-{label}-{seed}"
        print("Begin",key,flush=True)
        torch.manual_seed(seed)
        expert=env["make_expert"](trunk,dict(kind="full"),CONFIG,seed)
        assert all(a.data_ptr()!=b.data_ptr() and torch.equal(a,b) for a,b in zip(trunk.parameters(),expert.params()))
        initial=probe(expert,group,tok,env)
        step=update(expert,batches[key],tok.eos_token_id,env)
        final=probe(expert,group,tok,env)
        assert probe(env["Expert"](trunk,frozen=True),group,tok,env)==initial
        param_counts={k:p.numel() for k,p in expert.model.named_parameters() if p.requires_grad}
        result=dict(seed=seed,study_group=group,arm=label,optimizer=type(expert.opt).__name__,lr=expert.lr(),
                    frozen_reference=sum(p.numel() for p in trunk.parameters()),trainable_parameters=sum(param_counts.values()),
                    trainable_by_name=param_counts,changed_tensors=sum(not torch.equal(a,b) for a,b in zip(trunk.parameters(),expert.params())),
                    reference_probe_invariant=True, before=initial,after=final, update=step)
        assert step["kernel_input_sha256"]==manifest["batches"][key] and result["changed_tensors"]>0
        save(out/(key+"-result.json"),result)
        print("Finished",key,step,flush=True)
        del expert
        gc.collect()

if __name__=="__main__":
    main()
