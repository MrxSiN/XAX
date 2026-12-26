"""``xax.gpu.launch`` (ADR-551): the committed stores and batches, run by the pinned Linux seed.

This checks what needs no GPU. The runs on devices are a Windows procedure in ``stdlib/README.md``.
"""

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
SEED = str(COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
HARNESS = STDLIB / "xax.gpu.launch.harness.xax"
HOST_BASE = COMPILER / "integration" / "windows_helpers" / "hash_request.xax"
KERNEL_BASE = COMPILER / "benchmarks" / "vulkan_gpu" / "kernel_base_request.xax"
KERNELS = COMPILER / "tests" / "fixtures" / "gpu_kernel"
CASES = {
    "control": None,
    "same_view": "HEAP-VIEW-CALL-OWNER",  # one view as input and output
    "work_is_module": "HEAP-VIEW-CALL-OWNER",  # one view as module and work area
    "early_read": "MEMORY-EFFECT-LINEAR",  # the output is read with the memory the launch owns
    "module_extent": "GRAPH-CALL-CONTRACT",
    "input_extent": "GRAPH-CALL-CONTRACT",
    "output_extent": "GRAPH-CALL-CONTRACT",
    "work_extent": "GRAPH-CALL-CONTRACT",
}


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class GpuLaunchTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def build(self, store):
        snapshot, output = self.directory / "snapshot.xax", self.directory / "image"
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, output, self.directory / "provenance"], check=True)
        return output.read_bytes()

    def test_harness_is_the_batch_and_builds(self):
        store = self.directory / "harness.xax"
        subprocess.run([SEED, "edit", HOST_BASE, STDLIB / "xax.gpu.launch.batch", store], check=True)
        self.assertEqual(store.read_bytes(), HARNESS.read_bytes())
        self.assertEqual(self.build(HARNESS)[:2], b"MZ")

    def test_verify_rejects_each_misuse(self):
        for name, rule in CASES.items():
            with self.subTest(name):
                store, record, text = (self.directory / f"{name}.{part}" for part in ("xax", "record", "text"))
                subprocess.run([SEED, "edit", HARNESS, STDLIB / f"xax.gpu.launch.{name}.batch", store], check=True)
                status = subprocess.run([SEED, "verify", store, record]).returncode
                if rule is None:
                    self.assertEqual(status, 0)
                else:
                    self.assertEqual(status, 1)
                    subprocess.run([SEED, "edit", HARNESS, record, text], check=True)
                    self.assertIn(f"rule {rule}\n", text.read_text())

    def test_kernels_of_the_device_runs_build(self):
        for name in ("map", "stride"):
            with self.subTest(name):
                store = self.directory / f"{name}.xax"
                subprocess.run([SEED, "edit", KERNEL_BASE, KERNELS / f"{name}.batch", store], check=True)
                self.assertEqual(self.build(store)[:4], bytes.fromhex("03022307"))

    def test_export_is_the_harness_function(self):
        library, harness = ({item.cid for item in StoreReader(path.read_bytes()).objects() if item.kind == Kind.FUNCTION}
                            for path in (STDLIB / "xax.gpu.launch.xax", HARNESS))
        self.assertEqual(len(library), 1)
        self.assertLess(library, harness)


if __name__ == "__main__":
    unittest.main()
