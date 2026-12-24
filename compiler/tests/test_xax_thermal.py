"""``xax.platform.thermal`` (ADR-513): the committed stores and batches, run by the pinned Linux seed.

Every report here is an injected source (a regular file the test writes), except the one named real.
"""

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
HARNESS = STDLIB / "xax.platform.thermal.harness.xax"


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ThermalGateTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        snapshot, self.image = self.directory / "snapshot.xax", self.directory / "gate.bin"
        subprocess.run([SEED, "resolve", HARNESS, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, self.image, self.directory / "provenance"], check=True)
        self.image.chmod(0o755)

    def run_gate(self, source, report, mode=0):
        """``(verdict, units run)`` with up to 4 units and limit 1; ``report`` None leaves the source absent."""
        path = self.directory / source
        if report is not None:
            path.write_bytes(report)
        data = bytes([mode]) + str(path).encode() + b"\0"
        status = subprocess.run([str(self.image)], input=data, timeout=60).returncode
        return divmod(status, 16)

    def test_units_run_under_the_limit(self):
        for report in (b"0\n", b"1\n", b"1"):
            self.assertEqual(self.run_gate("source", report), (0, 4), report)

    def test_no_unit_starts_over_the_limit(self):
        self.assertEqual(self.run_gate("source", b"2\n"), (1, 0))
        self.assertEqual(self.run_gate("source", b"0\n", mode=1), (1, 3))  # the third unit raises the report to 3

    def test_no_unit_starts_after_a_failed_query(self):
        for report in (None, b"", b"x\n", b"1x", b"0000000000000000\n"):
            self.assertEqual(self.run_gate(f"source{len(report or b'')}", report), (2, 0), report)

    def test_a_target_without_the_interface_rejects_at_build(self):
        store, snapshot, output, text = (self.directory / name for name in ("windows.xax", "windows.snapshot", "windows.exe", "text"))
        subprocess.run([SEED, "edit", HARNESS, STDLIB / "xax.platform.thermal.windows.batch", store], check=True)
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        self.assertEqual(subprocess.run([SEED, "build", snapshot, output, text]).returncode, 1)
        subprocess.run([SEED, "edit", snapshot, output, text], check=True)
        self.assertIn(b"rule NATIVE-FOREIGN-ABI\n", text.read_bytes())

    def test_real_platform_query(self):
        report = Path("/sys/class/thermal/cooling_device0/cur_state")
        if not report.is_file():
            self.skipTest("NOT RUN: this host has no thermal cooling device")
        verdict, units = self.run_gate(str(report), None)  # an absolute path replaces the directory
        self.assertIn((verdict, units), ((0, 4), (1, 0)))

    def test_export_is_the_harness_function(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.platform.thermal.xax", HARNESS))
        self.assertEqual(len(library), 1)
        self.assertLess(library, harness)


if __name__ == "__main__":
    unittest.main()
