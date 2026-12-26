"""``xax.thread`` (ADR-530, ADR-545): the committed stores and batches, run by the pinned Linux seed with real threads.

Windows PE images are built by the same seed and run where the host starts them (Windows, or WSL interop).
"""

import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from xax_compiler import Kind, StoreReader

COMPILER = Path(__file__).resolve().parents[1]
STDLIB = COMPILER / "stdlib"
SEED = str(COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
REQUEST = COMPILER / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"
HARNESS = STDLIB / "xax.thread.harness.xax"
LOADER = "/lib64/ld-linux-x86-64.so.2"
REJECTED = (
    ("takes_view", "GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY"),  # a thread function cannot take a view
    ("takes_lock", "GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY"),  # nor a holding agent
    ("returns_lock", "GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY"),  # nor give one back
    ("takes_pointer", "MEMORY-PROVENANCE-PROVEN"),  # a pointer it is given gives no access
    ("lock_while_holding", "GRAPH-CALL-CONTRACT"),
    ("join_while_holding", "GRAPH-CALL-CONTRACT"),
    ("end_while_holding", "GRAPH-CALL-CONTRACT"),
    ("unlock_free", "GRAPH-CALL-CONTRACT"),
    ("no_unlock", "RESOURCE-LINEAR-CONTINUATION"),
    ("unlock_twice", "RESOURCE-LINEAR-CONTINUATION"),
    ("release_lock", "RESOURCE-TERMINAL-ALLOWED"),
    ("transition_agent", "RESOURCE-STATE-TRANSITION"),
    ("forge_lock", "RESOURCE-ACQUIRE-ALLOWED"),
    ("forge_agent", "RESOURCE-ACQUIRE-ALLOWED"),
    ("internal_address", "GRAPH-CALL-CONTRACT"),  # only a foreign thread entry can be started
)
# What the library cannot reject: a second agent and an unlock of another cell end the program at run time.
RUNS = (("agent_after_end", 0), ("right_cell", 0), ("second_agent", 134), ("agent_in_callee", 134), ("wrong_cell", 134))


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64" and os.path.exists(LOADER),
                     "NOT RUN: Linux x86-64 seed and glibc loader")
class ThreadTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        self.other = self.directory / "other"

    def edit(self, store, batch, name):
        output = self.directory / f"{name}.xax"
        subprocess.run([SEED, "edit", store, batch, output], check=True)
        return output

    def image(self, store, name):
        snapshot, image = self.directory / f"{name}.snapshot", self.directory / f"{name}.exe"
        subprocess.run([SEED, "verify", store, self.other], check=True)
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.other], check=True)
        image.chmod(0o755)
        return image

    def run_image(self, image):
        return subprocess.run([str(image)], timeout=60).returncode

    def test_the_harness_is_its_batch(self):
        self.assertEqual(self.edit(REQUEST, STDLIB / "xax.thread.batch", "harness").read_bytes(), HARNESS.read_bytes())

    def test_four_threads_count_under_the_lock(self):
        """Each of four workers waits until all four have arrived, so the run ends only if they are alive at once."""
        image = self.image(HARNESS, "harness")
        for _ in range(100):
            self.assertEqual(self.run_image(image), 0)  # 1: the count is wrong

    def test_each_breach_is_rejected_by_verify(self):
        for scenario, rule in REJECTED:
            with self.subTest(scenario):
                store = self.edit(HARNESS, STDLIB / f"xax.thread.{scenario}.batch", scenario)
                text = self.directory / "rejection.txt"
                self.assertEqual(subprocess.run([SEED, "verify", store, self.other]).returncode, 1)
                subprocess.run([SEED, "edit", HARNESS, self.other, text], check=True)  # the record as text
                self.assertIn(f"rule {rule}\n".encode(), text.read_bytes())

    def test_run_time_checks(self):
        for scenario, status in RUNS:
            with self.subTest(scenario):
                store = self.edit(HARNESS, STDLIB / f"xax.thread.{scenario}.batch", scenario)
                self.assertEqual(self.run_image(self.image(store, scenario)), status)

    def test_windows_images(self):
        store = self.edit(REQUEST, STDLIB / "xax.thread.windows.batch", "windows")
        image = self.image(store, "windows")  # building is checked on every Linux host
        try:
            first = self.run_image(image)
        except OSError:
            self.skipTest("NOT RUN: this host does not start PE images")
        self.assertEqual(first, 0)
        for _ in range(20):
            self.assertEqual(self.run_image(image), 0)
        for scenario, status in RUNS:
            with self.subTest(scenario):
                breach = self.edit(store, STDLIB / f"xax.thread.windows.{scenario}.batch", scenario)
                self.assertEqual(self.run_image(self.image(breach, scenario)), status)

    def test_exports_are_the_harness_functions(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.thread.xax", HARNESS))
        subprocess.run([SEED, "verify", STDLIB / "xax.thread.xax", self.other], check=True)
        self.assertEqual(len(library), 6)
        self.assertLess(library, harness)


if __name__ == "__main__":
    unittest.main()
