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
import contextlib
import ctypes
import json
import mmap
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
EVERY_WIDTH = (1, 7, 8, 16, 24, 31, 32, 33, 40, 48, 56, 63, 64)  # the containers below, and WebAssembly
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


def unverified_program(objects, entry, target, artifact=None):
    """A build request for ``entry``.  The reference verifier does not know operations 79 to 95."""
    import xax_build
    from test_xax_selfhost_general_build import _program

    with mock.patch.object(xax_build, "verify_object", lambda *a, **k: None), \
            mock.patch.object(xax_build, "verify_store", lambda *a, **k: None):
        kinds = (artifact or xax_build.ArtifactKind.NATIVE_IMAGE,)
        return _program(objects, {b"image": entry}, target, artifacts=kinds).data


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


def start_snapshot(target, width, calls, artifact=None):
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
    return unverified_program((*objects, *graph.objects.values()), entry, target, artifact)


def binary_function(number, width):
    """The function of two ``bits<width>`` values that applies ``number``, and the objects it names."""
    import xax_compiler as X
    from xax_graph_builder import GraphBuilder

    type_ = X.bits_type(width)
    graph = GraphBuilder()
    block = graph.block(type_, type_)
    block.ret(block.op1(number, block.params, type_))
    return graph.function((type_, type_), (type_,)), (*graph.objects.values(), type_)


def library_snapshot(target, number, width, artifact=None):
    function, objects = binary_function(number, width)
    return unverified_program(objects, function, target, artifact)


def export_snapshot(number, width):
    """A request for a Windows DLL that exports ``binary_function``."""
    import xax_build
    import xax_compiler as X
    from test_xax_selfhost_general_build import build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy

    function, objects = binary_function(number, width)
    symbol = X.windows_export_symbol(function, b"f")
    module = X.object_with_refs(X.Kind.MODULE, (function, symbol))
    app = package(b"app", (module,), build_entries=((b"lib", function),), dependencies=())
    target, profile, policy = X.x86_64_windows_pe_target(), build_profile(), trust_policy()
    with mock.patch.object(xax_build, "verify_object", lambda *a, **k: None), \
            mock.patch.object(xax_build, "verify_store", lambda *a, **k: None):
        request = build_request(app, b"lib", target, profile, requested_artifacts=(xax_build.ArtifactKind.WINDOWS_DLL,))
        everything = (*objects, function, symbol, module, app, target, profile, policy, request)
        return snapshot_store(resolve_packages(request, everything, policy, b"resolver-v1"), everything).data


# A caller of one compiled function: the System V arguments (RDI, RSI) to Win64's (RCX, RDX), shadow space, call.
WIN64_THUNK = bytes.fromhex("4889f9" "4889f2" "4883ec28" "49bb")


def call_x86_64(memory, start, pairs):
    """The function at ``start`` of the position-independent ``memory`` (Win64 convention) on each pair."""
    entry = (len(memory) + 15) & ~15
    mapping = mmap.mmap(-1, entry + 4096, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    address = ctypes.addressof(ctypes.c_char.from_buffer(mapping))
    mapping.write(memory)
    mapping.seek(entry)
    mapping.write(WIN64_THUNK + struct.pack("<Q", address + start) + bytes.fromhex("41ffd3" "4883c428" "c3"))
    call = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64)(address + entry)
    return [call(a, b) for a, b in pairs]


def exported(image):
    """A PE image's sections laid out by RVA, and the RVA of its first export."""
    header, = struct.unpack_from("<I", image, 0x3C)
    count, optional_size = struct.unpack_from("<H12xH", image, header + 6)
    optional = header + 24
    memory = bytearray(struct.unpack_from("<I", image, optional + 56)[0])
    for index in range(count):
        virtual, address, raw, offset = struct.unpack_from("<IIII", image, optional + optional_size + 40 * index + 8)
        size = min(virtual, raw)
        memory[address:address + size] = image[offset:offset + size]
    table, = struct.unpack_from("<I", image, optional + 112)
    functions, = struct.unpack_from("<I", memory, table + 28)
    return bytes(memory), struct.unpack_from("<I", memory, functions)[0]


