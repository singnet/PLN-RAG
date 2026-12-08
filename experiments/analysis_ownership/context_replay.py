"""Normal service with frozen recall/generation boundaries and a post-validation link mask."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, "/app")
from config import get_settings
from core.parser import ParseResult
from core.senf.features import FeatureBatch
from core.service import PLNRAGService
from parsers.canonical_pln_parser import CanonicalPLNParser
from parsers.canonical_senf_pln_parser import CanonicalSENFPLNParser

def load(path):
    return json.loads(path.read_text())

def run(dataset, arm):
    rod = dataset in ('rod', 'camera', 'collection')
    fixed = dataset in ('hearing', 'stroke')
    archive = Path('/rod/run') / dataset
    saved = load(archive/'inherited.json') if rod else load(Path('/ownership/pubmed/development/40449880/B.json'))
    if fixed:
        saved = load(Path('/exp', dataset+'-inputs.json'))
    records = saved['records']
    atoms = (saved['background']['atoms'] + saved['document']['atoms']) if rod else (list(dict.fromkeys(a for r in records for a in r['pln'])) if fixed else saved['ingest']['atoms'])
    cfg = get_settings()
    cfg.atomspace_path = tempfile.mkdtemp()+'/kb.metta'
    cfg.senf_analysis_ownership = dataset == 'spap'
    cfg.senf_role_registry_path = '/ownership/registry.json' if dataset=='spap' else ''
    cfg.query_execution_policy = 'ranked_first_proof'
    cfg.answer_generation_enabled = rod
    cfg.source_lookup_max_atoms = 0
    cfg.query_candidate_max_tries = 5
    parser = CanonicalPLNParser() if arm == 'A' else CanonicalSENFPLNParser()
    class FrozenHits:
        def retrieve_context(self, *args, **kwargs):
            return hits, []
    with patch('core.service.VectorStore', FrozenHits):
        service = PLNRAGService(parser)
    assert service._reasoner.add_statements_report(atoms) == (atoms, [])
    rebuilt, masked = [], []
    if arm != 'A':
        validate = parser._validated_recalled_senf
        for rec in records:
            if validate(rec) is None:
                sid = rec['senf']['sentence_id']
                metadata = parser.prepare_ingest(ParseResult(parser_state=(sid,rec['nl'],FeatureBatch())),rec['pln'])
                rec.update(metadata)
                assert validate(rec), sid
                rebuilt.append(sid)
        parser._retrieve_senf_records = lambda _: records
        def read(record):
            view = validate(record)
            if view and arm == 'C':
                for f in view.frames:
                    sid, pos = ({'rod':'maxine_donated_rod','camera':'donation_1963','collection':'collection_donation'}[dataset],2) if rod else ('own_6a7e9a04363568394c3646e5',1)
                    if fixed:
                        sid, pos = saved['atom_id'], saved['pos']
                    if f.source_atom_id == sid:
                        kept = []
                        for role in f.roles:
                            if role.position == pos:
                                masked.append(dict(frame=f.frame_id, role=role.name, position=pos,
                                                   entity=role.filler.entity_id))
                            else:
                                kept.append(role)
                        f.roles = kept
                # Validation used the original saved record. Recompute any derived
                # exemplar context on this read-only view before planning consumes it.
                if parser._exemplar_enabled:
                    from core.senf.exemplars import score_exemplars
                    score_exemplars(view)
            return view
        parser._validated_recalled_senf = read
    results = {}
    for key in (saved['questions'] if rod else saved['probes'] if fixed else ['spap']):
        masked.clear()
        if rod:
            draw = load(next((archive/'draws').glob(key+'-nl2pln*.json')))
            question = draw['inputs']['sentences'][0]
            hits = [a for a in draw['inputs']['context'] if a in atoms]
            assert set(hits) == set(atoms)
            raw = draw['outputs']
        elif fixed:
            question, form = saved['probes'][key]
            raw = dict(statements=[],queries=[form])
            hits = atoms
        else:
            question = saved['service_question']['query']
            raw = load(Path('/ownership/question.json'))
            hits = list(dict.fromkeys(a for rec in saved['text_records'] for a in rec['pln']))
            assert set(hits) == set(atoms)
        if hasattr(parser, "reset"):
            parser.reset()
        parser._session_nonce = hashlib.sha256(key.encode()).hexdigest()[:8]
        def translate(texts, ctx):
            assert texts == [question]
            return SimpleNamespace(**raw)
        parser._generate = translate
        matched = []
        def render(**inputs):
            for path in sorted((archive/'draws').glob(key+'-answer*.json')):
                receipt = load(path)
                if receipt['inputs'] == inputs:
                    matched.append(path.name)
                    return SimpleNamespace(answer=receipt['outputs'])
            raise LookupError('Missing exact renderer receipt')
        service._answer_gen._predict = render
        response = asyncio.run(service.reason(question)).model_dump()
        results[key] = dict(raw=raw, hits=hits, response=response, mask=list(masked),
                            rebuilt=rebuilt,renderer_receipts=matched)
    Path('/exp',dataset+'-'+arm+'.json').write_text(json.dumps(results,indent=2)+'\n')

if __name__ == '__main__':
    run(*sys.argv[1:])
