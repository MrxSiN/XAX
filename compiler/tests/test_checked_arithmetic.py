"""ADR-529: operations 79 to 95 (ADR-498) as the pinned Linux seed lowers them, against exact integer arithmetic.

``fixtures/checked_arithmetic/conformance-<target>.batch`` turns ``stdlib/xax.crypto.ct.harness.xax`` into a program
that reads records of four little-endian 64-bit words (width index, kind, a, b) and writes one result word for each,
until the input ends or an operation traps.  A width's kinds are: 0 to 16 the operations 79 to 95; 17 to 24 a
trapping operation whose result is unused; 25 to 28 a trapping operation behind a branch that guards it; 29 to 33
constant operands.  The last two widths of the program are functions that build an aggregate (the frame path).
Values without a trap run many to a process; every trap has its own process, and its reason is read.
"""

from __future__ import annotations

import ctypes
import os
import platform
import random
import resource
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "bootstrap/seed/xaxc-linux-x86_64"
HARNESS = ROOT / "stdlib/xax.crypto.ct.harness.xax"
BATCHES = Path(__file__).resolve().parent / "fixtures/checked_arithmetic"

WIDTHS = {"x86_64": (1, 7, 8, 16, 24, 32, 64), "aarch64": (1, 7, 8, 16, 24, 32, 33, 63, 64)}
FRAME_WIDTHS = (32, 64)
SHAPE_WIDTHS = (1, 8, 32, 64)  # the widths that also have kinds 17 to 33
UNUSED = (79, 80, 81, 82, 83, 84, 91, 92)
DIVIDE, OVERFLOW = 2, 3  # portable trap reasons


class Trap(Exception):
    def __init__(self, reason):
        self.reason = reason


def operation(number, a, b, width):
    """Operation ``number`` on two ``width``-bit patterns, from the definitions in XAX_SPEC.md 4.2."""
    mask = (1 << width) - 1
    low = 1 << (width - 1)

    def signed(x):
        return x - (1 << width) if x & low else x

    if number >= 93:  # add, sub, mul .wrap.intended
        return (a + b if number == 93 else a - b if number == 94 else a * b) & mask
    if number in (91, 92):
        x, y = signed(a), signed(b)
        if y == 0:
            raise Trap(DIVIDE)
        quotient = abs(x) // abs(y) * (-1 if (x < 0) != (y < 0) else 1)  # truncated toward zero
        if number == 92:
            return (x - y * quotient) & mask
        if not -low <= quotient < low:
            raise Trap(OVERFLOW)
        return quotient & mask
    checked = number <= 84
    index = number - (79 if checked else 85)  # add.u add.s sub.u sub.s mul.u mul.s
    is_signed = index % 2 == 1
    x, y = (signed(a), signed(b)) if is_signed else (a, b)
    z = x + y if index < 2 else x - y if index < 4 else x * y
    minimum, maximum = (-low, low - 1) if is_signed else (0, mask)
    if checked and not minimum <= z <= maximum:
        raise Trap(OVERFLOW)
    return min(max(z, minimum), maximum) & mask


def model(kind, a, b, width):
    """The result word of one record, or ``Trap``."""
    mask = (1 << width) - 1
    low = 1 << (width - 1)
    a, b = a & mask, b & mask
    if kind < 17:
        return operation(79 + kind, a, b, width)
    if kind < 25:
        operation(UNUSED[kind - 17], a, b, width)
        return 90
    if kind == 25 or kind == 26:
        return 0 if b == 0 else operation(91 if kind == 25 else 92, a, b, width)
    if kind == 27:
        return 0 if a < b else operation(81, a, b, width)
    if kind == 28:
        return 0 if (a ^ mask) < b else operation(79, a, b, width)
    number, left, right = {29: (79, mask, 1), 30: (85, mask, mask), 31: (91, low, mask), 32: (90, low, mask),
                           33: (82, low, 0)}[kind]
    return operation(number, left, right, width)


