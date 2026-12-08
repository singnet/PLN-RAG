"""Matched analysis-ownership replay, based on the frozen Stage 1j harness. Ordinary store reads and proof-backed Stage 1e renderer."""
import json, sys, tempfile, uuid
from pathlib import Path
from types import SimpleNamespace

sys.path[:0] = ['/app', '/pilot/stroke_learner']
from core.senf import analysis_ownership as ownership
from config import get_settings
from core.service import PLNRAGService
from core.statement_validation import parse_expression as parse, render_expression as fmt
from parsers.canonical_pln_parser import CanonicalPLNParser
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
from pettachainer.pettachainer import PeTTaChainer
from reason import decode_frame, literal

E = Path('/exp')
W = json.loads((E / 'workload.json').read_text())
QUESTION = W['auxiliary_question']


def pretty(v):
    return v.replace('_', ' ')


def run(arm, split, paper):
    source_path = Path('/root_ws') / json.loads((E / 'papers.json').read_text())[split][paper]
    cap = json.loads(source_path.read_text())
    cfg = get_settings()
    assert not cfg.senf_source_adapter and cfg.senf_analysis_ownership == (arm != 'O')
    cfg.qdrant_collection = 'stage1g_' + uuid.uuid4().hex
    cfg.atomspace_path = tempfile.mkdtemp() + '/atoms.metta'
    parser = CanonicalPLNParser() if arm in 'AO' else CanonicalSENFPLNParser()
    srv = PLNRAGService(parser)
    draws = iter(cap['raw'])
    parser._generate = lambda *_: SimpleNamespace(**next(draws))
    out = E / 'pubmed' / split / paper
    out.mkdir(parents=True, exist_ok=True)
    try:
        ing = srv._ingest_single(cap['source']).model_dump()
        assert not ing['error'] and next(draws, None) is None
        store = srv._vector_store
        retrieved, _ = store.retrieve_context(QUESTION, 64)
        assert set(retrieved) == set(ing['atoms'])
        records = store.retrieve_senf_context(QUESTION, 64) if arm in 'BC' else []
        for r in records:
            assert parser._validated_recalled_senf(r), 'stored SENF record failed revalidation'
        text_records, _ = store.retrieve_text_context(QUESTION, 64)
        assert set(retrieved) == {a for r in text_records for a in r['pln']}
        frames, quantifiers = {}, {}
        for r in records:
            for c in r['senf']['constraints']:
                if c['kind'] == 'quantifier':
                    quantifiers[id(r), c['frame_id']] = c['value']
            for f in r['senf']['frames']:
                frames.setdefault((f['source_atom_id'], f['predicate_head']), []).append((r, f))
        ch = PeTTaChainer()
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
            h, x, y = map(literal, b)
            if '$' in x + y:
                continue
            slot, quantifier = None, None
            if arm in 'BC':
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
            h, x, y = map(literal, b)
            if '$' in x + y:
                continue
            slot, quantifier = None, None
            if arm in 'BC':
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
            elif arm == 'C':
                # Canonical has no frames. Read exactly the point's stored text and
                # use the same source qualification functions as the SENF annotator.
                views = set()
                for record in text_records:
                    if a not in record['pln']:
                        continue
                    text = record['nl']
                    units = adapter.unit_evidence(text)
                    abbrevs = adapter.abbreviations(text)
                    i = adapter.anchor_unit([x, y], units, abbrevs)
                    views.add(adapter.source_qualifications([x, y], units[i], abbrevs)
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
        delivered = {pool: list(dict.fromkeys(p['sentence'] for p in proofs if p['pool'] == pool and p['proofs']))
                     for pool in ('stated', 'derived')}
        result = dict(paper=paper, split=split, arm=arm, ingest=ing, records=records, text_records=text_records,
                      selected_premises=premises, withheld=withheld, rules=rules, queries=proofs,
                      delivered=delivered)
        if split == 'development' and arm == 'B':
            # Reuse a single provider translation across the evidence intervention.
            path = E / "question.json"
            query_draw = json.loads(path.read_text())
            parser._generate = lambda *_: SimpleNamespace(**query_draw)
            result['service_question'] = srv._reason("Which analysis adjusted for baseline sPAP?").model_dump()
        (out / f'{arm}.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
        print(json.dumps(dict(paper=paper, arm=arm, atoms=len(ing['atoms']), premises=len(premises),
                              withheld=len(withheld), stated=len(delivered['stated']),
                              derived=len(delivered['derived']))))
    finally:
        srv._vector_store.reset(); srv.close()


if __name__ == '__main__':
    run(*sys.argv[1:])