def aarch64_caller(code):
    """A static Linux AArch64 executable that calls ``code`` (a raw AAPCS64 image) with x0 and x1 from each 16-byte
    record of standard input and writes x0."""
    words = 22
    code_at = (words * 4 + 15) & ~15
    buffer = (code_at + len(code) + 15) & ~15

    def movz(register, value):
        return 0xD2800000 | value << 5 | register

    def adr(register, at):
        offset = buffer - 4 * at
        return 0x10000000 | (offset & 3) << 29 | (offset >> 2 & 0x7FFFF) << 5 | register

    text = [movz(0, 0), adr(1, 1), movz(2, 16), movz(8, 63), 0xD4000001,  # 0: read(0, buffer, 16)
            0xF100401F, 0x54000001 | (19 - 6) << 5,                       # cmp x0, 16; b.ne 19
            adr(9, 7), 0xA9400520,                                        # ldp x0, x1, [buffer]
            0x94000000 | (code_at // 4 - 9),                              # bl code
            adr(9, 10), 0xF9000120,                                       # str x0, [buffer]
            movz(0, 1), 0xAA0903E1, movz(2, 8), movz(8, 64), 0xD4000001,  # write(1, buffer, 8)
            0x14000000 | (-17 & 0x3FFFFFF),                               # b 0
            0xD503201F,
            movz(0, 0), movz(8, 93), 0xD4000001]                          # 19: exit(0)
    assert len(text) == words
    body = struct.pack(f"<{words}I", *text).ljust(code_at, b"\0") + code
    base, head = 0x400000, 0x1000
    header = b"\x7fELF\x02\x01\x01" + bytes(9)
    header += struct.pack("<HHIQQQIHHHHHH", 2, 183, 1, base + head, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    header += struct.pack("<IIQQQQQQ", 1, 7, head, base + head, base + head, len(body), buffer + 16, 0x1000)
    return header.ljust(head, b"\0") + body


def pe_snapshot(width, calls):
    """A PE executable that makes each ``call`` (number, a, b, expected) and exits with ``number - 78`` on the first
    that differs.  The operands are mixed with the difference of two equal handles, so nothing folds."""
    import xax_compiler as X
    from xax_compiler import Operation as O
    from xax_graph_builder import GraphBuilder
    from xax_platform import win32_kernel32_api

    api = win32_kernel32_api()
    type_, bit, b32, b64 = X.bits_type(width), X.bits_type(1), X.bits_type(32), X.bits_type(64)
    graph = GraphBuilder()
    block = graph.block(api.process_effect)
    process = block.params[0]
    handles = []
    for _ in range(2):
        handle, process = block.op(O.CALL_FOREIGN, (block.const(b32, 2**32 - 11), process), (b64, api.process_effect),
                                   entity=api.get_std_handle)
        handles.append(handle)
    zero = block.op1(O.SUB_WRAP, tuple(handles), b64)
    zero = zero if width == 64 else block.op1(O.INT_TRUNCATE, (zero,), type_)
    objects, functions = [type_, bit, b32, b64], {}
    for number, a, b, expected in calls:
        if number not in functions:
            functions[number], named = binary_function(number, width)
            objects += [*named, functions[number]]
        values = tuple(block.op1(O.BIT_XOR, (block.const(type_, v), zero), type_) for v in (a, b))
        result = block.op1(O.CALL_DIRECT, values, type_, entity=functions[number])
        same = block.op1(O.INT_COMPARE, (result, block.const(type_, expected)), bit, attributes=(X.IntCompare.EQ,))
        after, failed = graph.block(api.process_effect), graph.block(api.process_effect)
        block.cbr(same, after, (process,), failed, (process,))
        code = failed.const(b32, number - 78)
        failed.ret(code, failed.op1(O.CALL_FOREIGN, (code, failed.params[0]), api.process_effect, entity=api.exit_process))
        block, process = after, after.params[0]
    code = block.const(b32, 0)
    block.ret(code, block.op1(O.CALL_FOREIGN, (code, process), api.process_effect, entity=api.exit_process))
    entry = graph.function((api.process_effect,), (b32, api.process_effect))
    everything = {o.cid: o for o in (*objects, *graph.objects.values(), *api.types, *api.symbols)}
    return unverified_program(tuple(everything.values()), entry, X.x86_64_windows_pe_target())


def returning(number, width, rnd):
    """Pairs on which ``number`` returns (the signed limits, 0, 1, -1 and a sample of ``operands``), and the words."""
    mask, low = (1 << width) - 1, 1 << (width - 1)
    edges = [(a & mask, b & mask) for a in (0, 1, -1, low, low - 1) for b in (0, 1, -1, low, low - 1)]
    pool = operands(width, rnd)
    pairs, expected = [], []
    for a, b in edges + rnd.sample(pool, min(100, len(pool))):
        try:
            expected.append(operation(number, a, b, width))
        except Trap:
            continue
        pairs.append((a, b))
    return pairs, expected


def command_cases(rnd, widths=ALL_WIDTHS):
    """(label, width, calls of ``start_snapshot``, expected trap reason or 0): per width one command with four values of
    every operation, and one command for each operation and reason that traps."""
    for width in widths:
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


def scalar_cases(rnd, widths=ALL_WIDTHS):
    """(label, (operation, width, shape, constants), arguments, expected word or trap reason, is a trap)."""
    for width in widths:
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

            for label, key, arguments, want, trap in scalar_cases(random.Random(548), EVERY_WIDTH):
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
            for label, width, calls, reason in command_cases(random.Random(349), EVERY_WIDTH):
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

    def toolchain(self):
        """``$XAXC``: the containers below are stated for this release's compiler, not for the pinned seed."""
        if "XAXC" not in os.environ:
            self.skipTest("NOT RUN: set XAXC")

    def rule(self, snapshot):
        """The rule that refuses ``snapshot``, else "declined" or "built"."""
        from xax_selfhost_diagnostics import decode_record

        source, artifact = self.directory / "request.xax", self.directory / "out"
        source.write_bytes(snapshot)
        done = subprocess.run([os.environ["XAXC"], "build", source, artifact, self.directory / "provenance"],
                              capture_output=True, timeout=600)
        if done.returncode == 1:
            return str(decode_record([word for word, in struct.iter_unpack("<Q", artifact.read_bytes())]).rule)
        self.assertIn(done.returncode, (0, 2), done.stderr)
        return "built" if done.returncode == 0 else "declined"

    def check_calls(self, label, run, number, width):
        pairs, expected = returning(number, width, random.Random(1000 * number + width))
        actual = run(pairs)
        self.assertEqual(len(actual), len(pairs), (label, number, width))
        wrong = [(a, b, want, got) for (a, b), want, got in zip(pairs, expected, actual)
                 if got & (1 << width) - 1 != want]
        self.assertEqual(wrong[:1], [], (label, number, width))

    def test_windows_dll(self):
        """x86-64 PE code, every operation and width: the DLL's export, called on Linux from its mapped sections."""
        self.toolchain()
        for width in EVERY_WIDTH:
            for number in range(79, 96):
                image = self.compiled(export_snapshot(number, width), "dll")
                self.assertIsNotNone(image, (number, width))
                memory, start = exported(image)
                self.check_calls("dll", lambda pairs: call_x86_64(memory, start, pairs), number, width)

    def test_windows_executables(self):
        """PE executables, run where this Linux host starts Windows programs (WSL), else NOT RUN."""
        self.toolchain()
        program = self.directory / "x.exe"
        for width in EVERY_WIDTH:
            calls = []
            for number in range(79, 96):
                pairs, expected = returning(number, width, random.Random(number + width))
                calls += [(number, a, b, want) for (a, b), want in list(zip(pairs, expected))[::5]]
            program.write_bytes(self.compiled(pe_snapshot(width, calls), "image"))
            program.chmod(0o755)
            if not Path("/proc/sys/fs/binfmt_misc/WSLInterop").exists():
                self.skipTest("NOT RUN: built, but this host starts no Windows program")
            done = subprocess.run([program], capture_output=True, timeout=600)
            self.assertEqual(done.returncode, 0, (width, "operation", 78 + done.returncode))

    def test_linux_executables(self):
        """x86-64 ELF (static and dynamic) natively, AArch64 ELF under qemu-user (an emulator): each executable checks
        every operation itself and exits with ``number - 78`` on the first difference."""
        self.toolchain()
        import test_native_0062_integer_widths as programs
        import xax_compiler as X
        from xax_linux_aarch64 import linux_aarch64_api

        def make(number, type_):
            def build(graph):
                block = graph.block(type_, type_)
                block.ret(block.op1(number, block.params, type_))
            return build

        hosts = [("static", [], {}),
                 ("dynamic", [], {"x86_64_linux_exec_target": X.x86_64_linux_dynamic_exec_target})]
        if shutil.which("qemu-aarch64"):
            hosts.append(("aarch64", [shutil.which("qemu-aarch64")],
                          {"x86_64_linux_exec_target": X.aarch64_linux_exec_target}))
        for width in EVERY_WIDTH:
            type_, cases = X.bits_type(width), []
            for number in range(79, 96):
                pairs, expected = returning(number, width, random.Random(number + width))
                calls = [((a, b), want) for (a, b), want in list(zip(pairs, expected))[::5]]
                cases.append((str(number), (type_, type_), type_, make(number, type_), calls))
            for name, runner, targets in hosts:
                api = linux_aarch64_api if name == "aarch64" else programs.linux_api
                with mock.patch.object(programs, "linux_api", api), mock.patch.multiple(X, **targets) if targets                         else contextlib.nullcontext():
                    snapshot = programs.program(cases)
                program = self.directory / name
                program.write_bytes(self.compiled(snapshot, "image"))
                program.chmod(0o755)
                done = subprocess.run([*runner, program], capture_output=True, timeout=600)
                self.assertEqual(done.returncode, 0, (name, width, "operation", 78 + done.returncode))

    def test_load_images(self):
        """x86-64 load images: 93 to 95 run; 79 to 92 are refused, so these containers are not covered."""
        self.toolchain()
        import xax_compiler as X

        for target in (X.x86_64_windows_target(), X.x86_64_windows_general_target()):
            for width in EVERY_WIDTH:
                for number in (93, 94, 95):
                    image = self.compiled(library_snapshot(target, number, width), "image")
                    self.assertIsNotNone(image, (number, width))
                    self.check_calls("load", lambda pairs: call_x86_64(image, 0, pairs), number, width)
                for number in range(79, 93):
                    self.assertEqual(self.rule(library_snapshot(target, number, width)), "NATIVE-OP-TARGET-SUPPORTED",
                                     (number, width))

    def test_wider_than_64_bits(self):
        """No AArch64 executable or raw image is built from a value wider than 64 bits; x86-64 has the same limit."""
        self.toolchain()
        import test_native_0062_integer_widths as programs
        import xax_compiler as X
        from xax_linux_aarch64 import linux_aarch64_api

        def make(type_):
            def build(graph):
                block = graph.block(programs.B64, programs.B64)
                wide = [block.op1(X.Operation.INT_ZERO_EXTEND, (value,), type_) for value in block.params]
                total = block.op1(X.Operation.ADD_WRAP, wide, type_)
                block.ret(block.op1(X.Operation.INT_TRUNCATE, (total,), programs.B64))
            return build

        raw = library_snapshot(X.aarch64_baremetal_general_target(), X.Operation.ADD_WRAP, 64)
        self.assertEqual(self.rule(raw), "built", 64)
        for width in (65, 128):
            cases = [("add", (programs.B64, programs.B64), programs.B64, make(X.bits_type(width)), [((1, 2), 3)])]
            with mock.patch.object(programs, "linux_api", linux_aarch64_api), \
                    mock.patch.object(X, "x86_64_linux_exec_target", X.aarch64_linux_exec_target):
                executable = programs.program(cases)
            self.assertEqual(self.rule(executable), "declined", width)
            raw = library_snapshot(X.aarch64_baremetal_general_target(), X.Operation.ADD_WRAP, width)
            self.assertEqual(self.rule(raw), "declined", width)

    def test_aarch64_raw_images(self):
        """AArch64 raw images under qemu-user (an emulator): 93 to 95 run; 79 to 92 are refused (not covered)."""
        self.toolchain()
        qemu = shutil.which("qemu-aarch64")
        if not qemu:
            self.skipTest("NOT RUN: needs qemu-aarch64")
        import xax_compiler as X

        caller, records = self.directory / "caller", self.directory / "pairs"

        def run(image, pairs):
            caller.write_bytes(aarch64_caller(image))
            caller.chmod(0o755)
            records.write_bytes(b"".join(struct.pack("<2Q", *pair) for pair in pairs))
            with records.open("rb") as source:
                done = subprocess.run([qemu, caller], stdin=source, capture_output=True, timeout=600)
            self.assertEqual(done.returncode, 0, done.stderr)
            return [word for word, in struct.iter_unpack("<Q", done.stdout)]

        for target, widths in ((X.aarch64_baremetal_general_target(), EVERY_WIDTH),
                               (X.aarch64_baremetal_target(), (32, 64)), (X.aarch64_baremetal_atomic_target(), (32, 64))):
            for width in EVERY_WIDTH:
                for number in (93, 94, 95):
                    snapshot = library_snapshot(target, number, width)
                    if width not in widths:
                        self.assertEqual(self.rule(snapshot), "AARCH64-ARITHMETIC-BITS", (number, width))
                        continue
                    image = self.compiled(snapshot, "image")
                    self.assertIsNotNone(image, (number, width))
                    self.check_calls("raw", lambda pairs: run(image, pairs), number, width)
                for number in range(79, 93):
                    self.assertEqual(self.rule(library_snapshot(target, number, width)), "AARCH64-OP-TARGET-SUPPORTED",
                                     (number, width))

    def test_jvm(self):
        """Executable JARs check 93 to 95 themselves; every JVM profile refuses 79 to 92 (not covered)."""
        self.toolchain()
        import xax_compiler as X
        from xax_build import ArtifactKind

        java = shutil.which("java")
        jar = self.directory / "x.jar"
        for width in EVERY_WIDTH:
            calls = []
            for number in (93, 94, 95):
                pairs, expected = returning(number, width, random.Random(number + width))
                calls += [(number, a, b, want) for (a, b), want in list(zip(pairs, expected))[::4]]
            for at in range(0, len(calls), 30):  # one entry method holds about this many
                jar.write_bytes(self.compiled(start_snapshot(X.jvm_classfile_target(), width, calls[at:at + 30],
                                                             ArtifactKind.JVM_EXECUTABLE_JAR), "image"))
                if java:
                    done = subprocess.run([java, "-jar", jar], capture_output=True, text=True, timeout=600)
                    self.assertEqual(done.returncode, 0, (width, at, done.stderr))
            for target in (X.jvm_classfile_target(), X.jvm_classfile_memory_target(), X.jvm_classfile_general_target()):
                for number in range(79, 93):
                    self.assertEqual(self.rule(library_snapshot(target, number, width, ArtifactKind.JVM_LIBRARY_JAR)),
                                     "JVM-OP-TARGET-SUPPORTED", (number, width))
        for number in range(79, 93):
            entry = start_snapshot(X.jvm_classfile_target(), 32, [(number, 3, 3, None)], ArtifactKind.JVM_EXECUTABLE_JAR)
            self.assertEqual(self.rule(entry), "JVM-OP-TARGET-SUPPORTED", number)
        if not java:
            self.skipTest("NOT RUN: built and refused as stated, but no java to run the JARs")

    def test_spirv_and_riscv(self):
        """SPIR-V and RISC-V refuse 79 to 92 by rule.  SPIR-V lowers 93 to 95 to the module of the wrapping operation
        (NOT RUN: no Vulkan device)."""
        self.toolchain()
        import xax_compiler as X
        from test_xax_spirv import MEM, binding
        from xax_graph_builder import GraphBuilder

        b32 = X.bits_type(32)

        def kernel(number):
            triple = binding(64)
            graph = GraphBuilder()
            block = graph.block(b32, *triple)
            invocation, pointer, view, memory = block.params
            value = block.op1(number, (invocation, block.const(b32, 3)), b32)
            offset = block.op1(X.Operation.MUL_WRAP, (invocation, block.const(b32, 4)), b32)
            memory = block.op1(X.Operation.CHECKED_STORE_BITS_LE, (pointer, offset, value, memory), MEM,
                               attributes=(4, 1))
            block.ret(pointer, view, memory)
            entry = graph.function((b32, *triple), triple)
            return unverified_program((*graph.objects.values(), b32), entry, X.spirv_vulkan_compute_target())

        for number in range(79, 93):
            self.assertEqual(self.rule(kernel(number)), "SPIRV-OP-TARGET-SUPPORTED", number)
            self.assertEqual(self.rule(library_snapshot(X.riscv64_baremetal_target(), number, 32)),
                             "RISCV64-OP-TARGET-SUPPORTED", number)
        for number, wrap in ((93, X.Operation.ADD_WRAP), (94, X.Operation.SUB_WRAP), (95, X.Operation.MUL_WRAP)):
            module = self.compiled(kernel(number), "intended")
            self.assertIsNotNone(module, number)
            self.assertEqual(module, self.compiled(kernel(wrap), "wrap"), number)

    def test_android_apk(self):
        """The APK build declines 79 to 92 (not covered); 93 to 95 build at 32 and 64 bits (NOT RUN: no device)."""
        self.toolchain()
        import dataclasses
        import xax_build
        import xax_compiler as X
        import benchmarks.bench_android_managed_bridge as bridge
        import test_xax_selfhost_general_build as general

        def apk(number, width):
            type_, constant = X.bits_type(width), X.constant(X.bits_type(width), 3)
            function, objects = binary_function(number, width)
            nodes = (X.Node(X.Operation.CONSTANT, (), (type_,), entity=constant),
                     X.Node(X.Operation.CALL_DIRECT, (X.ValueRef(1, 0, 0),) * 2, (type_,), entity=function))
            fragment, reader, made = bridge.graph_fragment, bridge._reader, []

            def callback_first(blocks, *a, **k):
                if not made:
                    made.append(1)
                    blocks = [dataclasses.replace(blocks[0], nodes=nodes)]
                return fragment(blocks, *a, **k)

            def with_function(functions, named, target, *a, **k):
                named = {item.cid: item for item in (*named, *objects, function, constant)}
                return reader(functions, tuple(named.values()), target, *a, **k)

            with mock.patch.object(bridge, "graph_fragment", callback_first),                     mock.patch.object(bridge, "_reader", with_function),                     mock.patch.object(bridge, "compile_android_shared", lambda *a, **k: None), \
                    mock.patch.object(xax_build, "verify_object", lambda *a, **k: None), \
                    mock.patch.object(xax_build, "verify_store", lambda *a, **k: None):
                return general._android_snapshot().data

        for width in (32, 64):
            for number in range(79, 93):
                self.assertEqual(self.rule(apk(number, width)), "declined", (number, width))
            for number in (93, 94, 95):
                self.assertEqual(self.rule(apk(number, width)), "built", (number, width))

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
