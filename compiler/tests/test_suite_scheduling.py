"""The suite's conftest: a finished file loses the parse caches, and a finished class its state."""

import unittest
from pathlib import Path
from types import SimpleNamespace

import conftest


class SchedulingTests(unittest.TestCase):
    def test_parse_caches_dropped_after_a_file(self):
        import xax_compiler

        one, two = (SimpleNamespace(cls=None, path=Path(f"tests/test_{n}.py")) for n in ("one", "two"))
        xax_compiler._PARSED_GRAPHS[b"probe"] = xax_compiler._MEMBER_GRAPHS[b"probe"] = None
        conftest.pytest_runtest_teardown(one, SimpleNamespace(cls=None, path=one.path))
        self.assertIn(b"probe", xax_compiler._PARSED_GRAPHS, "kept within a file")
        conftest.pytest_runtest_teardown(one, two)
        self.assertNotIn(b"probe", xax_compiler._PARSED_GRAPHS)
        self.assertNotIn(b"probe", xax_compiler._MEMBER_GRAPHS)

    def test_class_state_dropped_after_last_test(self):
        class Probe:
            kept = 1

        first, second = (SimpleNamespace(cls=Probe, path=Path("tests/test_probe.py")) for _ in range(2))
        conftest.pytest_runtest_setup(first)
        Probe.reader = object()  # what setUpClass leaves behind
        conftest.pytest_runtest_teardown(first, second)
        self.assertTrue(hasattr(Probe, "reader"), "kept while the class still has tests")
        conftest.pytest_runtest_teardown(second, None)
        self.assertFalse(hasattr(Probe, "reader"))
        self.assertEqual(Probe.kept, 1)


if __name__ == "__main__":
    unittest.main()
