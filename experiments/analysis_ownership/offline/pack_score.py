"""Run the original notebook packing function and count only complete sampled occurrences."""
from collections import Counter
import csv
import json
from pathlib import Path

out = Path(__file__).resolve().parent
saved = out.parent / 'stage1j_fresh_panel'
packer = saved/'pack.py'
# Set the packer's input directory to this experiment, so its legacy batch-writing
# loop has no historical files to visit. Execute the original code verbatim.
assert not (out/'pubmed').exists()
ns = {'__file__':str(out/'pack.py'), '__name__':'frozen_packer'}
exec(compile(packer.read_bytes(),str(packer),'exec'), ns)
def load(path):
    return json.loads(path.read_bytes())
ratings = {(r['paper'],r['sentence']):r for r in load(saved/'fresh-ratings.json')}
new = {f'Model {i} reported an age-adjusted odds ratio.' for i in (1,2,3)}
key = '11723514-1'
inventory = {r['id']:r for r in load(saved/'fresh-inventory.json')}
def rating(p,s):
    if p=='11723514' and s in new:
        return dict(rating='supported',targets=[])
    return ratings[p,s]
def exposure(batch):
    return Counter(s['sentence'] for row in batch['rows'] for s in row['spans'])
def named(p, counts):
    targets={t for s in counts for t in rating(p,s)['targets'] if inventory[t]['family']=='named'}
    if p=='11723514' and new <= counts.keys():
        targets.add(key)
    return sorted(targets)

summary=[]
changes=[]
for path in sorted((out/'after').glob('*/[AB].json')):
    paper, arm = path.parent.name,path.stem
    baseline = load(saved/'pubmed'/'fresh'/paper/f'{arm}-batch.json')['complete']
    batches={}
    for mode in ('before','after','remove'):
        source=out/mode/paper/path.name
        if not source.exists():
            continue
        result=load(source)
        batch=ns['pack'](result,256)
        batches[mode]=batch
        if mode=='before':
            assert batch == baseline,(arm,paper,'token/offset drift')
        if paper=='11723514':
            (source.parent/(arm+'-tokens.json')).write_text(json.dumps(batch)+'\n')
    left,right=(exposure(batches[m]) for m in ('before','after'))
    a,b=named(paper,left),named(paper,right)
    row=dict(paper=paper,arm=arm,named_before=len(a),named_after=len(b),gained=','.join(sorted(set(b)-set(a))),
             lost=','.join(sorted(set(a)-set(b))),before_sha256=baseline['sha256'],after_sha256=batches['after']['sha256'])
    for label in ('supported','unsupported','qualifier lost','unresolved'):
        for phase, counter in [('before',left),('after',right)]:
            row[label+'_'+phase]=sum(n for s,n in counter.items() if rating(paper,s)['rating']==label)
    summary.append(row)
    for s in sorted(left.keys()|right.keys()):
        if left[s]!=right[s]:
            changes.append(dict(paper=paper,arm=arm,sentence=s,rating=rating(paper,s)['rating'],before=left[s],after=right[s]))
assert len(summary)==36
for filename, entries in [('per-paper.tsv',summary),('exposures.tsv',changes)]:
    with (out/filename).open('w') as f:
        w=csv.DictWriter(f,fieldnames=entries[0],delimiter='\t');w.writeheader();w.writerows(entries)
