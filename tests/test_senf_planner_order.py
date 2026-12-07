"""Offline ordering regression. Point STAGE1_STRESS at the sealed benchmark."""
import json
import os
from pathlib import Path
import unittest

from core.query_scoring import CandidateScore, derive_extra_candidates, senf_plan_order


class PlanOrderTests(unittest.TestCase):
    def test_only_positive_margin_with_stable_ties(self):
        scores = [CandidateScore(fact=6, senf=-2), CandidateScore(senf=-1),
                  CandidateScore(senf=2), CandidateScore(senf=2), CandidateScore(senf=1)]
        self.assertEqual(senf_plan_order(scores, 2), [2, 3, 0, 1, 4])
        self.assertEqual(senf_plan_order(scores, 3), list(range(5)))

    def test_nested_query_keeps_its_slot(self):
        nested = CandidateScore(unscored=True)
        self.assertIsNone(nested.total)
        self.assertIsNone(nested.rejected)
        self.assertEqual(senf_plan_order([CandidateScore(), nested, CandidateScore(senf=3)], 1),
                         [2, 1, 0])

    def test_only_ground_extras_with_question_anchors(self):
        facts = [dict(head="Stored", args=[symbol], arity=1) for symbol in ("stranger", "bat")]
        self.assertEqual(derive_extra_candidates([], facts, [], ["bat"], require_anchor=True),
                         ["(: $prf (Stored bat) $tv)"])
        self.assertEqual(derive_extra_candidates([], facts, [], [], require_anchor=True), [])
        self.assertIn("stranger", derive_extra_candidates([], facts, [], ["bat"])[0])

    def test_recorded_control_candidates(self):
        default = Path(__file__).resolve().parents[2] / 'stage1_parser_comparison/stress'
        directory = Path(os.environ.get('STAGE1_STRESS', default))
        capture = next((directory / 'B').glob('parser_benchmark*.json'), None)
        if capture is None:
            self.skipTest('requires the frozen Stage 1 arm B capture')
        rows = json.loads(capture.read_text())['parsers']['canonical_senf_pln']
        seen = set()
        for row in rows:
            query = row['end_to_end']['query']
            pool = query['senf']['candidate_score_breakdown']
            # The capture records the canonical leader and the entire retained
            # pool. The remaining canonical positions are not in this capture.
            pool = sorted(pool, key=lambda p: p['query'] != query['original_query'])
            self.assertEqual(pool[0]['query'], query['original_query'])
            scores = [CandidateScore(**{k: v for k, v in p.items()
                                        if k in CandidateScore.__dataclass_fields__}) for p in pool]
            self.assertEqual(senf_plan_order(scores, 1), list(range(len(pool))))
            seen.add(row['case']['case_id'])
        self.assertTrue({'A02', 'A05', 'A10', 'E02', 'S02', 'S05'} <= seen)
