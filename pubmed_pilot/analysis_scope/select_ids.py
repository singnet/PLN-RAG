import csv,hashlib,json,subprocess,time
from pathlib import Path
from urllib.parse import urlencode
D=Path(__file__).resolve().parent
prior={r['pmid'] for r in csv.DictReader((D.parent/'manifest.tsv').open(),delimiter='\t')}
for n in ('sample_size_pilot','count_provenance'):
    prior.update(r['pmid'] for r in json.loads((D.parent/n/'selection.json').read_text()))
topic='(obesity[tiab] OR sleep[tiab] OR diet[tiab] OR "physical activity"[tiab] OR BMI[tiab])'
strata=['("model 1"[tiab] AND "model 2"[tiab] AND (adjusted[tiab] OR adjustment[tiab]))','(unadjusted[tiab] AND "adjusted for"[tiab] AND (regression[tiab] OR model[tiab]))']
def get(endpoint,params):
    url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'+endpoint+'?'+urlencode(params)
    return subprocess.check_output(['curl','-4','-fsS','--max-time','40','--retry','3','--retry-all-errors',url])
if __name__=='__main__':
    out=[]
    for st in strata:
        q=f'{topic} AND {st} AND hasabstract AND 2018:2024[dp] NOT (review[pt] OR protocol[ti])'
        d=json.loads(get('esearch.fcgi',dict(db='pubmed',term=q,retmax=100,sort='pub date',retmode='json')))['esearchresult']
        ranked=sorted(set(d['idlist'])-prior,key=lambda i:hashlib.sha256(('scope-test-v1/'+i).encode()).hexdigest())
        out.append(dict(query=q,raw=d['idlist'],ranked=ranked));time.sleep(.5)
    import itertools
    order=list(dict.fromkeys(i for pair in itertools.zip_longest(*(r['ranked'] for r in out)) for i in pair if i))
    with (D/'selection.json').open('x') as f:json.dump(dict(strata=out,order=order),f,indent=2)
    print([len(s['ranked']) for s in out])
