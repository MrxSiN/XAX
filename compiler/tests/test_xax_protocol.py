"""Typestate protocols as resource states (ADR-508, ADR-537): the committed stores and batches, run by the pinned Linux seed.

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

COMPILER = Path(__file__).resolve().parents[1]
SEED = os.path.abspath(os.environ.get("XAXC") or COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
NATIVE = COMPILER / "bootstrap" / "evolution" / "native"
CALLBACKS = Path(__file__).resolve().parent / "fixtures" / "protocol_callbacks"
WINDOWS_BASE = NATIVE / "0056" / "pe-icon-none.xax"
LINUX_BASE = COMPILER / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"

# store, base, rule that xaxc verify rejects it with (None: accepted)
STORES = [(NATIVE / "0060" / f"protocol-{name}", WINDOWS_BASE, rule) for name, rule in (
    ("ok", None),
    ("both-paths", None),
    ("wrong-order", "GRAPH-CALL-CONTRACT"),
    ("state-skipped", "RESOURCE-STATE-TRANSITION"),
    ("released-generically", "RESOURCE-TERMINAL-ALLOWED"),
    ("dropped-on-path", "RESOURCE-EACH-CONTROL-PATH"),
    ("duplicated", "RESOURCE-LINEAR-CONTINUATION"),
    ("look-alike", "GRAPH-CALL-CONTRACT"),
    ("foreign-wrong-state", "FOREIGN-CALL-CONTRACT"),
    ("callback-address", "GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY"),
)] + [(CALLBACKS / name, base, rule) for name, base, rule in (
    ("indirect-step", LINUX_BASE, None),
    ("indirect-wrong-state", LINUX_BASE, "INDIRECT-CALL-BOUNDED-CONTRACT"),
    ("indirect-other-interface", LINUX_BASE, "GRAPH-FUNCTION-ADDRESS-INTERFACE"),
    ("indirect-value-twice", LINUX_BASE, "RESOURCE-LINEAR-CONTINUATION"),
    ("indirect-callee-drops", LINUX_BASE, "RESOURCE-LINEAR-CONTINUATION"),
    ("inside-foreign-callback", WINDOWS_BASE, None),
    ("inside-foreign-callback-unfinished", WINDOWS_BASE, "RESOURCE-LINEAR-CONTINUATION"),
)]


def windows_runner():
    """How this host runs a PE image, or None."""
    wine = shutil.which("wine")
    if wine:
        return [wine]
    return [] if Path("/proc/sys/fs/binfmt_misc/WSLInterop").exists() else None


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def test_batches_make_the_stores_and_verify_gives_the_rule(self):
        for stem, base, rule in STORES:
            with self.subTest(stem.name):
                made = self.directory / f"{stem.name}.xax"
                subprocess.run([SEED, "edit", base, f"{stem}.batch", made], check=True)
                self.assertEqual(made.read_bytes(), Path(f"{stem}.xax").read_bytes())
                record, text = self.directory / f"{stem.name}.record", self.directory / f"{stem.name}.txt"
                status = subprocess.run([SEED, "verify", made, record]).returncode
                self.assertEqual(status, 0 if rule is None else 1)
                if rule:
                    subprocess.run([SEED, "edit", base, record, text], check=True)  # the record as text
                    self.assertIn(f"rule {rule}\n".encode(), text.read_bytes())

    def test_step_through_a_call_interface_pointer_runs(self):
        snapshot, image = self.directory / "snapshot.xax", self.directory / "indirect.bin"
        subprocess.run([SEED, "resolve", CALLBACKS / "indirect-step.xax", snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.directory / "provenance"], check=True)
        image.chmod(0o755)
        self.assertEqual(subprocess.run([str(image)], timeout=60).returncode, 42)

    def test_accepted_windows_programs_run(self):
        runner = windows_runner()
        images = []
        for stem in (NATIVE / "0060" / "protocol-ok", NATIVE / "0060" / "protocol-both-paths", CALLBACKS / "inside-foreign-callback"):
            image = self.directory / f"{stem.name}.exe"
            subprocess.run([SEED, "build", f"{stem}.xax", image, self.directory / "provenance"], check=True)
            image.chmod(0o755)
            images.append(image)
        if runner is None:
            self.skipTest("NOT RUN: no Wine and no Windows interop on this host (the images build)")
        for image in images:
            with self.subTest(image.name):
                self.assertEqual(subprocess.run([*runner, str(image)], timeout=60).returncode, 42)


if __name__ == "__main__":
    unittest.main()
