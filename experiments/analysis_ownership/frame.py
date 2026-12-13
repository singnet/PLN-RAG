"""Frozen Stage 1 literal and role decoder, independent of the proof runtime."""

from core.statement_validation import render_expression as fmt


def literal(atom):
    return fmt(atom) if isinstance(atom, list) else atom


def decode_frame(frame, senf):
    entities = {e["entity_id"]: e["canonical_symbol"] for e in senf["entities"]}
    frames = {f["frame_id"]: f for f in senf["frames"]}

    def value(f):
        if "entity_id" in f:
            return entities[f["entity_id"]]
        if "frame_id" in f:
            h, slots = decode_frame(frames[f["frame_id"]], senf)
            return "(" + " ".join([h, *slots]) + ")"
        return str(f.get("canonical_symbol", f.get("value")))

    return frame["predicate_head"], [
        value(r["filler"]) for r in sorted(frame["roles"], key=lambda r: r["position"])
    ]
