"""ADR-558: a heap view crosses a call with its own element type.  ADR-559: where a lend entry value is used.

The stores are ``bootstrap/evolution/native/0062/view-*.xax`` (their README lists them). The compiler under test is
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

BASE = b"HEAP-VIEW-CALL-BASE"
RETURN = b"HEAP-VIEW-RETURN-WHOLE"
LEND = b"LEND-ENTRY-VIEW-LENT"
LENGTH = b"SER-ULEB-TERMINATED"
GROUP = b"GROUP-CALL-MEMORY-VIEWS-ONLY"
LINEAR = b"MEMORY-EFFECT-LINEAR"
OWNER = b"HEAP-VIEW-CALL-OWNER"
CONTRACT = b"FOREIGN-CALL-CONTRACT"
REJECTED = {
    "view-call-field": BASE,
    "view-call-field-one": BASE,
    "view-call-group-field-one": BASE,
    "view-return-field-one": RETURN,
    "view-lend-record-element": LEND,
    "view-lend-bits-element": LEND,
    "view-lend-field-one": LEND,
    "view-lend-offset-operand": LEND,
    "view-lend-other-storage": LEND,
    "view-lend-foreign-pointer": LEND,
    "view-lend-two-entries-element": LEND,
    # ADR-559
    "view-lend-use-indirect-stack": LEND,
    "view-lend-use-indirect-integers": LEND,
    "view-lend-use-address": b"MEMORY-ADDRESS-CODE-POINTER",  # ADR-560 checks the operand first
    "view-lend-use-aggregate": LEND,
    "view-lend-use-sum": LEND,
    "view-lend-use-return": LEND,
    "view-lend-use-stored": LEND,
    "view-lend-use-long-identity": LEND,  # its length takes two bytes
    "view-lend-use-longest-identity": LEND,  # 4093 bytes, the longest that the compiler reads
    "view-lend-use-identity-over-limit": LENGTH,
    "view-lend-use-group": GROUP,  # a group call takes no lend entry (ADR-125)
    "view-lend-use-direct-unlent": LEND,
    "view-lend-operand-tuple": LEND,
    "view-lend-operand-nested": LEND,
    "view-lend-operand-array": LEND,
    "view-lend-operand-sum": LEND,
    "view-lend-operand-tuple-integers": LEND,
    "view-lend-operand-forwarded": LEND,
    "view-lend-operand-received": LEND,
    "view-lend-operand-record": LEND,
    # a function lends a view it received, and no graph names the entry's types (ADR-559, amended)
    "view-lend-received-element": LEND,
    "view-lend-received-extent": LEND,
    "view-lend-received-extent-smaller": LEND,
    "view-lend-received-offset": LEND,
    "view-lend-received-own-storage": LEND,
    "view-lend-received-two-views": LEND,
    "view-lend-received-two-elements": LEND,
    "view-lend-received-absent-types": LEND,  # the store does not hold them
    "view-lend-received-longer-identity": LEND,  # one byte more than a lend entry's identity
    "view-lend-received-no-view": LEND,  # the function receives the entry and no view
    "view-lend-received-not-a-pointer": LEND,  # the identity names a type that is no pointer
    "view-lend-received-group-element": LEND,
    "view-lend-received-group-extent": LEND,
    "view-lend-received-tuple": LEND,
    "view-lend-received-crossed": LEND,  # one view's pointer, the other's memory
    "view-lend-received-merged": LEND,  # the pointer comes from either view over block arguments
    "view-lend-received-stale-load": LINEAR,
    "view-lend-received-stale-lend": LINEAR,
    "view-lend-received-moved": LINEAR,
    "view-lend-received-aliased": OWNER,
    "view-lend-received-slice": BASE,
    "view-lend-received-readonly": CONTRACT,
}
# each is a program that exits 0
ACCEPTED = (
    "view-call-base",
    "view-call-offset-zero",
    "view-call-cast",
    "view-call-rebase-whole",
    "view-call-follow-single",
    "view-call-group-base",
    "view-return-base",
    "view-return-offset-zero",
    "view-lend-same-element",
    "view-lend-same-record",
    "view-lend-opaque-operand",
    "view-lend-two-entries",
    "view-lend-use-direct",
    "view-lend-use-edge",
    "view-lend-operand-scalars",
    "view-lend-operand-forwarded-scalars",
    "view-lend-received",
    "view-lend-received-edge",
    "view-lend-received-forwarded",
    "view-lend-received-two-entries",
    "view-lend-received-twice",
    "view-lend-received-own-entry",
    "view-lend-received-group",
    "view-lend-received-each-view",
)


def pinned_release() -> int:
    lines = (ROOT / "bootstrap/RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class ViewElementTypeTest(unittest.TestCase):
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
        done = subprocess.run([self.compiler, "verify", STORES / f"{name}.xax", record], capture_output=True, timeout=600)
        return done.returncode, record.read_bytes() if record.exists() else b""

    def test_every_store_is_listed(self):
        self.assertEqual({path.stem for path in STORES.glob("view-*.xax")}, {*REJECTED, *ACCEPTED})

    def test_refused_with_the_rule(self):
        for name, rule in REJECTED.items():
            with self.subTest(name):
                code, record = self.verify(name)
                self.assertEqual(code, 1)
                self.assertIn(rule, record)

    def test_accepted_programs_run(self):
        for name in ACCEPTED:
            with self.subTest(name):
                self.assertEqual(self.verify(name), (0, b""))
                snapshot, image, record = (self.directory / f"{name}.{kind}" for kind in ("snapshot", "bin", "prov"))
                subprocess.run([self.compiler, "resolve", STORES / f"{name}.xax", snapshot], check=True, timeout=600)
                subprocess.run([self.compiler, "build", snapshot, image, record], check=True, timeout=600)
                image.chmod(0o755)
                self.assertEqual(subprocess.run([image], timeout=30).returncode, 0)


if __name__ == "__main__":
    unittest.main()
