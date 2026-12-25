"""The bounded-stack build (ADR-499) and the stack bound of its size report (ADR-462, ADR-532), run by the pinned
Linux seed (``XAXC`` names another compiler).

The AArch64 bound (ADR-532) is in no seed before release 0062, so without ``XAXC`` those tests are not run until such a
seed is pinned.

The verdicts are those of the committed ``native/0060/stack-*.xax`` stores.  The bound is compared with the stack that
a run used: on x86-64 the process is single-stepped with ptrace and every byte below its first stack pointer is checked
for writes; on AArch64 ``qemu-aarch64`` logs the stack pointer before every instruction (emulation, not a device).
"""

import ctypes
import os
import platform
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_build import build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy
from xax_graph_builder import GraphBuilder, program_store

COMPILER = Path(__file__).resolve().parents[1]
STORES = COMPILER / "bootstrap/evolution/native/0060"
SEED = os.environ.get("XAXC") or str(COMPILER / "bootstrap/seed/xaxc-linux-x86_64")
LINUX_X86_64 = platform.system() == "Linux" and platform.machine() == "x86_64"
QEMU = shutil.which("qemu-aarch64")
FIRST_RELEASE = 62  # the first release whose compiler gives the AArch64 bound
CARRIER = X.SemanticObject.create(X.Kind.TARGET, bytes([20]) + b"xax-bounded-stack-v1")
B32 = X.bits_type(32)
ROW = 12  # report words per function: CID (4), offset, code, frame, checks, own, class, bound, culprit
REJECTED = {"recursion": b"STACK-BOUND-RECURSION", "indirect": b"STACK-BOUND-INDIRECT-CALL", "callback": b"STACK-BOUND-CALLBACK",
            "carrier-unknown": b"STACK-BOUND-CARRIER"}


def _api(arm64):
    if arm64:
        from xax_linux_aarch64 import linux_aarch64_api

        return linux_aarch64_api(), X.aarch64_linux_exec_target()
    from xax_linux import linux_api

    return linux_api(), X.x86_64_linux_exec_target()


def _function(parameters, compute):
    """A one-block ``(bits32 * parameters) -> bits32`` function: ``(function, its graph's objects)``."""
    graph = GraphBuilder()
    block = graph.block(*(B32,) * parameters)
    block.ret(compute(block, block.params))
    function = graph.function((B32,) * parameters, (B32,))
    return function, tuple(graph.objects.values())


def _chain(depth, live, arguments=1, divide=False):
    """``value(x)``: ``depth`` calls below it, each frame keeping ``live`` values across its call, and a leaf of
    ``arguments`` parameters; ``divide`` adds a division to the leaf, so it has a trap."""
    def leaf(block, params):
        total = params[0]
        for value in params[1:]:
            total = block.op1(X.Operation.ADD_WRAP, (total, value), B32)
        if divide:
            total = block.op1(X.Operation.UDIV, (total, params[0]), B32)
        return block.op1(X.Operation.ADD_WRAP, (total, block.const(B32, 1)), B32)

    function, objects = _function(arguments, leaf)
    count = arguments
    for level in range(depth):
        def caller(block, params, callee=function, count=count):
            (x,) = params
            kept = [block.op1(X.Operation.MUL_WRAP, (x, block.const(B32, 3 + 2 * i)), B32) for i in range(live)]
            total = block.op1(X.Operation.CALL_DIRECT, (x,) * count, B32, entity=callee)
            for value in kept:
                total = block.op1(X.Operation.ADD_WRAP, (total, value), B32)
            return total

        function, more = _function(1, caller)
        objects += more
        count = 1
    return function, objects


