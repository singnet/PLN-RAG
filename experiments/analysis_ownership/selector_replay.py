"""Replay the saved post-retrieval boundary; never constructs an embedding or invokes DSPy."""
import json
import sys
from pathlib import Path

from rehearse import rehearse_records
from core.statement_validation import parse_expression

def run(paper, arm):
    saved = json.loads((Path('/saved/pubmed/fresh') / paper / f'{arm}.json').read_text())
    for mode in ('before', 'after', 'remove'):
        if mode == 'remove' and paper != '11723514':
            continue
        ing = dict(saved['ingest'])
        hits = [a for record in saved['text_records'] for a in record['pln']]
        assert set(hits) == set(ing['atoms'])
        records = saved['records']
        if mode == 'remove':
            # Redact one incidence in the comparison; the other two incidences,
            # the relation arity, all model types, and all rules stay fixed.
            from copy import deepcopy
            from core.parser import ParseResult
            from core.senf.features import FeatureBatch
            from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser
            def redact(atom):
                return (atom.replace('model_1 model_2 model_3', 'model_1 unspecified_owner model_3')
                        if parse_expression(atom)[1] == 'age_adjusted_or_similar' else atom)
            ing['atoms'] = [redact(a) for a in ing['atoms']]
            hits = [redact(a) for a in hits]
            records = deepcopy(records)
            if records:
                from config import get_settings
                get_settings().senf_role_registry_path = '/saved/registry.json'
                parser = CanonicalSENFPLNParser()
                for r in records:
                    revised = [redact(a) for a in r['pln']]
                    if revised != r['pln']:
                        r['pln'] = revised
                        state = (r['senf']['sentence_id'], r['nl'], FeatureBatch())
                        r.update(parser.prepare_ingest(ParseResult(parser_state=state), revised))
                        assert parser._validated_recalled_senf(r)
        result = rehearse_records(arm, 'fresh', paper, ing, records, saved['text_records'],
                                  hits, mode != 'before')
        if mode == 'before':
            assert result['delivered'] == saved['delivered'], (paper, arm, 'baseline drift')
        out = Path('/exp') / mode / paper
        out.mkdir(parents=True, exist_ok=True)
        keys = ('selected_premises','rules','queries','delivered','withheld')
        artifact = {key:result[key] for key in keys}
        if mode == 'remove':
            from pettachainer.pettachainer import PeTTaChainer
            ch = PeTTaChainer()
            for a in dict.fromkeys([*(p['atom'] for p in result['selected_premises']), *result['rules']]):
                ch.add_atom(a)
            query = '(: $prf (ReportsAdjustedStatistic age_adjusted_odd_ratio model_2) $tv)'
            artifact['removed_probe'] = {'query':query, 'proofs':[str(x) for x in ch.query(query,timeout_sec=12) or []]}
            assert not artifact['removed_probe']['proofs']
            original = json.loads((Path('/exp/after')/paper/f'{arm}.json').read_text())
            assert result['rules'] == original['rules']
            assert {q['query'] for q in original['queries'] if q['proofs']} - {q['query'] for q in result['queries'] if q['proofs']} == {query}
        (out / f'{arm}.json').write_text(json.dumps(artifact)+'\n')


if __name__ == "__main__":
    run(*sys.argv[1:])
