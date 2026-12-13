"""Matched analysis-ownership replay, based on the frozen Stage 1j harness. Ordinary store reads and proof-backed Stage 1e renderer."""
import json, sys, tempfile, uuid
from pathlib import Path
from types import SimpleNamespace

sys.path[:0] = ['/app', '/pilot/stroke_learner']
from core.senf import analysis_ownership as ownership
from core.statement_validation import parse_expression as parse, render_expression as fmt
from core.classification_scope import premise_decisions, project_bindings
from experiments.analysis_ownership.frame import decode_frame, literal

E = Path('/exp')
DEFAULT_WORKLOAD = Path(__file__).with_name('offline') / 'workload.json'
W = json.loads(((E / 'workload.json') if (E / 'workload.json').exists() else DEFAULT_WORKLOAD).read_text())
QUESTION = W['auxiliary_question']


def pretty(v):
    return v.replace('_', ' ')


def rehearse_records(arm, split, paper, ing, records, text_records, retrieved, comparison_enabled=False, *,
                     qualifier_scope=False, classification_metadata=None, canonical_adapter=None,
                     chainer_factory=None, explicit_validity=False):
    # Each invocation owns its proof context. A replay can inspect captured proof
    # certificates by supplying an explicit backend; live rehearsal uses PeTTa.
    if chainer_factory is None:
        from pettachainer.pettachainer import PeTTaChainer
        chainer_factory = PeTTaChainer
    decisions = {}
    if qualifier_scope and classification_metadata is None:
        classification_metadata = project_bindings(paper, records)
    if qualifier_scope:
        retrieved = list(retrieved)
        decisions = premise_decisions(paper, retrieved, W["classification"], text_records, classification_metadata)
    frames, quantifiers = {}, {}
    for r in records:
        for c in r['senf']['constraints']:
            if c['kind'] == 'quantifier':
                quantifiers[id(r), c['frame_id']] = c['value']
        for f in r['senf']['frames']:
            frames.setdefault((f['source_atom_id'], f['predicate_head']), []).append((r, f))
    bounded = {}
    if explicit_validity:
        from core.senf.explicit_validity import attachments, supported_occurrences, unqualified_occurrence
        from core.senf.extractor import _segment_source_units
        independent = set()
        for index, record in enumerate(text_records):
            units = _segment_source_units(f'{paper}:{index}', record['nl'])
            usable = set(supported_occurrences(units, record['pln']))
            for atom in record['pln']:
                if atom not in usable:
                    bounded.setdefault(atom, []).append(f'{paper}:{index}')
                evidence = attachments(units, atom)
                if evidence:
                    bounded.setdefault(atom, []).extend(hit.unit for hit in evidence)
                if unqualified_occurrence(units, atom):
                    independent.add(atom)
        for atom in independent:
            bounded.pop(atom, None)
    ch = chainer_factory()
    proofs, premises, projections, rules, withheld = [], [], [], [], []

    def rule(name, before, after):
        a = f'(: s1_rule_{name} (Implication (Premises {before}) (Conclusions {after})) (STV 1 1))'
        ch.add_atom(a); rules.append(a)

    def prove(body, kind, sentence, origins):
        q = f'(: $prf {body} $tv)'
        pr = [str(x) for x in (ch.query(q, timeout_sec=12) or [])]
        proofs.append(dict(query=q, proofs=pr, pool=kind, sentence=sentence, origins=origins))

    # Stabilize pool order using the common source order after retrieval.
    for a in sorted(set(retrieved), key=ing['atoms'].index):
        expr = parse(a)
        if len(expr) != 4 or not isinstance(expr[2], list):
            continue
        _, sid, b, tv = expr
        if b[0] == ownership.HEAD:
            if len(b) != 4 or arm == 'C' or not sid.startswith("own_"):
                continue
            key, owner, cov = b[1:]
            origin = None
            if arm == 'B':
                certs = [(r, f) for r, f in frames.get((sid, b[0]), [])
                         if a in r['pln'] and ownership.frame_assignment(f, r['senf']) == (key, owner, cov)]
                if not certs:
                    withheld.append(dict(atom=a,reason='missing source-warranted binding'))
                    continue
                r,f = certs[0]
                key, owner, cov = ownership.frame_assignment(f, r['senf'])
                span=f['frame_span']
                origin = dict(id=f['frame_id'], roles=f['roles'], span=span,
                              quote=r['nl'][span['start']:span['end']],source_unit=f['context']['source_unit_id'])
            ch.add_atom(a)
            premises.append(dict(atom=a,body=[ownership.HEAD,key,owner,cov],frame=origin,quantifier=None))
            continue
        if len(b) != 3 or b[0] not in W['classification'] + W['adjustment']:
            continue
        if a in bounded:
            withheld.append(dict(atom=a, reason='unrestricted renderer cannot express source context', source_units=bounded[a]))
            continue
        h, x, y = map(literal, b)
        if '$' in x + y:
            continue
        slot, quantifier = None, None
        certified = False
        if qualifier_scope and h in W['classification']:
            decision = decisions.get(a, {"verdict":"abstain"})
            certified = decision['verdict'] == 'admit'
            if decision['verdict'] in ('withhold', 'abstain'):
                withheld.append(dict(atom=a, reason=decision['verdict']))
                continue
        if not certified and arm in 'BC':
            candidates = [(r, f) for r, f in frames.get((sid, h), [])
                          if a in r['pln'] and f['polarity'] and f['clause_role'] == 'fact']
            # The same proposition can be stated in several source batches. Several
            # frames are one premise only when they decode alike and agree on
            # modality and quantifier; any disagreement withholds the atom.
            decoded = [decode_frame(f, r['senf']) for r, f in candidates]
            views = {(f['modality'], quantifiers.get((id(r), f['frame_id']))) for _, f in candidates}
            if not candidates or len(views) != 1:
                withheld.append(dict(atom=a, reason='missing or disagreeing positive frames')); continue
            if any([head, *args] != [h, x, y] for head, args in decoded):
                withheld.append(dict(atom=a, reason='frame filler differs', decoded=decoded)); continue
            r, f = candidates[0]
            if f['modality']:
                withheld.append(dict(atom=a, reason='source sentence is hedged', modality=f['modality'])); continue
            quantifier = quantifiers.get((id(r), f['frame_id']))
            slot = dict(id=f['frame_id'], roles=f['roles'], source_unit=(f.get('context') or {}).get('source_unit_id'),
                        quantifier=quantifier)
        elif not certified and canonical_adapter is not None:
            views = set()
            for record in text_records:
                if a in record['pln']:
                    units = canonical_adapter.unit_evidence(record['nl'])
                    abbreviations = canonical_adapter.abbreviations(record['nl'])
                    i = canonical_adapter.anchor_unit([x, y], units, abbreviations)
                    views.add(canonical_adapter.source_qualifications([x, y], units[i], abbreviations)
                              if i is not None else (None, None))
            if len(views) != 1 or next(iter(views))[0]:
                withheld.append(dict(atom=a, reason='hedged or inconsistent source evidence'))
                continue
            _, quantifier = views.pop()
        ch.add_atom(a)
        premises.append(dict(atom=a, body=b, frame=slot, quantifier=quantifier))
    for h in W['adjustment']:
        rule(h, f'({h} $x $y)', '(UsesAdjustment $x)')
    for h in W['classification']:
        for parent in ('IsA', 'Stage1Parent'):
            rule(h + '_' + parent, f'({h} $x $y) ({parent} $y $z)', '(BroaderType $x $z)')
    for i, (y, z) in enumerate(W['taxonomy'].items()):
        a = f'(: s1_tax_{i} (Stage1Parent {y} {z}) (STV 1 1))'
        ch.add_atom(a); rules.append(a)
    qualified = {literal(p['body'][1]) + '|' + literal(p['body'][2]) for p in premises if p['quantifier']}
    for p in premises:
        if p['body'][0] == ownership.HEAD:
            _, key, owner, cov = p['body']
            rule_name = 'analysis_owner'
            if not any('s1_rule_analysis_owner ' in r for r in rules):
                rule(rule_name, '(AnalysisAdjustment $id $owner $cov)', '(ReportedAdjustment $id $owner $cov)')
            prove(f'(ReportedAdjustment {key} {owner} {cov})', 'stated',
                  ownership.render(owner,cov), [p['atom']])
            continue
        h, x, y = map(literal, p['body'])
        kind = 'classification' if h in W['classification'] else 'adjustment'
        sentence = W['templates'][kind].format(x=pretty(x), y=pretty(y))
        if p['quantifier']:
            sentence = sentence[:-1] + f" ({p['quantifier']}, not all)."
        prove(fmt(p['body']), 'stated', sentence, [p['atom']])
        if kind == 'adjustment':
            projections.append((f'(UsesAdjustment {x})', W['templates']['UsesAdjustment'].format(x=pretty(x)), p['atom']))
        elif not p['quantifier']:
            parents = [W['taxonomy'][y]] if y in W['taxonomy'] else []
            parents.extend(literal(k['body'][2]) for k in premises
                           if k['body'][0] == 'IsA' and literal(k['body'][1]) == y
                           and f"{y}|{literal(k['body'][2])}" not in qualified)
            for z in parents:
                projections.append((f'(BroaderType {x} {z})', W['templates']['BroaderType'].format(x=pretty(x), y=pretty(z)), p['atom']))
    for q, s in dict.fromkeys((q, s) for q, s, _ in projections):
        prove(q, 'derived', s, [a for query, _, a in projections if query == q])
    if comparison_enabled:
        from experiments.analysis_ownership.comparison import project_comparisons

        def admit(atom, sid, body):
            if arm not in 'BC':
                return True
            candidates = [(r, f) for r, f in frames.get((sid, body[0]), []) if atom in r['pln']]
            return bool(candidates) and all(
                f['polarity'] and f['clause_role'] == 'fact' and not f['modality']
                and not quantifiers.get((id(r), f['frame_id']))
                and decode_frame(f, r['senf']) == (body[0], body[1:])
                for r, f in candidates
            )

        project_comparisons(sorted(set(retrieved), key=ing['atoms'].index), premises, admit, ch, rule, prove)
    delivered = {pool: list(dict.fromkeys(p['sentence'] for p in proofs if p['pool'] == pool and p['proofs']))
                 for pool in ('stated', 'derived')}
    result = dict(paper=paper, split=split, arm=arm, ingest=ing, records=records, text_records=text_records,
                  selected_premises=premises, withheld=withheld, rules=rules, queries=proofs,
                  delivered=delivered)
    if qualifier_scope:
        admitted = {p["atom"] for p in premises}
        exclusions = {p["atom"]: p["reason"] for p in withheld}
        for atom, decision in decisions.items():
            decision["premise_admitted"] = atom in admitted
            decision["selector_outcome"] = exclusions.get(atom, "selected" if atom in admitted else "ineligible")
        result["classification_decisions"] = list(decisions.values())
    return result


