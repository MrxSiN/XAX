"""ADR-541: what a function given a foreign entry type may take, and what a program's entry may take and return.

The stores are under ``bootstrap/evolution/native/0062`` (their README lists them). The compiler under test is
``$XAXC``, else the pinned Linux seed. A seed of a release before 0062 does not have the rules, so without ``XAXC``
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

CODE_POINTER = b"FOREIGN-CALL-CODE-POINTER"
SIGNATURE = b"RESOURCE-ENTRY-SIGNATURE"
REJECTED = {
    "entry-type-code-pointer": CODE_POINTER,
    "entry-type-code-pointer-behind-pointer": CODE_POINTER,
    "entry-type-code-pointer-in-tuple": CODE_POINTER,
    "entry-type-entry-address": CODE_POINTER,
    "entry-type-opaque-function": CODE_POINTER,
    "entry-type-second-parameter": CODE_POINTER,
    "entry-result-fresh": SIGNATURE,
    "entry-result-releasable": SIGNATURE,
    "entry-result-doubled": SIGNATURE,
    "entry-result-group-fresh": SIGNATURE,
    "entry-result-export-android": SIGNATURE,
    "entry-result-export-windows": SIGNATURE,
    "entry-takes-resource": SIGNATURE,
    "entry-takes-resource-group": SIGNATURE,
    "entry-view-handed-away": SIGNATURE,
    "entry-view-other-form": SIGNATURE,
}
ACCEPTED = (
    "entry-type-plain",
    "entry-type-data-pointer",
    "entry-type-tuple",
    "entry-type-code-pointer-result",
    "entry-result-effects",
    "entry-result-affine",
    "entry-view-returned",
    "entry-result-library",
    "entry-result-member",
    "entry-result-export-received",
)
# accepted stores with a build request that the Linux backend takes; each program exits 0
RUN = ("entry-result-effects", "entry-result-affine", "entry-result-library")


def pinned_release() -> int:
    lines = (ROOT / "bootstrap/RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class EntrySignatureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        given = os.environ.get("XAXC")
        if not given and pinned_release() < FIRST_RELEASE:
            raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")
        cls.compiler = Path(given).resolve() if given else SEED

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def verify(self, name):
        record = self.directory / f"{name}.rec"
        done = subprocess.run([self.compiler, "verify", STORES / f"{name}.xax", record], capture_output=True)
        return done.returncode, record.read_bytes() if record.exists() else b""

    def test_every_store_is_listed(self):
        self.assertEqual({path.stem for path in STORES.glob("entry-*.xax")}, {*REJECTED, *ACCEPTED})

    def test_refused_with_the_rule(self):
        for name, rule in REJECTED.items():
            with self.subTest(name):
                code, record = self.verify(name)
                self.assertEqual(code, 1)
                self.assertIn(rule, record)

    def test_accepted(self):
        for name in ACCEPTED:
            with self.subTest(name):
                self.assertEqual(self.verify(name), (0, b""))

    def test_accepted_programs_run(self):
        for name in RUN:
            with self.subTest(name):
                image, record = (self.directory / f"{name}.{kind}" for kind in ("bin", "prov"))
                subprocess.run([self.compiler, "build", STORES / f"{name}.xax", image, record], check=True)
                image.chmod(0o755)
                self.assertEqual(subprocess.run([image], timeout=30).returncode, 0)


if __name__ == "__main__":
    unittest.main()