def _pinned_release() -> int:
    lines = (COMPILER / "bootstrap/RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


def _loop(depth, live):
    """``value(x)``: a loop that calls ``_chain(depth, 2)`` ``x`` times and keeps ``live`` values across the call."""
    callee, objects = _chain(depth, 2)
    graph = GraphBuilder()
    entry, head, body, done = graph.block(B32), graph.block(B32, B32, B32), graph.block(B32, B32, B32), graph.block(B32)
    (x,) = entry.params
    entry.br(head, entry.const(B32, 0), x, x)
    i, total, count = head.params
    less = head.op1(X.Operation.INT_COMPARE, (i, count), X.bits_type(1), attributes=(X.IntCompare.ULT,))
    head.cbr(less, body, (i, total, count), done, (total,))
    i, total, count = body.params
    kept = [body.op1(X.Operation.MUL_WRAP, (total, body.const(B32, 3 + 2 * k)), B32) for k in range(live)]
    total = body.op1(X.Operation.CALL_DIRECT, (total,), B32, entity=callee)
    for value in kept:
        total = body.op1(X.Operation.ADD_WRAP, (total, value), B32)
    body.br(head, body.op1(X.Operation.ADD_WRAP, (i, body.const(B32, 1)), B32), total, count)
    done.ret(done.params[0])
    return graph.function((B32,), (B32,)), objects + tuple(graph.objects.values())


def _allocation(size):
    """``value(x)``: ``x`` through ``size`` bytes of ``stack.alloc``."""
    pointer, owner, memory = X.pointer_type(B32, alignment=4), X.stack_owner_type(), X.memory_effect_type()
    graph = GraphBuilder()
    block = graph.block(B32)
    (x,) = block.params
    at, held, effect = block.op(X.Operation.STACK_ALLOC, (), (pointer, owner, memory), attributes=(size, 4))
    (effect,) = block.op(X.Operation.STORE_BITS_LE, (at, x, effect), (memory,), attributes=(4, 4))
    value, effect = block.op(X.Operation.LOAD_BITS_LE, (at, effect), (B32, memory), attributes=(4, 4))
    block.op(X.Operation.STACK_END, (held, effect), ())
    block.ret(value)
    return graph.function((B32,), (B32,)), (*graph.objects.values(), pointer, owner, memory)


def _program(function, objects, arm64, *, carrier=True, target=None):
    """A snapshot store whose process entry exits with ``function(5) & 0xff``, carrying the bounded-stack member."""
    api, exec_target = _api(arm64)
    target = target or exec_target
    graph = GraphBuilder()
    block = graph.block(api.process_effect, api.filesystem_effect)
    process, filesystem = block.params
    value = block.op1(X.Operation.CALL_DIRECT, (block.const(B32, 5),), B32, entity=function)
    status = block.op1(X.Operation.BIT_AND, (value, block.const(B32, 0xFF)), B32)
    process = block.op1(X.Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_group)
    block.ret(status, process, filesystem)
    entry = graph.function((api.process_effect, api.filesystem_effect), (B32, api.process_effect, api.filesystem_effect))
    reader = program_store(entry, target, (*objects, *graph.objects.values(), *api.types))
    old = next(item for item in reader.objects() if item.kind == X.Kind.MODULE)
    entry = next(reader.get(cid) for cid in old.references if reader.get(cid).kind == X.Kind.FUNCTION)
    inner = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT))
    module = X.object_with_refs(X.Kind.MODULE, (entry, CARRIER) if carrier else (entry,))
    app = package(b"app", (module,), build_entries=((b"image", entry),))
    profile, policy = build_profile(), trust_policy()
    request = build_request(app, b"image", target, profile)
    everything = (*inner, *((CARRIER,) if carrier else ()), module, app, target, profile, policy, request)
    return snapshot_store(resolve_packages(request, everything, policy, b"resolver-v1"), everything)


