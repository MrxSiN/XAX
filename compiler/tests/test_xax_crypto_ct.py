"""``xax.crypto.ct`` (ADR-505): the committed stores and batches, built by the pinned Linux seed.

The harness reads 131 bytes (n, c, c2, a[64], b[64]) and writes equal, select, a after cmov, then a and b after cswap.
"""

import platform
import random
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


def model(data):
    n, c, c2 = data[:3]
    a, b = bytearray(data[3:67]), bytearray(data[67:])
    result = bytes([a[:n] == b[:n], a[0] if c & 1 else b[0]])
    if c & 1:
        a[:n] = b[:n]
    moved = bytes(a)
    if c2 & 1:
        a[:n], b[:n] = b[:n], a[:n]
    return result + moved + bytes(a) + bytes(b)


def same_length_secrets():
    """Inputs with one public n and different secrets (c, c2, a, b), the first difference at either end or absent."""
    rnd, n = random.Random(505), 48
    a, b = (bytes(rnd.randrange(256) for _ in range(64)) for _ in range(2))
    flip = lambda j: a[:j] + bytes([a[j] ^ 1]) + a[j + 1:]
    return [bytes([n, c, c2]) + x + y for c, c2, x, y in
            ((0, 0, a, a), (1, 1, a, a), (1, 0, a, flip(0)), (0, 1, a, flip(n - 1)), (1, 1, a, b), (0, 0, b, b))]


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class CryptoCtTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def build(self, batch=None):
        store = STDLIB / "xax.crypto.ct.harness.xax"
        if batch:
            out = self.directory / "edited.xax"
            subprocess.run([SEED, "edit", store, STDLIB / batch, out], check=True)
            subprocess.run([SEED, "verify", out, self.directory / "rejection"], check=True)
            store = out
        snapshot, image = self.directory / "snapshot.xax", self.directory / f"{batch or 'x86_64'}.bin"
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.directory / "provenance"], check=True)
        image.chmod(0o755)
        return [str(image)]

    def check_model(self, run):
        rnd = random.Random(351)
        for i in range(200):
            n = rnd.choice((0, 1, 31, 32, 63, 64)) if i % 2 else rnd.randrange(65)
            a = bytearray(rnd.randrange(256) for _ in range(64))
            b = bytearray(a)
            if i % 4 == 1:
                b[rnd.randrange(64)] ^= 1 << rnd.randrange(8)
            elif i % 4 == 2:
                b[max(n - 1, 0)] ^= 0x80
            elif i % 4 == 3:
                b = bytearray(rnd.randrange(256) for _ in range(64))
            data = bytes([n, rnd.randrange(256), rnd.randrange(256)]) + a + b
            done = subprocess.run(run, input=data, capture_output=True, check=True, timeout=60)
            self.assertEqual(done.stdout, model(data), (i, n))

    def traces(self, run, arguments, keep):
        """The distinct execution traces of ``run`` over ``same_length_secrets``."""
        seen = set()
        for data in same_length_secrets():
            log = self.directory / "trace"
            subprocess.run([*arguments(log), *run], input=data, capture_output=True, check=True, timeout=120)
            seen.add(tuple(keep(log.read_text().splitlines())))
        return seen

    def test_exports_are_the_harness_functions(self):
        functions = [{item.cid for item in StoreReader((STDLIB / name).read_bytes()).objects() if item.kind == Kind.FUNCTION}
                     for name in ("xax.crypto.ct.xax", "xax.crypto.ct.harness.xax")]
        self.assertEqual(len(functions[0]), 4)
        self.assertLess(functions[0], functions[1])

    def test_x86_64_results_and_traces(self):
        run, mutant = self.build(), self.build("xax.crypto.ct.mutant.batch")
        self.check_model(run)
        self.check_model(mutant)  # the mutant computes the same results
        if not shutil.which("valgrind"):
            self.skipTest("NOT RUN: traces need valgrind")
        arguments = lambda log: ("valgrind", "--tool=lackey", "--trace-mem=yes", f"--log-file={log}")
        # every instruction address and every data address
        keep = lambda lines: [line for line in lines if line.startswith(("I ", " L ", " S ", " M "))]
        self.assertEqual(len(self.traces(run, arguments, keep)), 1)
        self.assertGreater(len(self.traces(mutant, arguments, keep)), 1)

    def test_aarch64_results_and_traces(self):
        if not shutil.which("qemu-aarch64"):
            self.skipTest("NOT RUN: needs qemu-aarch64")
        run = ["qemu-aarch64", *self.build("xax.crypto.ct.aarch64.batch")]
        self.check_model(run)
        arguments = lambda log: (run[0], "-one-insn-per-tb", "-d", "exec,nochain", "-D", str(log))
        # the guest program counter of every instruction (qemu logs no data addresses)
        keep = lambda lines: [line.split("/")[1] for line in lines if line.startswith("Trace ")]
        self.assertEqual(len(self.traces(run[1:], arguments, keep)), 1)


if __name__ == "__main__":
    unittest.main()
