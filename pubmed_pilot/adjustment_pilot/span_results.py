"""Compare the frozen judgments with the supplemental resolved-span assessment."""
import csv
from heldout_replay import HERE, read


def main():
    scores = read(HERE/"scoring.json")
    checked = read(HERE/"span-check-scores.json")
    spans = read(HERE/"span-audit.json")
    fields = ("exact_frames","correct_source_unit","primary_A_faithful","primary_B_faithful",
              "resolved_A_faithful","resolved_B_faithful","resolved_A_correct_pairs","resolved_B_correct_pairs",
              "resolved_additional_faithful","resolved_corrected_errors","resolved_new_unsupported",
              "resolved_wrong_fillers","resolved_lost_faithful")
    rows = []
    for pmid,study in scores.items():
        primary = study["claims"]
        confirmed = checked.get(pmid,study)["claims"]
        def links(claims):
            return sorted((tuple(sorted(c["source_ids"])), tuple(sorted(c["exact_frame_ids"]))) for c in claims)
        if links(primary)!=links(confirmed):
            raise ValueError("Reassessment coverage changed")
        rows.append([pmid,len(spans[pmid]),sum(c["x"]["matches_inventory"] for c in spans[pmid]),
            *[sum(c[k] for c in claims) for claims,k in ((primary,"x_faithful"),(primary,"y_faithful"),
              (confirmed,"x_faithful"),(confirmed,"y_faithful"),(confirmed,"x_pair_correct"),(confirmed,"y_pair_correct"))],
            sum(c["y_faithful"] and not c["x_faithful"] for c in confirmed),
            sum(c["x_unsupported"] and c["y_faithful"] and not c["y_unsupported"] for c in confirmed),
            sum(c["y_unsupported"] and not c["x_unsupported"] for c in confirmed),
            sum(c["y_wrong_binding"] for c in confirmed),
            sum(c["x_faithful"] and not c["y_faithful"] for c in confirmed)])
    with (HERE/"span-results.tsv").open("w") as f:
        w = csv.writer(f,delimiter="\t")
        w.writerow(("pmid",*fields))
        w.writerows(rows)
        w.writerow(["TOTAL",*[sum(col) for col in list(zip(*rows))[1:]]])


if __name__=="__main__":
    main()
