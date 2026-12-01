"""Independent review index of stored excerpts; no condition labels."""
from review_source import annotations
from blind import D,read,save
for p,table in annotations.items():
    terms=read(D/"terms"/(p+".json"))
    positive={terms[k] for k,cs in table.items() if any(c["status"]=="supported" for c in cs)}
    fs=sorted((D/"packets").glob(p+"-*.json"))
    if len(fs)!=3:continue
    sentences=sorted({f["excerpt"] for path in fs for r in read(path).values() if r["term"] in positive
                      for f in r["frames"].values() if f["excerpt"]})
    save(D/"link-index"/(p+".json"),{str(i):v for i,v in enumerate(sentences,1)})
