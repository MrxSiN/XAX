"""``xax.protocol.suspended`` (ADR-553): a protocol value suspended into a gate and resumed by a platform callback.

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
REQUEST = COMPILER / "bootstrap" / "evolution" / "request-tool"
REJECTED = {
    "drops": "RESOURCE-LINEAR-CONTINUATION",  # the callback's last step is not taken
    "value_twice": "RESOURCE-LINEAR-CONTINUATION",  # the callback uses the resumed value again
    "used_after_suspend": "RESOURCE-LINEAR-CONTINUATION",
    "no_settle": "RESOURCE-LINEAR-CONTINUATION",  # the owner leaves without ending what was not resumed
    "suspend_armed_gate": "GRAPH-CALL-CONTRACT",
    "wrong_continuation": "GRAPH-CALL-CONTRACT",
    "generic_acquire": "RESOURCE-ACQUIRE-ALLOWED",
    "generic_release": "RESOURCE-TERMINAL-ALLOWED",
    "generic_transition": "RESOURCE-STATE-TRANSITION",
}


def windows_runner():
    """How this host runs a PE image, or None."""
    wine = shutil.which("wine")
    if wine:
        return [wine]
    return [] if Path("/proc/sys/fs/binfmt_misc/WSLInterop").exists() else None


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class SuspendedProtocolTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def made(self, base, batch):
        out = self.directory / f"{batch.stem}.xax"
        subprocess.run([SEED, "edit", base, batch, out], check=True)
        return out

    def image(self, store):
        snapshot, image = self.directory / "snapshot.xax", self.directory / f"{store.stem}.exe"
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.directory / "provenance"], check=True)
        image.chmod(0o755)
        return image

    def check(self, stem, base, runner):
        harness = STDLIB / f"{stem}.harness.xax"
        self.assertEqual(self.made(REQUEST / base, STDLIB / f"{stem}.batch").read_bytes(), harness.read_bytes())
        record, text = self.directory / "record", self.directory / "record.txt"
        for name, rule in REJECTED.items():
            with self.subTest(name):
                store = self.made(harness, STDLIB / f"{stem}.{name}.batch")
                self.assertEqual(subprocess.run([SEED, "verify", store, record]).returncode, 1)
                subprocess.run([SEED, "edit", harness, record, text], check=True)  # the record as text
                self.assertIn(f"rule {rule}\n".encode(), text.read_bytes())
        images = [self.image(harness), self.image(self.made(harness, STDLIB / f"{stem}.mutant.batch"))]
        if runner is None:
            self.skipTest("NOT RUN: no Wine and no Windows interop on this host (the images build)")
        self.assertEqual(subprocess.run([*runner, images[0]], timeout=60).returncode, 0)
        # The mutant's resume does not compare the message: the harness must notice that a value came back twice.
        self.assertNotEqual(subprocess.run([*runner, images[1]], timeout=60).returncode, 0)

    def test_libraries_hold_the_harness_functions(self):
        for stem in ("xax.protocol.suspended", "xax.protocol.suspended.windows"):
            library, harness = ({item.cid for item in StoreReader((STDLIB / name).read_bytes()).objects() if item.kind == Kind.FUNCTION}
                                for name in (f"{stem}.xax", f"{stem}.harness.xax"))
            self.assertEqual(len(library), 8)
            self.assertLess(library, harness)
            subprocess.run([SEED, "verify", STDLIB / f"{stem}.xax", self.directory / "record"], check=True)

    def test_linux(self):
        self.check("xax.protocol.suspended", "xax_request.xax", [])

    def test_windows(self):
        self.check("xax.protocol.suspended.windows", "xax_request_windows.xax", windows_runner())


if __name__ == "__main__":
    unittest.main()
