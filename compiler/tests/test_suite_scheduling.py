"""The suite's scheduling conftest: the driver-sized group names real files, and a finished class loses its state."""

import unittest
from pathlib import Path
from types import SimpleNamespace

import conftest


class SchedulingTests(unittest.TestCase):
    def test_driver_sized_files_exist(self):
        here = Path(__file__).parent
        self.assertEqual([name for name in sorted(conftest.DRIVER_SIZED) if not (here / name).exists()], [])
        self.assertTrue(conftest.driver_sized(here / "test_xax_selfhost_android_bundle.py"))
        self.assertFalse(conftest.driver_sized(here / "test_suite_scheduling.py"))

    def test_a_worker_gives_driver_sized_items_the_group_suffix(self):
        # LoadGroupScheduling groups by the node id's `@driver-sized` suffix; pytest 9 reads the id from `_id`
        try:
            from _pytest.nodeid import NodeId
        except ImportError:
            self.skipTest("pytest before 9 keeps the node id in _nodeid, which xdist sets itself")

        class Item:
            def __init__(self, nodeid):
                self.path, self._id, self.markers = Path(nodeid.split("::")[0]), NodeId.parse(nodeid), []

            nodeid = property(lambda self: str(self._id))
            add_marker = lambda self, marker: self.markers.append(marker)  # noqa: E731

        sized, other = Item("tests/test_rotate_tool.py::T::test_a[x]"), Item("tests/test_suite_scheduling.py::T::test_b")
        conftest.pytest_collection_modifyitems(SimpleNamespace(workerinput={}), [sized, other])
        self.assertEqual(sized.nodeid, "tests/test_rotate_tool.py::T::test_a[x]@driver-sized")
        self.assertEqual(other.nodeid, "tests/test_suite_scheduling.py::T::test_b")
        conftest.pytest_collection_modifyitems(SimpleNamespace(workerinput={}), [sized])
        self.assertEqual(sized.nodeid.count("@"), 1, "never suffixed twice")

    def test_class_state_dropped_after_last_test(self):
        class Probe:
            kept = 1

        first, second = SimpleNamespace(cls=Probe), SimpleNamespace(cls=Probe)
        conftest.pytest_runtest_setup(first)
        Probe.reader = object()  # what setUpClass leaves behind
        conftest.pytest_runtest_teardown(first, second)
        self.assertTrue(hasattr(Probe, "reader"), "kept while the class still has tests")
        conftest.pytest_runtest_teardown(second, None)
        self.assertFalse(hasattr(Probe, "reader"))
        self.assertEqual(Probe.kept, 1)


if __name__ == "__main__":
    unittest.main()
