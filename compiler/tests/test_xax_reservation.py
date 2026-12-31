"""``xax.ipc.reservation`` (ADR-553): one declaration of a protocol's steps, run by both of its ends.

The compiler is ``$XAXC``, else the pinned Linux seed.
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
SEED = os.path.abspath(os.environ.get("XAXC") or COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
REQUEST = COMPILER / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"
HARNESS = STDLIB / "xax.ipc.reservation.harness.xax"
# A side's code: status of step 1 + 5 * step 2 + 25 * step 3 + 125 when a value is not the one the program expects.
# (client, server) for each program that verify accepts.
RUNS = {
    None: (0, 0),
    "ask_most": (0, 125),  # 100 units are accepted
    "over_ask": (4 + 15 + 125, 3 + 20 + 125),  # 101 is refused by the sender and by the receiver
    "grant_all": (125, 0),  # a grant of all that was asked is accepted
    "over_grant": (15 + 125, 20),  # one more than was asked
    "short": (5 + 125, 0),  # three bytes of eight
    "wrong_step": (15 + 125, 0),
    "reserved": (15 + 125, 0),  # a reserved bit is set
    "out_of_range": (20 + 125, 0),  # a peer that does not check its own range
    "bad_request": (0, 4 + 20 + 125),
    "closed": (2 + 10 + 50 + 125, 0),
}
REJECTED = {
    "out_of_order": "GRAPH-CALL-CONTRACT",  # the grant is received before the request was sent
    "skipped_step": "GRAPH-CALL-CONTRACT",  # close before the last step
    "no_close": "RESOURCE-LINEAR-CONTINUATION",
    "generic_acquire": "RESOURCE-ACQUIRE-ALLOWED",
    "generic_release": "RESOURCE-TERMINAL-ALLOWED",
    "generic_transition": "RESOURCE-STATE-TRANSITION",
}


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ReservationTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def made(self, name, base=HARNESS):
        out = self.directory / f"{name}.xax"
        batch = STDLIB / ("xax.ipc.reservation.batch" if name is None else f"xax.ipc.reservation.{name}.batch")
        subprocess.run([SEED, "edit", base, batch, out], check=True)
        return out

    def test_the_batch_makes_the_harness(self):
        self.assertEqual(self.made(None, REQUEST).read_bytes(), HARNESS.read_bytes())

    def test_two_processes_run_the_one_declaration(self):
        for name, codes in RUNS.items():
            with self.subTest(name):
                store = HARNESS if name is None else self.made(name)
                snapshot, image = self.directory / "snapshot.xax", self.directory / f"{name}.bin"
                subprocess.run([SEED, "resolve", store, snapshot], check=True)
                subprocess.run([SEED, "build", snapshot, image, self.directory / "provenance"], check=True)
                image.chmod(0o755)
                run = subprocess.run([image], capture_output=True, timeout=60)
                self.assertEqual(tuple(run.stdout), codes)
                self.assertEqual(run.returncode, int(codes != (0, 0)))

    def test_wrong_order_and_generic_operations_are_rejected_by_verify(self):
        record, text = self.directory / "record", self.directory / "record.txt"
        for name, rule in REJECTED.items():
            with self.subTest(name):
                self.assertEqual(subprocess.run([SEED, "verify", self.made(name), record]).returncode, 1)
                subprocess.run([SEED, "edit", HARNESS, record, text], check=True)  # the record as text
                self.assertIn(f"rule {rule}\n".encode(), text.read_bytes())

    def test_exports_are_the_harness_functions(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.ipc.reservation.xax", HARNESS))
        self.assertEqual(len(library), 8)
        self.assertLess(library, harness)
        subprocess.run([SEED, "verify", STDLIB / "xax.ipc.reservation.xax", self.directory / "record"], check=True)


if __name__ == "__main__":
    unittest.main()
