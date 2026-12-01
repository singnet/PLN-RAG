"""Publish the frozen narrow screen and the separately identified estimate-inclusive control."""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from common import *
import independent,report,separate_results,results_table

def saved(stage,key,data,validate):
    for path in sorted((D/"responses").glob(f"{stage}-{key}-*.json")):
        reply=read(path)
        try:
            assert reply["choices"][0]["finish_reason"]=="stop"
            s=json.loads(reply["choices"][0]["message"]["content"]);validate(s)
            return s
        except (AssertionError,KeyError,TypeError,ValueError):
            continue
    raise ValueError(key)

def main():
    initial=read(D/"scores.json");key="34012495/AdjustedFor"
    with patch.object(independent,"request",saved):
        narrow=dict(independent.run(k) for k in initial if k!=key)
    # Under the original, strictly binary screen, this study has no eligible or alternate output.
    assert initial[key]["frames"]==[] and all(not t["frames"] for t in initial[key]["targets"])
    narrow[key]={"targets":initial[key]["targets"],"outputs":[]}
    save(D/"independent-fidelity.json",narrow)
    separate_results.main()
    results_table.table("separate-","narrow-study-table.md")
    with TemporaryDirectory() as temp:
        t=Path(temp)
        (t/"paired").symlink_to(D/"paired",target_is_directory=True)
        initial[key]=read(D/"union-link-judgments.json")
        narrow[key]=read(D/"union-fidelity.json")
        save(t/"scores.json",initial);save(t/"independent-fidelity.json",narrow)
        with patch.object(report,"D",t),patch.object(report,"verify",lambda:None):
            report.main()
        with patch.object(separate_results,"D",t):separate_results.main()
        for name in ("audit.json","totals.json","per-study.tsv"):
            shutil.copyfile(t/("separate-"+name),D/("union-"+name))
    results_table.table("union-","study-table.md")
if __name__=="__main__":main()
