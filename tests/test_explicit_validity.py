from dataclasses import replace

import pytest

from core.parser import ParseResult
from core.senf.explicit_validity import attachments, scoped_atoms, validity_inputs
from core.senf.extractor import extract_senf
from core.senf.types import SENF_PAYLOAD_KEY, senf_from_payload, senf_to_payload
from parsers.canonical_pln_parser import CanonicalPLNParser
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser


SOURCE = 'The latch is sealed from 2025-03-01 through 2025-03-10 inclusive.'
FACT = '(: seal (Sealed latch) (STV 0.8 0.7))'
RULE = '(: usable (Implication (Premises (Sealed $x) (Powered $x)) (Conclusions (Ready $x))) (STV 1 1))'
POWER = '(: power (Powered latch) (STV 1 1))'
QUERY = '(: $prf (Ready latch) $tv)'


def parser(monkeypatch):
    monkeypatch.setattr(CanonicalPLNParser, '__init__', lambda self: None)
    p = CanonicalSENFPLNParser()
    p._counterfactual_enabled = p._explicit_validity = True
    p._use_vector_context = False
    return p


def seed(p):
    p._generate = lambda *_: ParseResult(statements=[FACT, POWER, RULE])
    result = p.parse(SOURCE, [])
    point = dict(nl=SOURCE, pln=result.statements, **p.prepare_ingest(result, result.statements))
    p.commit_ingest(result)
    return point


@pytest.mark.parametrize('day,allowed', [('01',True), ('10',True), ('11',False), (None,False)])
def test_actual_point_query_and_restart(monkeypatch, day, allowed):
    p = parser(monkeypatch)
    point = seed(p)
    assert FACT not in point['pln']
    assert senf_from_payload(point[SENF_PAYLOAD_KEY]) is not None
    restored = parser(monkeypatch)
    restored._use_vector_context = True
    class Store:
        def retrieve_senf_context(self, text, top_k):
            return [point]
    restored._vector_store = Store()
    for current in (restored, p):
        current._generate = lambda *_: ParseResult(queries=[QUERY])
        q = 'Is the latch ready' + (f' on 2025-03-{day}?' if day else '?')
        r = current.parse_query(q, point['pln'])
        assert r.queries == [QUERY]
        assert r.diagnostics['candidate_temporal_plans'][0]['isolated']
        atoms, = r.candidate_trusted_transient_statements
        assert any('(Sealed latch)' in a for a in atoms) == allowed
        assert any('stage7_actual_root_power ' in a for a in atoms)
        if allowed:
            assert any('(STV 0.8 0.7)' in a for a in atoms)


def test_legacy_same_body_repeated_and_independent():
    other = SOURCE.replace('03-01','04-01').replace('03-10','04-10')
    r = extract_senf('doc', SOURCE + ' ' + other, [FACT])
    hits = attachments(r.source_units, FACT)
    assert len(hits) == 2
    assert all((SOURCE+' '+other)[slice(*h.bounds_span)] == f'{h.start} through {h.end}' for h in hits)
    copy, _ = validity_inputs([r], 'on 2025-04-05?')
    assert copy[0].source_atoms == [FACT]
    copy, _ = validity_inputs([r], 'on 2025-03-05 or 2025-04-05?')
    assert not copy[0].source_atoms
    assert r.source_atoms == [FACT]
    independent = extract_senf('doc2','The latch is sealed.',[FACT])
    copy, _ = validity_inputs([r,independent], 'on 2025-05-05?')
    assert [x.source_atoms for x in copy] == [[],[FACT]]
    both = extract_senf('doc3', SOURCE + ' The latch is sealed.', [FACT])
    assert FACT in scoped_atoms(both.source_units,[FACT])


def test_stale_or_conflicting_bounds_do_not_authorize():
    r = extract_senf('doc',SOURCE,[FACT])
    stored = extract_senf('doc',SOURCE,scoped_atoms(r.source_units,[FACT]))
    interval, = stored.validity_intervals
    stored.validity_intervals = [replace(interval,start='2025-01-01')]
    theory,evidence = validity_inputs([stored], 'on 2025-03-05?')
    assert evidence and not evidence[0]['allowed']
    assert not any('(Sealed latch)' in a for a in theory[0].source_atoms)
    assert senf_to_payload(r)['source_atoms'] == [FACT]


def test_unrelated_goals_keep_original_candidates(monkeypatch):
    p = parser(monkeypatch)
    point = seed(p)
    q='(: $prf (Powered latch) $tv)'
    p._generate=lambda *_: ParseResult(queries=[q])
    baseline=p.parse_query('Is the latch powered?',point['pln'])
    p._explicit_validity=False
    assert p.parse_query('Is the latch powered?',point['pln']).queries==baseline.queries
    assert not any(x.get('isolated') for x in baseline.diagnostics['candidate_temporal_plans'])