def operands(width, rnd):
    """Operand pairs: every pair of boundary values, then random, small and near-the-limit pairs."""
    mask = (1 << width) - 1
    low = 1 << (width - 1)
    half = 1 << (width // 2)
    edges = sorted({value & mask for value in (0, 1, 2, 3, -1, -2, -3, low - 2, low - 1, low, low + 1, half - 1, half, half + 1)})
    pairs = [(a, b) for a in edges for b in edges]
    for _ in range(120):
        a, b = rnd.getrandbits(width), rnd.getrandbits(width)
        small = rnd.randrange(-9, 10) & mask
        shifted = rnd.getrandbits(width) >> rnd.randrange(width)
        divisor = shifted or 1
        near = (rnd.choice((mask, low - 1, low)) // divisor + rnd.randrange(-1, 2)) & mask  # the multiply limit
        negative = (-divisor) & mask
        pairs += [(a, b), (a, small), (shifted, near), (near, shifted), (negative, near), (near, negative), ((mask - a) & mask, a)]
    return pairs


def cases(target, rnd):
    """(label, record, expected word) for the runs that end normally, and (label, record, reason) for each trap."""
    values, traps = [], []
    widths = [(w, False) for w in WIDTHS[target]] + [(w, True) for w in FRAME_WIDTHS]
    for index, (width, frame) in enumerate(widths):
        pairs = operands(width, rnd)
        kinds = range(17) if frame or width not in SHAPE_WIDTHS else range(34)
        for kind in kinds:
            trapped = []
            for a, b in pairs if kind < 29 else pairs[:1]:
                # Bits above the width are noise: the program truncates, and a lowering must not read them.
                noisy = [(x | rnd.getrandbits(64) << width) & (2**64 - 1) for x in (a, b)]
                record = struct.pack("<4Q", index, kind, *noisy)
                label = (target, "frame" if frame else "register", width, kind, a, b)
                try:
                    values.append((label, record, model(kind, a, b, width)))
                except Trap as trap:
                    trapped.append((label, record, trap.reason))
            # Both reasons of a kind stay, with the first cases (the boundary pairs) and some random ones.
            for reason in (DIVIDE, OVERFLOW):
                same = [item for item in trapped if item[2] == reason]
                traps += same[:2] + rnd.sample(same[2:], min(2, len(same[2:])))
    return values, traps


def trap_x86_64(program, record):
    """The signal that ends ``program`` on ``record`` and RAX at that point (ptrace)."""
    libc = ctypes.CDLL(None, use_errno=True)
    traceme, cont, getregs = 0, 7, 12
    child = subprocess.Popen([program], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                             preexec_fn=lambda: libc.ptrace(traceme, 0, None, None))
    child.stdin.write(record)
    child.stdin.close()
    _, status = os.waitpid(child.pid, 0)  # stopped by exec
    libc.ptrace(cont, child.pid, None, None)
    _, status = os.waitpid(child.pid, 0)
    registers = (ctypes.c_uint64 * 27)()
    stopped = os.WSTOPSIG(status) if os.WIFSTOPPED(status) else None
    if stopped is not None:
        libc.ptrace(getregs, child.pid, None, ctypes.byref(registers))
    child.kill()
    child.wait()
    return stopped, registers[10]  # user_regs_struct.rax


def trap_aarch64(qemu, program, record, log):
    """The signal, the BRK immediate and, for an overflow, x0 of the run of ``program`` on ``record``."""
    # A core limit of 1 byte: no core file, and no piped core handler, which makes each trap take most of a second.
    done = subprocess.run([qemu, "-one-insn-per-tb", "-d", "cpu,nochain", "-D", str(log), program], input=record,
                          preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CORE, (1, 1)),
                          cwd=log.parent, capture_output=True, timeout=60)  # a core file, if any, goes there
    last = log.read_text().rsplit(" PC=", 1)[1]
    pc = int(last.split()[0], 16)
    x0 = int(last.split("X00=", 1)[1].split()[0], 16)
    image = Path(program).read_bytes()
    header_offset, = struct.unpack_from("<Q", image, 32)
    size, count = struct.unpack_from("<HH", image, 54)
    for index in range(count):
        kind, _, offset, address, _, length = struct.unpack_from("<IIQQQQ", image, header_offset + index * size)
        if kind == 1 and address <= pc < address + length:  # PT_LOAD
            word, = struct.unpack_from("<I", image, offset + pc - address)
            assert word & 0xFFE0001F == 0xD4200000, f"stopped at {word:#x}, not BRK"
            return -done.returncode, (word >> 5) & 0xFFFF, x0
    raise AssertionError(f"PC {pc:#x} is in no segment")


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class CheckedArithmeticTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def build(self, target):
        edited, snapshot = self.directory / "edited.xax", self.directory / "snapshot.xax"
        program = self.directory / target
        for arguments in (("edit", HARNESS, BATCHES / f"conformance-{target}.batch", edited),
                          ("verify", edited, self.directory / "rejection"), ("resolve", edited, snapshot),
                          ("build", snapshot, program, self.directory / "provenance")):
            subprocess.run([SEED, *arguments], check=True, capture_output=True)
        program.chmod(0o755)
        return str(program)

    def check_values(self, run, values):
        source = self.directory / "records"
        source.write_bytes(b"".join(record for _, record, _ in values))
        with source.open("rb") as records:  # a file, so each read returns one whole record
            done = subprocess.run(run, stdin=records, capture_output=True, timeout=600)
        results = [word for word, in struct.iter_unpack("<Q", done.stdout)]
        for (label, _, expected), actual in zip(values, results):
            self.assertEqual(actual, expected, label)
        self.assertEqual((done.returncode, len(results)), (0, len(values)),
                         values[len(results)][0] if len(results) < len(values) else done.returncode)

    def test_x86_64(self):
        program = self.build("x86_64")
        values, traps = cases("x86_64", random.Random(349))
        self.check_values([program], values)
        for label, record, reason in traps:
            self.assertEqual(trap_x86_64(program, record), (signal.SIGILL, reason), label)

    def test_aarch64(self):
        qemu = shutil.which("qemu-aarch64")
        if not qemu:
            self.skipTest("NOT RUN: needs qemu-aarch64")
        program = self.build("aarch64")
        values, traps = cases("aarch64", random.Random(529))
        self.check_values([qemu, program], values)
        for label, record, reason in traps:
            stopped, immediate, x0 = trap_aarch64(qemu, program, record, self.directory / "trace")
            # A zero divisor traps as udiv does (BRK #6, x0 not set); overflow is BRK #3 with the reason in x0.
            self.assertEqual((stopped, immediate), (signal.SIGTRAP, 6 if reason == DIVIDE else 3), label)
            if reason == OVERFLOW:
                self.assertEqual(x0, OVERFLOW, label)


if __name__ == "__main__":
    unittest.main()