def run(arm, split, paper, comparison_enabled=False, qualifier_scope=False):
    from config import get_settings
    from api.models import IngestSource
    from core.service import PLNRAGService
    from parsers.canonical_pln_parser import CanonicalPLNParser
    from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser

    source_path = Path('/root_ws') / json.loads((E / 'papers.json').read_text())[split][paper]
    cap = json.loads(source_path.read_text())
    cfg = get_settings()
    assert (qualifier_scope or not cfg.senf_source_adapter) and cfg.senf_analysis_ownership == (arm != 'O')
    from core.senf import source_adapter
    cfg.qdrant_collection = 'stage1g_' + uuid.uuid4().hex
    cfg.atomspace_path = tempfile.mkdtemp() + '/atoms.metta'
    parser = CanonicalPLNParser() if arm in 'AO' else CanonicalSENFPLNParser()
    srv = PLNRAGService(parser)
    draws = iter(cap['raw'])
    parser._generate = lambda *_: SimpleNamespace(**next(draws))
    destination = E / 'qualifier-scope' if qualifier_scope else E
    if cfg.senf_explicit_validity_enabled:
        destination = destination / 'explicit-validity'
    out = destination / 'pubmed' / split / paper
    out.mkdir(parents=True, exist_ok=True)
    try:
        ing = srv._ingest_single(cap['source'], IngestSource(document_id=paper.removesuffix('-deleted'))).model_dump()
        assert not ing['error'] and next(draws, None) is None
        store = srv._vector_store
        retrieved, _ = store.retrieve_context(QUESTION, 64)
        assert set(retrieved) == set(ing['atoms'])
        records = store.retrieve_senf_context(QUESTION, 64) if arm in 'BC' else []
        for r in records:
            assert parser._validated_recalled_senf(r), 'stored SENF record failed revalidation'
        text_records, _ = store.retrieve_text_context(QUESTION, 64)
        assert set(retrieved) == {a for r in text_records for a in r['pln']}
        result = rehearse_records(arm, split, paper, ing, records, text_records, retrieved, comparison_enabled,
                                  qualifier_scope=qualifier_scope,
                                  explicit_validity=cfg.senf_explicit_validity_enabled,
                                  canonical_adapter=source_adapter if cfg.senf_source_adapter and arm in 'AO' else None)
        if split == 'development' and arm == 'B':
            # Reuse a single provider translation across the evidence intervention.
            path = E / "question.json"
            query_draw = json.loads(path.read_text())
            parser._generate = lambda *_: SimpleNamespace(**query_draw)
            result['service_question'] = srv._reason("Which analysis adjusted for baseline sPAP?").model_dump()
        (out / f'{arm}.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
        print(json.dumps(dict(paper=paper, arm=arm, atoms=len(ing['atoms']), premises=len(result["selected_premises"]),
                              withheld=len(result["withheld"]), stated=len(result['delivered']['stated']),
                              derived=len(result['delivered']['derived']))))
    finally:
        srv._vector_store.reset(); srv.close()


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser()
    for name in ("arm", "split", "paper"):
        cli.add_argument(name)
    cli.add_argument("--comparison-enabled", action="store_true")
    cli.add_argument("--qualifier-scope", action="store_true")
    run(**vars(cli.parse_args()))
