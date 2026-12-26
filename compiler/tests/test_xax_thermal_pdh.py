"""``xax.platform.thermal.pdh`` (ADR-551): the Windows thermal gate, built by the pinned Linux seed.

The gate runs only on Windows. These tests run it on the Windows host that carries this WSL system, through WSL's
program interoperability, and skip elsewhere. Every counter here is an injected source (an ordinary Windows counter
that stands in for a report), except in the test named real.
"""

import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from xax_compiler import Kind, StoreReader

COMPILER = Path(__file__).resolve().parents[1]
STDLIB = COMPILER / "stdlib"
SEED = str(COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
HARNESS = STDLIB / "xax.platform.thermal.pdh.harness.xax"
BASE = COMPILER / "integration" / "windows_helpers" / "hash_request.xax"
INTEROP = any(Path("/proc/sys/fs/binfmt_misc").glob("WSLInterop*"))

# constant on every Windows system: the process identifiers of the idle process (0) and of the system process (4)
ZERO = r"\Process(Idle)\ID Process"
FOUR = r"\Process(System)\ID Process"
ABSENT = r"\Thermal Zone Information(\_TZ.NONE)\Throttle Reasons"


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ThermalPdhStoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def test_harness_is_the_batch(self):
        store = self.directory / "harness.xax"
        subprocess.run([SEED, "edit", BASE, STDLIB / "xax.platform.thermal.pdh.batch", store], check=True)
        self.assertEqual(store.read_bytes(), HARNESS.read_bytes())

    def test_a_target_without_the_interface_rejects_at_build(self):
        store, snapshot, output, text = (self.directory / name for name in ("linux.xax", "linux.snapshot", "linux.out", "text"))
        subprocess.run([SEED, "edit", HARNESS, STDLIB / "xax.platform.thermal.pdh.linux.batch", store], check=True)
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        self.assertEqual(subprocess.run([SEED, "build", snapshot, output, text]).returncode, 1)
        subprocess.run([SEED, "edit", snapshot, output, text], check=True)
        self.assertIn(b"rule NATIVE-FOREIGN-ABI\n", text.read_bytes())

    def test_export_is_the_harness_function(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.platform.thermal.pdh.xax", HARNESS))
        self.assertEqual(len(library), 1)
        self.assertLess(library, harness)


@unittest.skipUnless(INTEROP and platform.machine() == "x86_64", "NOT RUN: no Windows host behind this system")
class ThermalPdhRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.directory)
        snapshot, cls.image = cls.directory / "snapshot.xax", cls.directory / "gate.exe"
        subprocess.run([SEED, "resolve", HARNESS, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, cls.image, cls.directory / "provenance"], check=True)
        cls.image.chmod(0o755)

    def run_gate(self, limit, first, second="", mode=0):
        """``((verdict, units run of at most 4), last report record)``; mode 1 replaces the path after 3 units."""
        paths = (value if isinstance(value, bytes) else value.encode("utf-16-le").ljust(512, b"\0") for value in (first, second))
        done = subprocess.run([str(self.image)], input=struct.pack("<II", limit, mode) + b"".join(paths),
                              capture_output=True, timeout=120)
        return divmod(done.returncode, 16), done.stdout

    def verdict(self, *arguments, **options):
        return self.run_gate(*arguments, **options)[0]

    def test_units_run_under_the_limit(self):
        self.assertEqual(self.verdict(0, ZERO), (0, 4))
        self.assertEqual(self.verdict(4, FOUR), (0, 4))  # a report equal to the limit is not above it

    def test_no_unit_starts_over_the_limit(self):
        self.assertEqual(self.verdict(3, FOUR), (1, 0))
        self.assertEqual(self.verdict(1, ZERO, FOUR, mode=1), (1, 3))  # the report rises after the third unit

    def test_no_unit_starts_after_a_failed_or_unknown_query(self):
        cases = {
            "absent instance": ABSENT,
            "absent object": r"\No Such Object\Nothing",
            "one sample of a rate": r"\Processor(_Total)\% Processor Time",
            "wildcard instance": r"\Thermal Zone Information(*)\Throttle Reasons",
            "partial wildcard": r"\Thermal Zone Information(\_TZ.*)\Throttle Reasons",
            "wildcard in a second half word": "x*",
            "empty path": "",
            "unterminated path": b"a\0" * 256,
        }
        for name, path in cases.items():
            with self.subTest(name):
                self.assertEqual(self.verdict(0xFFFFFFFF, path), (2, 0))
        self.assertEqual(self.verdict(0, ZERO, ABSENT, mode=1), (2, 3))

    def test_real_platform_query(self):
        listing = shutil.which("typeperf.exe")
        found = subprocess.run([listing, "-qx", "Thermal Zone Information"], capture_output=True, timeout=120).stdout if listing else b""
        zones = [line.strip() for line in found.decode("ascii", "replace").splitlines() if line.strip().endswith("\\Throttle Reasons")]
        if not zones:
            self.skipTest("NOT RUN: this host lists no thermal zone counter")
        for zone in zones:
            verdict, record = self.run_gate(0, zone)
            self.assertIn(verdict, ((0, 4), (1, 0)), zone)  # a report was read: no reason, or a reason to stop
            status, value = struct.unpack("<I4xQ", record)
            self.assertIn(status, (0, 1), zone)
            print(f"real query {zone}: throttle reasons {value}, verdict {verdict[0]}", file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
