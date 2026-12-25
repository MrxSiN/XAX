"""``xax.thread`` (ADR-530): the committed stores and batches, run by the pinned Linux seed with real threads."""

import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from xax_compiler import Kind, StoreReader

STDLIB = Path(__file__).resolve().parents[1] / "stdlib"
SEED = str(STDLIB.parent / "bootstrap" / "seed" / "xaxc-linux-x86_64")
HARNESS = STDLIB / "xax.thread.harness.xax"
LOADER = "/lib64/ld-linux-x86-64.so.2"
REJECTED = (
    ("takes_view", "GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY"),  # a thread function cannot take a view
    ("takes_lock", "GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY"),  # nor a held lock
    ("returns_lock", "GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY"),  # nor give one back
    ("takes_pointer", "MEMORY-PROVENANCE-PROVEN"),  # a pointer it is given gives no access
    ("no_unlock", "RESOURCE-LINEAR-CONTINUATION"),
    ("unlock_twice", "RESOURCE-LINEAR-CONTINUATION"),
    ("release_lock", "RESOURCE-TERMINAL-ALLOWED"),
    ("forge_lock", "RESOURCE-ACQUIRE-ALLOWED"),
    ("internal_address", "GRAPH-CALL-CONTRACT"),  # only a foreign thread entry can be started
)


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64" and os.path.exists(LOADER),
                     "NOT RUN: Linux x86-64 seed and glibc loader")
class ThreadTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        self.other = self.directory / "other"

    def test_four_threads_count_under_the_lock(self):
        """Each of four workers waits until all four have arrived, so the run ends only if they are alive at once."""
        snapshot, image = self.directory / "snapshot.xax", self.directory / "thread.bin"
        subprocess.run([SEED, "verify", HARNESS, self.other], check=True)
        subprocess.run([SEED, "resolve", HARNESS, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.other], check=True)
        image.chmod(0o755)
        for _ in range(20):
            self.assertEqual(subprocess.run([str(image)], timeout=60).returncode, 0)  # 1: the count is wrong

    def test_each_breach_is_rejected_by_verify(self):
        for scenario, rule in REJECTED:
            with self.subTest(scenario):
                store, text = self.directory / f"{scenario}.xax", self.directory / "rejection.txt"
                subprocess.run([SEED, "edit", HARNESS, STDLIB / f"xax.thread.{scenario}.batch", store], check=True)
                self.assertEqual(subprocess.run([SEED, "verify", store, self.other]).returncode, 1)
                subprocess.run([SEED, "edit", HARNESS, self.other, text], check=True)  # the record as text
                self.assertIn(f"rule {rule}\n".encode(), text.read_bytes())

    def test_exports_are_the_harness_functions(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.thread.xax", HARNESS))
        subprocess.run([SEED, "verify", STDLIB / "xax.thread.xax", self.other], check=True)
        self.assertEqual(len(library), 6)
        self.assertLess(library, harness)


if __name__ == "__main__":
    unittest.main()
