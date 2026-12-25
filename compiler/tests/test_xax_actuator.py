"""``xax.actuator.interlock`` (ADR-537): the committed stores and batches, run by the pinned Linux seed.

The device is injected: descriptor 1 of the harness, so the test reads every byte that reaches it.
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
HARNESS = STDLIB / "xax.actuator.interlock.harness.xax"
BASE = STDLIB.parent / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"
ATTACH, ARM, DISARM = b"\0\0", b"\1\0", b"\0\0"


def command(value):
    return bytes((2, value))


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ActuatorInterlockTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        self.other = self.directory / "other"

    def store(self, scenario):
        out = self.directory / f"{scenario}.xax"
        subprocess.run([SEED, "edit", HARNESS, STDLIB / f"xax.actuator.interlock.{scenario}.batch", out], check=True)
        return out

    def image(self, store):
        snapshot, image = self.directory / "snapshot.xax", self.directory / "image.bin"
        subprocess.run([SEED, "verify", store, self.other], check=True)
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.other], check=True)
        image.chmod(0o755)
        return str(image)

    def test_harness_batch_makes_the_harness(self):
        made = self.directory / "harness.xax"
        subprocess.run([SEED, "edit", BASE, STDLIB / "xax.actuator.interlock.batch", made], check=True)
        self.assertEqual(made.read_bytes(), HARNESS.read_bytes())

    def test_commands_and_the_limit(self):
        image = self.image(HARNESS)
        # input: first value (one byte), second value (two bytes, little-endian); the limit is 100
        for data, status, sent in (
            ((0, 100, 0), 0, command(0) + command(100)),
            ((101, 1, 0), 16 + 1, b""),   # first value refused: disarm and stop
            ((255, 0, 0), 16 + 1, b""),
            ((100, 101, 0), 1, command(100)),
            ((5, 50, 1), 1, command(5)),  # 306: refused on the whole value, not cut to 50
        ):
            with self.subTest(data):
                done = subprocess.run([image], input=bytes(data), capture_output=True, timeout=60)
                self.assertEqual((done.returncode, done.stdout), (status, ATTACH + ARM + sent + DISARM))

    def test_failed_write_is_an_error_and_stops(self):
        with open("/dev/full", "wb") as full:
            status = subprocess.run([self.image(HARNESS)], input=bytes((1, 2, 0)), stdout=full, timeout=60).returncode
        self.assertEqual(status, 16 + 2)

    def test_control_program_runs(self):
        done = subprocess.run([self.image(self.store("control"))], input=b"", capture_output=True, timeout=60)
        self.assertEqual((done.returncode, done.stdout), (50, ATTACH + ARM + command(50) + DISARM))

    def test_misuse_is_rejected_by_verify(self):
        for scenario, rule in (("unarmed", "GRAPH-CALL-CONTRACT"), ("after_disarm", "RESOURCE-LINEAR-CONTINUATION"),
                               ("detach_armed", "GRAPH-CALL-CONTRACT"), ("no_disarm", "RESOURCE-EACH-CONTROL-PATH"),
                               ("generic_release", "RESOURCE-TERMINAL-ALLOWED"), ("generic_transition", "RESOURCE-STATE-TRANSITION"),
                               ("generic_acquire", "RESOURCE-ACQUIRE-ALLOWED")):
            with self.subTest(scenario):
                store = self.store(scenario)
                record, text = self.directory / f"{scenario}.record", self.directory / f"{scenario}.txt"
                self.assertEqual(subprocess.run([SEED, "verify", store, record]).returncode, 1)
                subprocess.run([SEED, "edit", HARNESS, record, text], check=True)
                self.assertIn(f"rule {rule}\n".encode(), text.read_bytes())

    def test_another_target_rejects_at_build(self):
        snapshot, output, text = (self.directory / name for name in ("windows.snapshot", "windows.exe", "text"))
        subprocess.run([SEED, "resolve", self.store("windows"), snapshot], check=True)
        self.assertEqual(subprocess.run([SEED, "build", snapshot, output, text]).returncode, 1)
        subprocess.run([SEED, "edit", snapshot, output, text], check=True)
        self.assertIn(b"rule NATIVE-FOREIGN-ABI\n", text.read_bytes())

    def test_exports_are_the_harness_functions(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.actuator.interlock.xax", HARNESS))
        self.assertEqual(len(library), 5)
        self.assertLess(library, harness)


if __name__ == "__main__":
    unittest.main()