@unittest.skipUnless(LINUX_X86_64, "NOT RUN: Linux x86-64 seed")
class BoundedStackTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def xaxc(self, *arguments):
        return subprocess.run([SEED, *map(str, arguments)], timeout=600).returncode

    def record(self, *arguments):
        """The rejection record ``arguments`` writes as their last path."""
        self.assertEqual(self.xaxc(*arguments), 1)
        out = Path(arguments[2])  # verify: the record; build: the artifact path holds it
        if arguments[0] != "verify":  # build writes it in the store form; `edit` renders it
            text = self.directory / "record.txt"
            self.xaxc("edit", arguments[1], out, text)
            out = text
        return out.read_bytes()

    def test_verdicts_of_the_committed_stores(self):
        out = self.directory / "out"
        for name in ("direct", *REJECTED):
            with self.subTest(store=name):
                base = STORES / f"stack-base-{'direct' if name == 'carrier-unknown' else name}.xax"
                store = STORES / f"stack-{name}.xax"
                self.assertEqual(self.xaxc("verify", base, out), 0)
                self.assertEqual(self.xaxc("edit", base, STORES / f"stack-{name}.batch", out), 0)
                self.assertEqual(out.read_bytes(), store.read_bytes())
                if name in REJECTED:
                    record = self.record("verify", store, out)
                    self.assertIn(b"XAX.BOUNDS.STACK", record)
                    self.assertIn(REJECTED[name], record)
                else:
                    self.assertEqual(self.xaxc("verify", store, out), 0)

    def report(self, reader):
        """``build-report``: ``(image path, the image's function rows, the entry's row)``."""
        snapshot, image, provenance, report = (self.directory / name for name in ("snapshot.xax", "image", "provenance", "report"))
        snapshot.write_bytes(reader.data)
        self.assertEqual(self.xaxc("build-report", snapshot, image, provenance, report), 0)
        image.chmod(0o755)
        data = report.read_bytes()
        words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
        rows = [words[20 + ROW * k:20 + ROW * (k + 1)] for k in range(words[19])]
        code = image.read_bytes()
        offset = int.from_bytes(code[24:32], "little") - 0x400000  # the static image's load address
        return image, rows, next((row for row in rows if row[4] == offset), None)

    def test_bound_is_the_measured_stack_x86_64(self):
        cases = {"leaf": _chain(0, 0), "chain": _chain(4, 12), "deep": _chain(12, 2), "stack arguments": _chain(3, 3, 8),
                 "large frames": _chain(2, 300), "trap": _chain(2, 3, divide=True)}
        for name, (function, objects) in cases.items():
            with self.subTest(case=name):
                image, _rows, entry = self.report(_program(function, objects, False))
                self.assertEqual(entry[9], 1)
                used, written = _trace(str(image))
                # a process entry has no return address; the report counts one (ADR-462)
                self.assertEqual(used, entry[10] - 8)
                self.assertLessEqual(written, used)  # no write below the stack pointer

    def test_bounded_build_rejects_recursion(self):
        from test_xax_recursion import factorial_group

        group, group_objects = factorial_group()
        member = X.group_member_function(group, 0)
        reader = _program(member, (*group_objects, member), False)
        snapshot, image, provenance = (self.directory / name for name in ("snapshot.xax", "image", "provenance"))
        snapshot.write_bytes(reader.data)
        self.assertIn(b"STACK-BOUND-RECURSION", self.record("build", snapshot, image, provenance))
        snapshot.write_bytes(_program(member, (*group_objects, member), False, carrier=False).data)
        self.assertEqual(self.xaxc("build", snapshot, image, provenance), 0)

    def need_aarch64_rows(self):
        if not os.environ.get("XAXC") and _pinned_release() < FIRST_RELEASE:
            self.skipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with ADR-532")

    def test_bound_is_the_measured_stack_aarch64(self):
        self.need_aarch64_rows()
        if not QEMU:
            self.skipTest("NOT RUN: qemu-aarch64 is not installed")
        for name, (function, objects) in {"leaf": _chain(0, 0), "chain": _chain(4, 12), "deep": _chain(12, 2),
                                          "stack arguments": _chain(3, 3, 12), "large frames": _chain(2, 300),
                                          "trap": _chain(2, 3, divide=True), "loop": _loop(3, 5), "stack.alloc": _allocation(4000)}.items():
            with self.subTest(case=name):
                image, _rows, entry = self.report(_program(function, objects, True))
                self.assertEqual(entry[9], 1)
                self.assertEqual(_qemu_stack(image, self.directory / "cpu.log"), entry[10])

    def test_aarch64_recursion_is_unknown(self):
        self.need_aarch64_rows()
        from test_xax_recursion import factorial_group, parity_group

        factorial, factorial_objects = factorial_group()
        (parity, parity_objects), even, _odd = parity_group()
        fact, evenness = X.group_member_function(factorial, 0), X.group_member_function(parity, even)
        for name, function, objects in (("self", fact, factorial_objects), ("mutual", evenness, parity_objects)):
            with self.subTest(recursion=name):
                _image, rows, entry = self.report(_program(function, (*objects, function), True, carrier=False))
                self.assertEqual((entry[9], entry[10]), (2, 0))
                self.assertEqual(rows[entry[11]][9:12], [2, 0, entry[11]])

    def test_aarch64_c_import_has_no_rows(self):
        self.need_aarch64_rows()
        from xax_linux_aarch64 import c_function

        absolute = c_function(b"libc.so.6", b"abs", (B32,), (B32,))
        function, objects = _function(1, lambda block, params: block.op1(X.Operation.CALL_FOREIGN, (params[0],), B32, entity=absolute))
        _image, rows, _entry = self.report(_program(function, (*objects, absolute), True, target=X.aarch64_linux_exec_target(dynamic=True)))
        self.assertEqual(rows, [])  # an image with a loader has no AArch64 bound


