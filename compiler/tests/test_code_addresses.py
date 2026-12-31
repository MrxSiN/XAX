"""ADR-560: what ``pointer.address`` takes.

The stores are under ``bootstrap/evolution/native/0062`` (their README lists them). The compiler under test is
``$XAXC``, else the pinned Linux seed. A seed of a release before 0062 does not have the rule, so without ``XAXC``
the tests are not run until such a seed is pinned.
"""

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "bootstrap/seed/xaxc-linux-x86_64"
STORES = ROOT / "bootstrap/evolution/native/0062"
FIRST_RELEASE = 62

RULE = b"MEMORY-ADDRESS-CODE-POINTER"
LEND = b"LEND-ENTRY-VIEW-LENT"  # a lend entry is not written to memory (ADR-559), so the store of the slot rejects first
REJECTED = (
    "address-function",
    "address-function-empty",
    "address-function-long",
    "address-function-data",
    "address-function-unused",
    "address-function-parameter",
    "address-function-tuple",
    "address-function-slot",
    "address-function-slot-nested",
    "address-function-slot-array",
    "address-function-slot-sum",
    "address-lend",
    "address-lend-slot",
)
# accepted stores; each program exits 0
ACCEPTED = (
    "address-data",
    "address-entry",
    "address-entry-slot",
    "address-indirect",
    "address-foreign-code",
    "address-lend-call",
)


def pinned_release() -> int:
    lines = (ROOT / "bootstrap/RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class CodeAddressTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        given = os.environ.get("XAXC")
        if not given and pinned_release() < FIRST_RELEASE:
            raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rule")
        cls.compiler = Path(given).resolve() if given else SEED

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def run_compiler(self, *arguments):
        return subprocess.run([self.compiler, *arguments], capture_output=True).returncode

    def verify(self, name):
        record = self.directory / f"{name}.rec"
        status = self.run_compiler("verify", STORES / f"{name}.xax", record)
        return status, record.read_bytes() if record.exists() else b""

    def test_every_store_is_listed(self):
        self.assertEqual(sorted(path.stem for path in STORES.glob("address-*.xax")), sorted(REJECTED + ACCEPTED))

    def test_rejected(self):
        for name in REJECTED:
            with self.subTest(name):
                status, record = self.verify(name)
                self.assertEqual(status, 1)
                self.assertIn(LEND if name == "address-lend-slot" else RULE, record)

    def test_accepted_programs_run(self):
        for name in ACCEPTED:
            with self.subTest(name):
                self.assertEqual(self.verify(name)[0], 0)
                snapshot, image = self.directory / f"{name}.snap", self.directory / name
                self.assertEqual(self.run_compiler("resolve", STORES / f"{name}.xax", snapshot), 0)
                self.assertEqual(self.run_compiler("build", snapshot, image, self.directory / f"{name}.prov"), 0)
                image.chmod(0o755)
                self.assertEqual(subprocess.run([image], timeout=60).returncode, 0)


if __name__ == "__main__":
    unittest.main()
