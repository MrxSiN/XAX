"""ADR-529: operations 79 to 95 (ADR-498) as the pinned Linux seed lowers them, against exact integer arithmetic.

``fixtures/checked_arithmetic/conformance-<target>.batch`` turns ``stdlib/xax.crypto.ct.harness.xax`` into a program
that reads records of four little-endian 64-bit words (width index, kind, a, b) and writes one result word for each,
until the input ends or an operation traps.  A width's kinds are: 0 to 16 the operations 79 to 95; 17 to 24 a
trapping operation whose result is unused; 25 to 28 a trapping operation behind a branch that guards it; 29 to 33
constant operands.  The last two widths of the program are functions that build an aggregate (the frame path).
Values without a trap run many to a process; every trap has its own process, and its reason is read.

WebAssembly (ADR-548) has no process to read records, so each operation and width is a module of its own, built by
``$XAXC`` (else the pinned seed), and one ``node`` process calls them all, at width 8 with every pair of operands.
The command containers (WASI and the browser page) take no arguments and return nothing, so their ``_start`` compares
each result itself and traps on the first that differs.  Node is the engine's host: a WebAssembly
module is driven from JavaScript and from nothing else.  The reference verifier does not know operations 79 to 95, so
the snapshot is written without it; the compiler under test verifies.
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import platform
import random
import re
import resource
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
from array import array
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "bootstrap/seed/xaxc-linux-x86_64"
HARNESS = ROOT / "stdlib/xax.crypto.ct.harness.xax"
BATCHES = Path(__file__).resolve().parent / "fixtures/checked_arithmetic"

sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "src"), str(ROOT / "tests")]

ALL_WIDTHS = (1, 7, 8, 16, 24, 32, 33, 63, 64)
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


def all_widths_x86_64():
    """The x86-64 batch with the width functions and the dispatch of the AArch64 batch, which have every width.  Those
    functions name no system call, so they are the same program."""
    lines = (BATCHES / "conformance-x86_64.batch").read_text().split("\n")
    other = (BATCHES / "conformance-aarch64.batch").read_text().split("\n")

    def define(source, name):
        start = source.index(f"define @{name}")
        return start, source.index("end", start) + 1

    start, end = define(lines, "dispatch")
    block = [line for name in ("w33", "w63", "dispatch") for line in other[slice(*define(other, name))]]
    return "\n".join(lines[:start] + block + lines[end:])


def cases(target, rnd, widths=None):
    """(label, record, expected word) for the runs that end normally, and (label, record, reason) for each trap."""
    values, traps = [], []
    widths = [(w, False) for w in widths or WIDTHS[target]] + [(w, True) for w in FRAME_WIDTHS]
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


def unverified_program(objects, entry, target):
    """A build request for ``entry``.  The reference verifier does not know operations 79 to 95."""
    import xax_build
    from test_xax_selfhost_general_build import _program

    with mock.patch.object(xax_build, "verify_object", lambda *a, **k: None), \
            mock.patch.object(xax_build, "verify_store", lambda *a, **k: None):
        return _program(objects, {b"image": entry}, target).data


def chain_steps(a, b, width):
    """(number, second operand) of a function that applies them in turn to its first operand.  None of them traps: the
    divisor is 3, so widths below 3 bits have no division."""
    divisions = ((91, 3), (92, 3)) if width >= 3 else ()
    return ((85, b), (86, a), (87, b), (88, a), (89, b), (90, a), *divisions, (93, b), (94, a), (95, b), (85, a))


def scalar_snapshot(target, operation, width, shape, constants=None):
    """A build request whose entry applies ``operation`` to two ``bits<width>`` values.  ``shape``: "value" returns
    the result, "unused" drops it and returns 1, "guarded" reaches it only when a first ``bits<1>`` argument is set.
    With ``constants`` the two operands are constants and the entry has no argument.  ``shape`` "chain" applies the
    operations of ``chain_steps`` one after another in one block."""
    import xax_compiler as X
    from xax_graph_builder import GraphBuilder

    type_, bit = X.bits_type(width), X.bits_type(1)
    graph = GraphBuilder()
    parameters = () if constants else (bit, type_, type_) if shape == "guarded" else (type_, type_)
    block = graph.block(*parameters)
    if shape == "guarded":
        taken, not_taken = graph.block(), graph.block()
        block.cbr(block.params[0], taken, (), not_taken, ())
        not_taken.ret(not_taken.const(type_, 0))
        taken.ret(taken.op1(operation, block.params[1:], type_))
    elif shape == "chain":
        a, b = block.params
        value, three = a, block.const(type_, 3) if width >= 3 else None
        for number, other in chain_steps("a", "b", width):
            value = block.op1(number, (value, {"a": a, "b": b, 3: three}[other]), type_)
        block.ret(value)
    else:
        operands = tuple(block.const(type_, value) for value in constants) if constants else block.params
        result = block.op1(operation, operands, type_)
        block.ret(block.const(type_, 1) if shape == "unused" else result)
    entry = graph.function(parameters, (type_,))
    return unverified_program((*graph.objects.values(), type_, bit), entry, target)


def start_snapshot(target, width, calls):
    """A command entry (no parameter, no result) that makes each ``call`` (number, a, b, expected) in order and traps
    unless the result is the expected one.  An expected ``None`` drops the result."""
    import xax_compiler as X
    from xax_graph_builder import GraphBuilder

    type_, bit = X.bits_type(width), X.bits_type(1)
    objects, functions = [type_, bit], {}
    for number in sorted({call[0] for call in calls}):
        graph = GraphBuilder()
        block = graph.block(type_, type_)
        block.ret(block.op1(number, block.params, type_))
        functions[number] = graph.function((type_, type_), (type_,))
        objects += [*graph.objects.values(), functions[number]]
    graph = GraphBuilder()
    block, failed = graph.block(), graph.block()
    failed.trap()
    for number, a, b, expected in calls:
        arguments = (block.const(type_, a), block.const(type_, b))
        result = block.op1(X.Operation.CALL_DIRECT, arguments, type_, entity=functions[number])
        if expected is not None:
            same = block.op1(X.Operation.INT_COMPARE, (result, block.const(type_, expected)), bit,
                             attributes=(X.IntCompare.EQ,))
            after = graph.block()
            block.cbr(same, after, (), failed, ())
            block = after
    block.ret()
    entry = graph.function((), ())
    return unverified_program((*objects, *graph.objects.values()), entry, target)


def command_cases(rnd):
    """(label, width, calls of ``start_snapshot``, expected trap reason or 0): per width one command with four values of
    every operation, and one command for each operation and reason that traps."""
    for width in ALL_WIDTHS:
        pairs = operands(width, rnd)
        values, traps = [], {}
        for number in range(79, 96):
            good = []
            for a, b in rnd.sample(pairs, len(pairs)):
                try:
                    good.append((number, a, b, operation(number, a, b, width)))
                except Trap as trap:
                    traps.setdefault((number, trap.reason), (number, a, b, None))
            values += good[:4]
        yield (width, "values"), width, values, 0
        for (number, reason), call in sorted(traps.items()):
            yield (width, number, "trap"), width, [call], reason
    yield ("the comparison itself",), 8, [(93, 1, 1, 3)], OVERFLOW  # a wrong expectation reaches `unreachable`


def exhaustive_bytes(number):
    """Operation ``number`` on every pair of bytes, as ``WASM_HOST`` writes it: the result, or 0x8000 + the reason."""
    table = array("H")
    for a in range(256):
        for b in range(256):
            try:
                table.append(operation(number, a, b, 8))
            except Trap as trap:
                table.append(0x8000 + trap.reason)
    return table


def scalar_cases(rnd):
    """(label, (operation, width, shape, constants), arguments, expected word or trap reason, is a trap)."""
    for width in ALL_WIDTHS:
        mask, low = (1 << width) - 1, 1 << (width - 1)
        pairs = operands(width, rnd)

        def case(label, key, arguments, function):
            try:
                return (width, *label), key, arguments, function(), False
            except Trap as trap:
                return (width, *label), key, arguments, trap.reason, True

        for number in range(79, 96):
            trapped = []
            for a, b in pairs:
                item = case((number, a, b), (number, width, "value", None), (a, b), lambda: operation(number, a, b, width))
                if item[4]:
                    trapped.append(item)
                else:
                    yield item
            for reason in (DIVIDE, OVERFLOW):
                same = [item for item in trapped if item[3] == reason]
                yield from same[:2] + rnd.sample(same[2:], min(2, len(same[2:])))
                if same and number in UNUSED:  # an unused result still traps, a guarded one only behind its guard
                    a, b = same[0][2]
                    yield (width, number, "unused"), (number, width, "unused", None), (a, b), reason, True
                    yield (width, number, "guarded"), (number, width, "guarded", None), (1, a, b), reason, True
                    yield (width, number, "not reached"), (number, width, "guarded", None), (0, a, b), 0, False
        for a, b in pairs[::7]:
            value = a
            for number, other in chain_steps(a, b, width):
                value = operation(number, value, other, width)
            yield (width, "chain", a, b), (None, width, "chain", None), (a, b), value, False
        for number, a, b in ((79, mask, 1), (85, mask, mask), (91, low, mask), (90, low, mask), (82, low, 0 & mask),
                             (92, low, mask), (93, mask, 1)):
            yield case((number, "constants", a, b), (number, width, "value", (a, b)), (),
                       lambda: operation(number, a, b, width))


WASM_HOST = """
Error.stackTraceLimit = 0;
const {modules, calls, tables} = JSON.parse(require("fs").readFileSync(0, "utf8"));
const entries = modules.map(hex => {
  const {exports} = new WebAssembly.Instance(new WebAssembly.Module(Buffer.from(hex, "hex")));
  return exports.entry || exports._start;
});
for (const [index, width, args] of calls) {
  try {
    const value = entries[index](...args.map(([v, w]) => w > 32 ? BigInt(v) : Number(v)));
    console.log(value === undefined ? "ok" : String(BigInt.asUintN(width, BigInt(value))));
  } catch (error) {
    console.log("trap " + error.message);
  }
}
for (const index of tables) {
  const table = new Uint16Array(65536);
  for (let i = 0; i < 65536; i++) {
    try {
      table[i] = entries[index](i >> 8, i & 255);
    } catch (error) {
      table[i] = 0x8000 + (error.message === "unreachable" ? 3 : /by zero$/.test(error.message) ? 2 : 0);
    }
  }
  console.log(Buffer.from(table.buffer).toString("base64"));
}
"""


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class CheckedArithmeticTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def build(self, target, batch=None, compiler=SEED):
        edited, snapshot = self.directory / "edited.xax", self.directory / "snapshot.xax"
        program = self.directory / target
        for arguments in (("edit", HARNESS, batch or BATCHES / f"conformance-{target}.batch", edited),
                          ("verify", edited, self.directory / "rejection"), ("resolve", edited, snapshot),
                          ("build", snapshot, program, self.directory / "provenance")):
            subprocess.run([compiler, *arguments], check=True, capture_output=True)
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

    def test_x86_64_all_widths(self):
        """33 and 63 bits too, built by ``$XAXC`` (else the pinned seed)."""
        batch = self.directory / "all-widths.batch"
        batch.write_text(all_widths_x86_64(), newline="\n")
        try:
            program = self.build("x86_64", batch, os.environ.get("XAXC", SEED))
        except subprocess.CalledProcessError:
            if "XAXC" in os.environ:
                raise
            self.skipTest("NOT RUN: the pinned seed refuses 33 and 63 bits (NATIVE-AND-IMM32); set XAXC")
        values, traps = cases("x86_64", random.Random(548), ALL_WIDTHS)
        self.check_values([program], values)
        for label, record, reason in traps:
            self.assertEqual(trap_x86_64(program, record), (signal.SIGILL, reason), label)

    def compiled(self, snapshot, name):
        """The artifact that ``$XAXC`` or the pinned seed builds, or None where it rejects or declines."""
        source, artifact = self.directory / "request.xax", self.directory / name
        source.write_bytes(snapshot)
        done = subprocess.run([os.environ.get("XAXC", SEED), "build", source, artifact, self.directory / "provenance"],
                              capture_output=True)
        return artifact.read_bytes() if done.returncode == 0 else None

    def wasm_tools(self):
        """``node``, after checking that the compiler under test lowers the operations on WebAssembly."""
        import xax_compiler as X

        node = shutil.which("node")
        if not node:
            self.skipTest("NOT RUN: needs node")
        if "XAXC" not in os.environ and self.compiled(scalar_snapshot(X.wasm32_target(), 79, 32, "value"), "probe") is None:
            self.skipTest("NOT RUN: the pinned seed does not lower these on WebAssembly; set XAXC")
        return node

    def run_wasm(self, node, modules, calls, tables=()):
        done = subprocess.run([node, "-e", WASM_HOST],
                              input=json.dumps({"modules": modules, "calls": calls, "tables": tables}),
                              capture_output=True, text=True, check=True, timeout=600)
        results = done.stdout.splitlines()
        self.assertEqual(len(results), len(calls) + len(tables))
        return results

    def check_trap(self, actual, reason, label):
        """A zero divisor traps in the engine's division; overflow is `unreachable`."""
        self.assertRegex(actual, "^trap .*(divide|remainder) by zero$" if reason == DIVIDE else "^trap unreachable$", label)

    def test_wasm(self):
        node = self.wasm_tools()
        import xax_compiler as X

        exact = {number: exhaustive_bytes(number) for number in range(79, 96)}
        for target in (X.wasm32_target(), X.wasm32_general_target()):
            modules, index, calls, expected = [], {}, [], []

            def module(key):
                if key not in index:
                    number, width, shape, constants = key
                    image = self.compiled(scalar_snapshot(target, number, width, shape, constants), "module")
                    self.assertIsNotNone(image, key)
                    index[key] = len(modules)
                    modules.append(image.hex())
                return index[key]

            for label, key, arguments, want, trap in scalar_cases(random.Random(548)):
                width = key[1]
                types = (1, width, width) if key[2] == "guarded" else (width, width)
                calls.append((module(key), width, [(str(v), w) for v, w in zip(arguments, types)]))
                expected.append((label, want, trap))
            tables = [module((number, 8, "value", None)) for number in exact]
            results = self.run_wasm(node, modules, calls, tables)
            for (label, want, trap), actual in zip(expected, results):
                if trap:
                    self.check_trap(actual, want, label)
                else:
                    self.assertEqual(actual, str(want), label)
            for number, line in zip(exact, results[len(calls):]):
                actual = array("H", base64.b64decode(line))
                wrong = [i for i in range(65536) if actual[i] != exact[number][i]][:1]
                self.assertEqual(wrong, [], (number, [(i >> 8, i & 255, actual[i], exact[number][i]) for i in wrong]))

    def test_wasm_commands(self):
        """WASI commands and browser pages."""
        node = self.wasm_tools()
        import xax_compiler as X

        for target in (X.wasm32_wasi_target(), X.wasm32_browser_target()):
            modules, expected = [], []
            for label, width, calls, reason in command_cases(random.Random(349)):
                image = self.compiled(start_snapshot(target, width, calls), "module")
                self.assertIsNotNone(image, label)
                if not image.startswith(b"\0asm"):  # the browser page carries its module in base64
                    image = base64.b64decode(re.search(rb'atob\("([A-Za-z0-9+/=]+)"\)', image)[1])
                modules.append(image.hex())
                expected.append((label, reason))
            results = self.run_wasm(node, modules, [(i, 1, []) for i in range(len(modules))])
            for (label, reason), actual in zip(expected, results):
                if reason:
                    self.check_trap(actual, reason, label)
                else:
                    self.assertEqual(actual, "ok", label)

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
