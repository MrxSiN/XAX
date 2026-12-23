"""The ADR-493 GPU kernel fixtures (``tests/fixtures/gpu_kernel``), built by the pinned Linux seed."""

import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

COMPILER = Path(__file__).resolve().parents[1]
FIXTURES = COMPILER / "tests" / "fixtures" / "gpu_kernel"
BASE = COMPILER / "benchmarks" / "vulkan_gpu" / "kernel_base_request.xax"
SEED = str(COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
CASES = {"accept": None, "race": "SPIRV-KERNEL-OWN-ELEMENT", "entry": "SPIRV-KERNEL-ENTRY-CONTRACT"}


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class GpuKernelFixtureTests(unittest.TestCase):
    def test_build_accepts_and_rejects(self):
        directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, directory)
        for name, rule in CASES.items():
            with self.subTest(name):
                store, snapshot, output, other = (directory / f"{name}.{part}" for part in ("xax", "snapshot", "spv", "other"))
                subprocess.run([SEED, "edit", BASE, FIXTURES / f"{name}.batch", store], check=True)
                subprocess.run([SEED, "verify", store, other], check=True)
                subprocess.run([SEED, "resolve", store, snapshot], check=True)
                status = subprocess.run([SEED, "build", snapshot, output, other]).returncode
                if rule is None:
                    self.assertEqual((status, output.read_bytes()[:4]), (0, bytes.fromhex("03022307")))
                else:
                    subprocess.run([SEED, "edit", snapshot, output, other], check=True)  # the rejection record as text
                    self.assertEqual(status, 1)
                    self.assertIn(f"rule {rule}\n", other.read_text())


if __name__ == "__main__":
    unittest.main()