def _qemu_stack(image, log):
    """The most stack below the first stack pointer in a run under qemu, one instruction per translation block."""
    subprocess.run([QEMU, "-one-insn-per-tb", "-d", "cpu,nochain", "-D", str(log), str(image)], timeout=600)
    values = [int(value, 16) for value in re.findall(r" SP=([0-9a-f]+)", log.read_text())]
    return values[0] - min(values)


def _trace(image):
    """Single-step ``image`` on x86-64 Linux: ``(most stack below the first stack pointer, lowest byte written below
    it)``, the second as a depth, over a window of 65,536 bytes."""
    window, paint = 65536, 0xA5
    libc = ctypes.CDLL(None, use_errno=True)
    libc.ptrace.restype = ctypes.c_long
    libc.ptrace.argtypes = (ctypes.c_long, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)
    registers = (ctypes.c_uint64 * 27)()

    def ptrace(request, data=None):
        if libc.ptrace(request, child, None, data) == -1:
            raise OSError(ctypes.get_errno(), "ptrace")

    child = os.fork()
    if child == 0:
        libc.ptrace(0, 0, None, None)  # TRACEME
        os.execv(image, [image])
    try:
        os.waitpid(child, 0)
        ptrace(0x4200, 0x40)  # SETOPTIONS: TRACEEXIT, so the memory is still there at the end
        ptrace(12, registers)
        first = lowest = registers[19]  # rsp
        memory = os.open(f"/proc/{child}/mem", os.O_RDWR)
        try:
            os.pwrite(memory, bytes([paint]) * window, first - window)
            while True:
                ptrace(9)  # SINGLESTEP
                _pid, status = os.waitpid(child, 0)
                if status >> 16 == 6:  # PTRACE_EVENT_EXIT
                    break
                if not os.WIFSTOPPED(status) or os.WSTOPSIG(status) != 5:
                    raise AssertionError(f"the run ended with wait status {status:#x}")
                ptrace(12, registers)
                lowest = min(lowest, registers[19])
            below = os.pread(memory, window, first - window)
        finally:
            os.close(memory)
    finally:
        libc.ptrace(17, child, None, None)  # DETACH: SIGKILL alone does not leave an exit stop
        os.kill(child, 9)
        os.waitpid(child, 0)
    return first - lowest, window - (len(below) - len(below.lstrip(bytes([paint]))))


if __name__ == "__main__":
    unittest.main()
