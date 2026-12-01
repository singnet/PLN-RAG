import csv
from common import D,read

def table(prefix,name):
    data=D/(prefix+"per-study.tsv")
    rows=list(csv.DictReader(data.open(),delimiter="\t"))
    lines=["# Per-study outcomes","","X includes the Card 3 adjustment entry. Y adds the sample-size entry. Each cell gives the credited count in X and Y over its denominator. A zero denominator means no opportunity. Fidelity counts distinct inventory targets. Evidence links count frames, including alternate signatures. Both arms share the same source-unit IDs and offsets.","",
    "| PMID | Relation | Explicit roles X → Y / exact frames | Faithful X → Y / targets | Paper support X → Y / targets | Specific support X → Y / specific targets | Supporting links / outputs | Alternative-only targets |",
    "|---|---|---:|---:|---:|---:|---:|---:|"]
    def line(r):
        def arm(k,d):return f'{r["x_"+k]} → {r["y_"+k]} / {r[d]}'
        return "| "+" | ".join([r["pmid"],r["relation"],arm("roles","eligible"),arm("faithful","targets"),arm("paper","targets"),arm("specific","specific_targets"),f'{r["link_correct"]} / {r["outputs"]}',str(r["alternative_only_targets"])])+" |"
    for r in rows:lines.append(line(r))
    for rel,r in read(D/(prefix+"totals.json")).items():lines.append(line(dict(**r,pmid="**Total**",relation=rel)))
    lines.extend(["",f"[Complete per-study metrics]({data.name}) · [Totals by relation]({prefix}totals.json)"])
    (D/name).write_text("\n".join(lines)+"\n")

table("","initial-study-table.md")
if (D/"separate-per-study.tsv").exists():table("separate-","study-table.md")
