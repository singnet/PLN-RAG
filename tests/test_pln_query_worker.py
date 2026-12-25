"""Proof searches in the child process. Needs PeTTa and PeTTaChainer: run it in the service image."""

import unittest

from pettachainer.pettachainer import PeTTaChainer

from core.pln_query_worker import run_query

STACK = 1024 * 1024 * 1024


def fact(name: str) -> str:
    return f"(: fact_{name} (Kind {name} Thing) (STV 1.0 0.9))"


class RunQueryTest(unittest.TestCase):
    def setUp(self):
        self.handler = PeTTaChainer()

    def run_query(self, atoms, query, timeout=60):
        return run_query(self.handler, atoms, query, steps=100, timeout_sec=timeout, stack_limit=STACK)

    def test_only_the_statements_passed_are_searched(self):
        found = self.run_query([fact("Anna"), fact("Boris")], "(: $prf (Kind Anna Thing) $tv)")
        self.assertIn("fact_Anna", str(found))
        self.assertNotIn("fact_Boris", str(found))

    def test_an_answer_larger_than_the_pipe_buffer_arrives(self):
        name = "N" + "x" * 200_000
        found = self.run_query([fact(name)], f"(: $prf (Kind {name} Thing) $tv)")
        self.assertIn(name, str(found))

    def test_a_search_past_the_timeout_is_stopped(self):
        with self.assertRaises(TimeoutError):
            self.run_query([fact("Anna")], "(: $prf (Kind Anna Thing) $tv)", timeout=0.01)


if __name__ == "__main__":
    unittest.main()
