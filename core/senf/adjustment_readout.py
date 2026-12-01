"""Source-backed adjustment readouts beside the original, unchanged SENF payload."""
from collections import defaultdict
from hashlib import sha256

from core.senf.adjustment_evidence import family_evidence, stage_evidence
from core.statement_validation import parse_expression, render_expression

KEY = "senf_adjustments"
ARITY = {"AdjustedFor": 2, "UsesModel": 2, "IsA": 2, "ModelFamilyMember": 2, "HazardRatio": 3}


def _facts(payload):
    entities = {e["entity_id"]: e["canonical_symbol"] for e in payload["entities"]}
    frames = {f["frame_id"]: f for f in payload["frames"]}
    by_atom = defaultdict(list)
    for frame in frames.values():
        by_atom[frame["source_atom_id"]].append(frame)

    def agrees(frame, body):
        if not isinstance(body, list) or not body or frame["predicate_head"] != body[0]:
            return False
        if (frame["polarity"] is not True or frame["modality"] or frame["clause_role"] != "fact"
                or frame["context"]["branch_id"] != "actual_root" or len(frame["roles"]) != len(body)-1):
            return False
        for pos, (role, term) in enumerate(zip(frame["roles"], body[1:])):
            f = role["filler"]
            if role["position"] != pos:
                return False
            if f["type"] == "frame_ref":
                child = frames.get(f["frame_id"])
                if not child or child["source_atom_id"] != frame["source_atom_id"] or not agrees(child, term):
                    return False
            elif f["type"] == "entity_ref":
                if entities.get(f["entity_id"]) != term:
                    return False
            elif f["type"] == "kind_ref":
                if f["canonical_symbol"] != term:
                    return False
            elif f["type"] == "value_ref":
                if render_expression(term) != f["value"]:
                    return False
            else:
                return False
        return True

    facts = defaultdict(list)
    for atom in payload["source_atoms"]:
        expr = parse_expression(atom)
        if not isinstance(expr, list) or len(expr) != 4 or expr[0] != ":":
            continue
        _, atom_id, body, _ = expr
        if not isinstance(body, list) or not body or not isinstance(body[0], str):
            continue
        if ARITY.get(body[0]) != len(body)-1:
            continue
        roots = [f for f in by_atom[atom_id] if agrees(f, body)]
        if len(roots) == 1:
            frame = roots[0]
            provenance = {"frame_id": frame["frame_id"], "source_atom_id": atom_id, "atom": atom,
                          "source_unit_id": frame["context"]["source_unit_id"]}
            facts[body[0]].append((body[1:], [r["filler"] for r in frame["roles"]], provenance))
    return facts


def adjustment_readout(payload, document):
    """Return only verified bindings or explicit missing/ambiguous evidence records."""
    heads = {f["predicate_head"] for f in payload["frames"]}
    if "AdjustedFor" not in heads or not heads.intersection({"IsA", "ModelFamilyMember", "HazardRatio"}):
        return None
    facts = _facts(payload)
    adjustments = defaultdict(list)
    for (owner, cov), fillers, src in facts["AdjustedFor"]:
        if all(f["type"] == "entity_ref" for f in fillers):
            adjustments[(owner, fillers[0]["entity_id"])].append((cov, src))

    bindings = []
    for (owner, entity), claims in adjustments.items():
        usage = [src for args, fs, src in facts["UsesModel"] if fs[1].get("entity_id") == entity]
        members = [(args[0], src) for args, fs, src in facts["IsA"]
                   if usage and fs[1].get("canonical_symbol") == owner and fs[0]["type"] == "entity_ref"]
        members.extend((args[1], src) for args, fs, src in facts["ModelFamilyMember"]
                       if fs[0].get("entity_id") == entity and fs[1]["type"] == "entity_ref")
        if members:
            names = sorted({name for name, _ in members})
            for cov, src in claims:
                evidence = family_evidence(document, owner, names, cov)
                bindings.append({"type": "family_adjustment", "owner": owner, "owner_entity": entity,
                                 "members": names, "covariate": cov, "parsed_region": evidence,
                                 "sources": [src, *usage, *(s for _, s in members)]})

        for (first, second, point), fs, src in facts["HazardRatio"]:
            if not (isinstance(point, list) and len(point) == 2 and point[0] == "PointMass"):
                continue
            if fs[0].get("entity_id") == entity and fs[1]["type"] == "entity_ref":
                endpoint, exposure = second, None
            elif (fs[1].get("entity_id") == entity and fs[0]["type"] == "frame_ref"
                  and isinstance(first, list) and len(first) == 3 and first[0] == "Association"
                  and all(isinstance(s, str) for s in first[1:])):
                exposure, endpoint = first[1:]
            else:
                continue
            covariates = [cov for cov, _ in claims]
            evidence = stage_evidence(document, endpoint, point[1], covariates)
            bindings.append({"type": "stage_estimate", "owner": owner, "owner_entity": entity,
                             "endpoint": endpoint, "exposure": exposure, "estimate": point[1],
                             "covariates": covariates, "sources": [src, *(s for _, s in claims)],
                             "parsed_region": evidence})
    if bindings:
        supported = [b for b in bindings if b["parsed_region"]["status"] == "supported"]
        unresolved = [b for b in bindings if b["parsed_region"]["status"] != "supported"]
        return {"version": 1, "document_sha256": sha256(document.encode()).hexdigest(),
                "records": supported, "unresolved": unresolved}
    return None
