"""``xax.ipc.request_reply`` (ADR-513): the committed stores and batches, run by the pinned Linux seed."""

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
HARNESS = STDLIB / "xax.ipc.request_reply.harness.xax"


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class RequestReplyTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        self.other = self.directory / "other"

    def store(self, scenario):
        if scenario is None:
            return HARNESS
        out = self.directory / f"{scenario}.xax"
        subprocess.run([SEED, "edit", HARNESS, STDLIB / f"xax.ipc.request_reply.{scenario}.batch", out], check=True)
        return out

    def status(self, scenario):
        snapshot, image = self.directory / "snapshot.xax", self.directory / f"{scenario}.bin"
        store = self.store(scenario)
        subprocess.run([SEED, "verify", store, self.other], check=True)
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.other], check=True)
        image.chmod(0o755)
        return subprocess.run([str(image)], timeout=60).returncode

    def test_two_processes_complete_the_protocol(self):
        self.assertEqual(self.status(None), 0)

    def test_short_message_is_an_error(self):
        self.assertEqual(self.status("short"), 16 * 1 + 2)  # receive: short; reply: the peer is gone

    def test_closed_peer_is_an_error(self):
        self.assertEqual(self.status("closed"), 16 * 2 + 2)  # send and receive both report the gone peer

    def test_wrong_order_and_generic_operations_are_rejected_by_verify(self):
        for scenario, rule in (("out_of_order", "GRAPH-CALL-CONTRACT"), ("generic_release", "RESOURCE-TERMINAL-ALLOWED"),
                               ("generic_transition", "RESOURCE-STATE-TRANSITION"), ("generic_acquire", "RESOURCE-ACQUIRE-ALLOWED")):
            with self.subTest(scenario):
                store = self.store(scenario)
                self.assertEqual(subprocess.run([SEED, "verify", store, self.other]).returncode, 1)
                text = self.directory / "rejection.txt"
                subprocess.run([SEED, "edit", HARNESS, self.other, text], check=True)  # the record as text
                self.assertIn(f"rule {rule}\n".encode(), text.read_bytes())

    def test_exports_are_the_harness_functions(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.ipc.request_reply.xax", HARNESS))
        self.assertEqual(len(library), 9)
        self.assertLess(library, harness)


if __name__ == "__main__":
    unittest.main()
