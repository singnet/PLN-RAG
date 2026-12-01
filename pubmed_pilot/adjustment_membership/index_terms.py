"""Deduplicate paper expressions across anonymous packets for consistent source review."""
from blind import D,read,save
import re
focus=re.compile("adjust|confound|covaria|control|model|regress|sensitivity|cox|accounted|accounting|predictor|prevalenceratio|hazardratio|include|enter|corrected|conditioned",re.I)
if __name__=="__main__":
    folder=D/"terms"
    for p in read(D/"inventory.json"):
        dest=folder/(p+".json")
        fs=sorted((D/"packets").glob(p+"-*.json"))
        if len(fs)!=3 or dest.exists():continue
        terms=sorted({r["term"] for path in fs for r in read(path).values()},key=lambda t:(not bool(focus.search(t)),t))
        save(dest,{str(i):t for i,t in enumerate(terms,1)})
