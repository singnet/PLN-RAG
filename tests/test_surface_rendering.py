from core.symbol_normalization import canonical_symbol


def test_normalization_handles_named_entities_and_irregular_forms():
    for source, target in {"United_States": "united_states", "indices": "index", "kinetics": "kinetics",
                           "HbA1c": "hba1c", "mice": "mouse", "children": "child"}.items():
        assert canonical_symbol(source) == target


def test_legacy_kind_surface_requires_unique_wording():
    from core.senf.surface_rendering import filler_surface
    kind = "circulating_inflammatory_indice"
    units = [{"text": "Circulating inflammatory indices were collected."}]
    record = {"nl": units[0]["text"], "senf": {"source_units": units, "mentions": []}}
    role = {"filler": {"type": "kind_ref"}}
    assert filler_surface(record, {}, role, kind) == "Circulating inflammatory indices"
    units.append({"text": "The circulating inflammatory index was assessed."})
    assert filler_surface(record, {}, role, kind) == kind.replace("_", " ")
    assert canonical_symbol("United States") == canonical_symbol("United_States")
