"""Render the pinned DSPy chat input offline and join it to the saved generation and frames."""
import hashlib
import json
import sys
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path[:0] = ["/app", str(D.parent), str(D.parent / "scope_followup")]
from compare_prompt_cost import ChatAdapter, content_hash, inputs, load_program, pln_spec
from score import packet, read

model = load_program(Path("/app/data/simba_canonical_pln.json")).nl2pln.predict
traces = []
for pmid, numbers in (("39227021", [3]), ("39423936", [1, 2])):
    root = D.parent / "scope_followup/fresh/candidate" / pmid
    run = root / read(root / "complete.json")["attempt"]
    frames, links = packet(root)
    ingest = read(run / "ingest.json")
    tape = read(run / "generation.json")
    for n in numbers:
        batch = ingest["batches"][n-1]
        calls = tape["calls"][batch["generation_start"]:batch["generation_stop"]]
        captured = []
        for call in calls:
            assert call["pln_spec_sha256"] == content_hash(str(pln_spec))
            messages = ChatAdapter().format(model.signature, model.demos, inputs(call))
            captured.append(dict(sentences=call["sentences"], context=call["context"], messages=messages,
                                 document_cue=[s for s in call["context"] if s.startswith("; This document refers")],
                                 raw_statements=call["statements"]))
        traces.append(dict(pmid=pmid,batch=n,text_units=batch["text_units"],calls=captured,
                           parsed=batch["parser_atoms"],accepted=batch["accepted_atoms"],
                           frames={k:dict(frame=f,excerpt=links[k]) for k,f in frames.items() if k.startswith(f"F{n}.")}))
(D / "development-trace.json").write_text(json.dumps(traces,ensure_ascii=False,indent=2)+"\n")