def test_unrestricted_duplicate_does_not_authorize_a_sibling_or_actual_query():
    from core.senf.temporal import compile_branch_theory
    from core.senf.types import Context
    scoped = '(: local (InContext proposed none (Sealed latch)) (STV 0.8 0.7))'
    branch = '(: proposal (BranchContext proposed actual_root projected 0.5) (STV 1 1))'
    for atoms in ([branch,scoped,FACT],[FACT,scoped,branch]):
        r=extract_senf('doc','Under the proposal the latch is sealed.',atoms)
        assert FACT not in scoped_atoms(r.source_units,atoms)
        records,_=validity_inputs([r],'Is the latch sealed?')
        actual,_=compile_branch_theory(records,Context('q'))
        proposed,_=compile_branch_theory(records,Context('q',branch_id='proposed'))
        assert actual == []
        assert any('(Sealed latch) (STV 0.4 0.35)' in a for a in proposed)


def test_branch_index_on_restart_and_later_actual_query(monkeypatch):
    p=parser(monkeypatch)
    facts=['(: proposal (BranchContext proposed actual_root projected 0.5) (STV 1 1))',
           '(: local (InContext proposed none (Sealed latch)) (STV 1 1))',POWER,RULE]
    text='In the proposed layout the latch is sealed and powered.'
    p._generate=lambda *_: ParseResult(statements=facts)
    r=p.parse(text,[])
    point=dict(nl=text,pln=r.statements,**p.prepare_ingest(r,r.statements))
    calls=[]
    class Store:
        def retrieve_senf_context(self, text, k):
            calls.append('semantic')
            return [point]
        def retrieve_senf_branch_context(self, branch, k):
            calls.append(branch)
            return [point]
    p=parser(monkeypatch)
    p._use_vector_context=True
    p._vector_store=Store()
    for branch in ('proposed','actual_root','proposed'):
        q=QUERY if branch=='actual_root' else '(: $prf (InContext proposed none (Ready latch)) $tv)'
        p._generate=lambda *_: ParseResult(queries=[q])
        r=p.parse_query('Is the latch ready?',point['pln'])
        assert r.queries==[QUERY]
        theory,=r.candidate_trusted_transient_statements
        assert any('(Sealed latch)' in a for a in theory)==(branch=='proposed')
    assert 'semantic' in calls and 'proposed' in calls


@pytest.mark.parametrize('translations', [[],[QUERY,'(: $prf (Powered latch) $tv)']])
def test_missing_or_conflicting_translation_cannot_fall_back(monkeypatch,translations):
    p=parser(monkeypatch)
    point=seed(p)
    p._generate=lambda *_: ParseResult(queries=list(translations))
    result=p.parse_query('Is the latch ready on 2025-03-11?',point['pln'])
    assert not result.queries
    assert result.diagnostics['stage7_rejection']


def test_unmarked_to_endpoint_is_ambiguous_but_middle_day_is_supported():
    r=extract_senf('doc',SOURCE.replace('through','to').replace(' inclusive',''),[FACT])
    for day,allowed in [('05',True),('10',False)]:
        records,evidence=validity_inputs([r],f'on 2025-03-{day}?')
        assert bool(records[0].source_atoms)==allowed
        assert evidence[0]['reason']==('within_bounds' if allowed else 'ambiguous_end_boundary')


@pytest.mark.parametrize('legacy', [False, True])
def test_rejected_translation_cannot_retry_as_an_unrelated_fact(monkeypatch, legacy):
    p = parser(monkeypatch)
    p._explicit_validity = not legacy
    point = seed(p)
    p._explicit_validity = True
    neighbor = '(: $prf (Powered latch) $tv)'
    draws = iter([[], [neighbor]])
    p._generate = lambda *_: ParseResult(queries=next(draws))
    r = p.parse_query('Is the latch ready on 2025-03-11?', point['pln'])
    assert r.queries == []
    assert r.diagnostics['stage7_rejection']
    assert next(draws) == [neighbor]


def test_scoped_flat_hit_cannot_bypass_missing_context_record(monkeypatch):
    p = parser(monkeypatch)
    point = seed(p)
    restored = parser(monkeypatch)
    restored._generate = lambda *_: ParseResult(queries=[QUERY])
    result = restored.parse_query('Is the latch ready on 2025-03-11?', point['pln'])
    assert not result.queries
    assert result.diagnostics['stage7_rejection'] == 'missing source records for scoped query'
