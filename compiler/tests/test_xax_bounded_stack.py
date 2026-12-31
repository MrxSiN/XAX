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
import unittest.mock
from pathlib import Path

import xax_compiler as X
from xax_build import ArtifactKind, build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy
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


def _chain(depth, live, arguments=1, divide=False, body=None):
    """``value(x)``: ``depth`` calls below it, each frame keeping ``live`` values across its call, and a leaf of
    ``arguments`` parameters; ``divide`` adds a division to the leaf, so it has a trap.  ``body`` replaces the leaf."""
    def leaf(block, params):
        total = params[0]
        for value in params[1:]:
            total = block.op1(X.Operation.ADD_WRAP, (total, value), B32)
        if divide:
            total = block.op1(X.Operation.UDIV, (total, params[0]), B32)
        return block.op1(X.Operation.ADD_WRAP, (total, block.const(B32, 1)), B32)

    function, objects = _function(arguments, body or leaf)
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
    return _snapshot(program_store(entry, target, (*objects, *graph.objects.values(), *api.types)), target, carrier)


def _snapshot(reader, target, carrier, members=(), **fields):
    """The snapshot of ``reader``'s program, its module holding the entry, ``members`` and, with ``carrier``, the
    bounded-stack member."""
    old = next(item for item in reader.objects() if item.kind == X.Kind.MODULE)
    entry = next(reader.get(cid) for cid in old.references if reader.get(cid).kind == X.Kind.FUNCTION)
    inner = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT))
    module = X.object_with_refs(X.Kind.MODULE, (entry, *members, *((CARRIER,) if carrier else ())))
    app = package(b"app", (module,), build_entries=((b"image", entry),))
    profile, policy = build_profile(), trust_policy()
    request = build_request(app, b"image", target, profile, **fields)
    everything = (*inner, *members, *((CARRIER,) if carrier else ()), module, app, target, profile, policy, request)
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
        _image, rows, _entry = self.report(_program(function, (*objects, absolute), True, carrier=False, target=X.aarch64_linux_exec_target(dynamic=True)))
        self.assertEqual(rows, [])  # an image with a loader has no AArch64 bound


def _with_tail(declaration, tail):
    """``declaration`` with ``tail`` after its identity: ``b"\\x03" + ULEB`` is a stack need (ADR-547)."""
    identity = X.Cursor(declaration.body, "declaration").byte_string()
    return X.target(identity + tail)


def _as_system_call(declaration, abi):
    """``declaration`` renamed to system call 39 of ``linux`` under ``abi``, without contracts."""
    identity = X.Cursor(declaration.body, "declaration").byte_string()
    cursor = X.Cursor(identity[19:], "identity")
    old = [cursor.byte_string() for _ in range(3)]
    rest = identity[19 + sum(len(X.uleb(len(item))) + len(item) for item in old):]
    names = b"".join(X.uleb(len(item)) + item for item in (abi, b"linux", b"39"))
    return X.target(identity[:19] + names + rest)


def _need(bytes_):
    return b"\x03" + X.uleb(bytes_)


def _reads_past(tail):
    """An export names its function by CID, so a declaration's ``tail`` must be there before the export: the reference,
    which does not read it, is told to skip it while it builds."""
    real = X.decode_foreign_function

    def lenient(item):
        identity = X.Cursor(item.body, "declaration").byte_string()
        return real(X.target(identity[:-len(tail)]) if tail and identity.endswith(tail) else item)

    return unittest.mock.patch.object(X, "decode_foreign_function", lenient)


def _labs():
    """``value(x)``: ``labs(-x)`` through a C import, and the import's declaration."""
    from xax_linux import c_function

    b64 = X.bits_type(64)
    declaration = c_function(b"libc.so.6", b"labs", (b64,), (b64,))

    def body(block, params):
        wide = block.op1(X.Operation.INT_ZERO_EXTEND, (params[0],), b64)
        negated = block.op1(X.Operation.SUB_WRAP, (block.const(b64, 0), wide), b64)
        value = block.op1(X.Operation.CALL_FOREIGN, (negated,), b64, entity=declaration)
        return block.op1(X.Operation.INT_TRUNCATE, (value,), B32)

    function, objects = _function(1, body)
    return function, (*objects, b64, declaration), declaration


@unittest.skipUnless(LINUX_X86_64, "NOT RUN: Linux x86-64 seed")
def _dll(tail, export=b"value"):
    """``(snapshot, declaration)`` of a DLL whose export ``export`` calls a ``kernel32`` import, ``tail`` on the
    declaration from the start: replacing it later would change the CID of the exported function."""
    from xax_platform import win32_kernel32_api

    abi = X.decode_foreign_function(win32_kernel32_api().exit_process).abi
    with _reads_past(tail):
        declaration = X.foreign_function_symbol(b"kernel32.dll", b"GetCurrentProcessId", (), (B32,), abi=abi)
        if tail:
            declaration = _with_tail(declaration, tail)
        function, objects = _function(1, _foreign_leaf(declaration))
        target = X.x86_64_windows_pe_target()
        reader = program_store(function, target, (*objects, declaration, B32))
        return _snapshot(reader, target, False, (X.windows_export_symbol(function, export),),
                         requested_artifacts=(ArtifactKind.WINDOWS_DLL,)), declaration


class ForeignStackNeedTests(unittest.TestCase):
    """The stack need of a foreign declaration (ADR-547): the bounded-stack profile rejects a call without one."""

    setUp, xaxc, record = BoundedStackTests.setUp, BoundedStackTests.xaxc, BoundedStackTests.record

    def run_all(self, data):
        """``(verify, build)`` exit statuses; the records of the rejected ones."""
        snapshot, out, image, provenance = (self.directory / name for name in ("snapshot.xax", "out", "image", "provenance"))
        snapshot.write_bytes(data)
        results = []
        for arguments in (("verify", snapshot, out), ("build", snapshot, image, provenance)):
            status = self.xaxc(*arguments)
            text = b""
            if status == 1:
                path = out
                if arguments[0] != "verify":
                    path = self.directory / "record.txt"
                    self.xaxc("edit", snapshot, arguments[2], path)
                text = path.read_bytes()
            results.append((status, text))
        return results, image

    def program(self, tail, carrier=True, extra=(), build=None):
        """The snapshot of ``_labs`` with ``tail`` after the declaration of ``labs``, and ``extra`` declarations that
        nothing calls added to the module.  The reference builds the plain program; the native batch sets the bytes the
        reference does not read."""
        # the carrier goes in by the batch too: ``edit`` refuses a store that already breaks the rule
        if build is None:
            function, objects, declaration = _labs()
            reader = _program(function, objects, False, carrier=False, target=X.x86_64_linux_dynamic_exec_target())
        else:
            reader, declaration = build()
        plain, edited, listing = (self.directory / name for name in ("plain.xax", "edited.xax", "listing.txt"))
        plain.write_bytes(reader.data)
        (self.directory / "empty").write_bytes(b"")
        self.assertEqual(self.xaxc("edit", plain, self.directory / "empty", listing), 0)
        lines = listing.read_text().split("\n")[:2]
        lines[1] = lines[1].split()[0]  # a batch names a function, then its definitions
        if carrier:
            lines += ["define @c", f"object 6 0x{CARRIER.body.hex()}", "end", "member @c"]
        for index, item in enumerate(extra):
            lines += [f"define @e{index}", f"object 6 0x{item.body.hex()}", "end", f"member @e{index}"]
        if tail:
            lines += ["define @d", f"object 6 0x{_with_tail(declaration, tail).body.hex()}", "end",
                      f"replace {declaration.cid.hex()} @d"]
        if len(lines) == 2:
            return reader.data
        batch = self.directory / "tail.batch"
        batch.write_text("\n".join(lines) + "\n")
        status = self.xaxc("edit", plain, batch, edited)
        self.assertEqual(status, 0, edited.read_bytes() if edited.exists() else b"")
        return edited.read_bytes()

    def need_rule(self):
        if not os.environ.get("XAXC") and _pinned_release() < FIRST_RELEASE:
            self.skipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with ADR-547")

    def test_a_declared_need_builds_and_runs(self):
        self.need_rule()
        for tail, carrier in ((_need(64), True), (_need(0), True), (_need(2**32 - 1), True), (_need(64), False), (b"", False)):
            with self.subTest(tail=tail.hex(), carrier=carrier):
                results, image = self.run_all(self.program(tail, carrier))
                self.assertEqual([status for status, _ in results], [0, 0], results)
                image.chmod(0o755)
                self.assertEqual(subprocess.run([str(image)], timeout=60).returncode, 5)

    def test_a_call_without_a_need_is_rejected(self):
        self.need_rule()
        results, _image = self.run_all(self.program(b""))
        for status, text in results:
            self.assertEqual(status, 1)
            self.assertIn(b"XAX.BOUNDS.STACK", text)
            self.assertIn(b"STACK-BOUND-FOREIGN", text)
        snapshot = self.directory / "snapshot.xax"  # written by run_all
        self.assertEqual(self.xaxc("resolve", snapshot, self.directory / "resolved.xax"), 1)

    def test_a_byte_after_the_identity_states_no_need(self):
        self.need_rule()
        b64 = X.bits_type(64)
        declaration = X.foreign_function_symbol(b"libc.so.6", b"llabs", (b64,), (b64,), abi=X.SYSV_X86_64_C_ABI)
        # after the identity, not in it: nothing calls the declaration, so only the store check reads it
        outside = X.SemanticObject.create(X.Kind.TARGET, declaration.body + _need(64))
        results, _image = self.run_all(self.program(_need(64), extra=(outside,)))
        self.assertEqual([status for status, _ in results], [1, 1], results)
        self.assertIn(b"STACK-BOUND-FOREIGN", results[0][1])

    def test_every_declaration_of_the_store_needs_one(self):
        self.need_rule()
        b64 = X.bits_type(64)
        allocator = X.foreign_function_symbol(
            b"libc.so.6", b"malloc", (b64,), (b64, b64), abi=X.SYSV_X86_64_C_ABI,
            allocator=X.ForeignAllocatorContract((0,), 0, 1, 16, False))
        release = X.foreign_function_symbol(
            b"libc.so.6", b"free", (b64, b64), (), abi=X.SYSV_X86_64_C_ABI, deallocator=X.ForeignDeallocatorContract(0, 1))
        # an identity whose own length takes three bytes is still read
        long = X.foreign_function_symbol(b"libc.so.6", b"x" * 20000, (b64,), (b64,), abi=X.SYSV_X86_64_C_ABI)
        for declaration in (allocator, release, long):
            results, _image = self.run_all(self.program(_need(64), extra=(_with_tail(declaration, _need(200)),)))
            self.assertEqual([status for status, _ in results], [0, 0], results)
            results, _image = self.run_all(self.program(_need(64), extra=(declaration,)))
            self.assertEqual([status for status, _ in results], [1, 1], results)
            self.assertIn(b"STACK-BOUND-FOREIGN", results[0][1])

    def test_malformed_identity_tails_are_rejected(self):
        for tail in (b"\x03", b"\x03\x80", b"\x03\x80\x00", b"\x03\x10\x00", _need(2**32), b"\x07\x10",
                     b"\x04\x10",  # a tag no rule reads yet
                     b"\x00\x10", b"\x83\x00\x10",  # tag 0, and tag 3 not in its shortest form
                     b"\x03\x10\x03\x10",  # repeated
                     b"\x03\x10\x02\x00\x00"):  # out of order: a deallocator contract after the stack need
            for carrier in (True, False):
                with self.subTest(tail=tail.hex(), carrier=carrier):
                    results, _image = self.run_all(self.program(tail, carrier))
                    # the decoder declines a tail it does not read; under the profile a declaration whose first tag is
                    # another one has no stack need, which the store check rejects first
                    self.assertEqual({status for status, _ in results}, {1} if carrier and tail[0] in (4, 7) else {2}, results)

    def other_targets(self):
        """``(name, builder)`` of one program with a foreign call per other image kind: executables of PE and AArch64
        with a loader, and an Android shared object."""
        def pe():
            from xax_platform import win32_kernel32_api

            api = win32_kernel32_api()
            graph = GraphBuilder()
            block = graph.block(api.process_effect)
            status = block.const(api.b32, 5)
            effect = block.op1(X.Operation.CALL_FOREIGN, (status, block.params[0]), api.process_effect, entity=api.exit_process)
            block.ret(status, effect)
            entry = graph.function((api.process_effect,), (api.b32, api.process_effect))
            target = X.x86_64_windows_pe_target()
            reader = program_store(entry, target, (*api.types, *api.symbols, *graph.objects.values()))
            return _snapshot(reader, target, False), api.exit_process

        def arm64():
            from xax_linux_aarch64 import c_function

            absolute = c_function(b"libc.so.6", b"abs", (B32,), (B32,))
            function, objects = _function(1, lambda block, params: block.op1(X.Operation.CALL_FOREIGN, (params[0],), B32, entity=absolute))
            return _program(function, (*objects, absolute), True, carrier=False, target=X.aarch64_linux_exec_target(dynamic=True)), absolute

        def wasi():
            from xax_platform import wasi_preview1_api

            api = wasi_preview1_api()
            graph = GraphBuilder()
            block = graph.block(api.process_effect)
            status = block.const(api.b32, 5)
            effect = block.op1(X.Operation.CALL_FOREIGN, (status, block.params[0]), api.process_effect, entity=api.proc_exit)
            block.ret(effect)
            entry = graph.function((api.process_effect,), (api.process_effect,))
            target = X.wasm32_wasi_target()
            reader = program_store(entry, target, (api.b32, api.process_effect, api.proc_exit, *graph.objects.values()))
            return _snapshot(reader, target, False), api.proc_exit

        return (("pe", pe), ("aarch64", arm64), ("wasi", wasi))

    def test_other_image_kinds(self):
        self.need_rule()
        for name, build in self.other_targets():
            with self.subTest(target=name):
                results, image = self.run_all(self.program(_need(4096), build=build))
                self.assertEqual([status for status, _ in results], [0, 0], results)
                if os.environ.get("XAX_KEEP_IMAGES"):
                    shutil.copy(image, os.path.join(os.environ["XAX_KEEP_IMAGES"], name))
                results, _image = self.run_all(self.program(b"", build=build))
                self.assertEqual([status for status, _ in results], [1, 1], results)
                self.assertIn(b"STACK-BOUND-FOREIGN", results[0][1])

    def _android(self, tail):
        """``getpid`` behind a JNI export, ``tail`` on the declaration from the start."""
        with _reads_past(tail):
            declaration = X.foreign_function_symbol(b"libc.so", b"getpid", (), (B32,))
            if tail:
                declaration = _with_tail(declaration, tail)
            function, objects = _function(1, lambda block, params: block.op1(X.Operation.CALL_FOREIGN, (), B32, entity=declaration))
            export = X.android_export_symbol(function, b"value")
            target = X.android_arm64_shared_general_target()
            reader = program_store(function, target, (*objects, declaration, B32))
            return _snapshot(reader, target, False, (export,)), declaration

    def test_an_android_shared_object(self):
        self.need_rule()
        for tail, status in ((_need(4096), 0), (b"", 1)):
            with self.subTest(tail=tail.hex()):
                results, image = self.run_all(self.program(b"", build=lambda: self._android(tail)))
                self.assertEqual([code for code, _ in results], [status, status], results)
                if status:
                    self.assertIn(b"STACK-BOUND-FOREIGN", results[0][1])
                elif os.environ.get("XAX_KEEP_IMAGES"):
                    shutil.copy(image, os.path.join(os.environ["XAX_KEEP_IMAGES"], "android"))

    def test_a_windows_dll(self):
        self.need_rule()
        for tail, status in ((_need(4096), 0), (b"", 1)):
            with self.subTest(tail=tail.hex()):
                results, _image = self.run_all(self.program(b"", build=lambda: _dll(tail)))
                self.assertEqual([code for code, _ in results], [status, status], results)
                if status:
                    self.assertIn(b"STACK-BOUND-FOREIGN", results[0][1])

    def test_a_long_declaration_needs_one(self):
        """A body over 127 bytes has a two-byte length; the rule reads it the same."""
        self.need_rule()
        from xax_linux import c_function

        def build():
            declaration = c_function(b"libc.so.6", b"a" * 200, (B32,), (B32,))
            function, objects = _function(1, lambda block, params: block.op1(X.Operation.CALL_FOREIGN, (params[0],), B32, entity=declaration))
            reader = _program(function, (*objects, declaration), False, carrier=False, target=X.x86_64_linux_dynamic_exec_target())
            return reader, declaration

        for tail, status in ((_need(4096), 0), (b"", 1)):
            with self.subTest(tail=tail.hex()):
                results, _image = self.run_all(self.program(tail, build=build))
                self.assertEqual([code for code, _ in results], [status, status], results)

    def test_an_aarch64_image_entered_or_importing_has_no_bound(self):
        """AArch64 counts no import: an executable with a loader and a shared object have no rows, need stated or not."""
        self.need_rule()
        arm64 = dict(self.other_targets())["aarch64"]
        for name, tail, build in (("executable", _need(4096), arm64),
                                  ("shared object", b"", lambda: self._android(_need(4096)))):
            with self.subTest(image=name):
                _image, rows, _sites = ImportStackBoundTests.measure(self, self.program(tail, build=build))
                self.assertEqual(rows, [])

    def test_an_exempt_abi_builds_only_where_it_is_expanded(self):
        """An exempt ABI needs no stack need because its call is expanded in place.  No other target builds it, so it
        never names an import."""
        self.need_rule()
        others = dict(self.other_targets())
        others["android"] = lambda: self._android(b"")
        expands = {b"linux-x86_64-syscall-v1": (), b"linux-x86_64-startup-v1": (),
                   b"linux-aarch64-syscall-v1": ("aarch64",)}
        for abi, expanding in expands.items():
            for name, build in (*others.items(), ("elf", None)):
                if name in expanding or (name == "elf" and abi == b"linux-x86_64-syscall-v1"):
                    continue
                with self.subTest(abi=abi, target=name), unittest.mock.patch(
                        f"{__name__}._with_tail", lambda declaration, _tail: _as_system_call(declaration, abi)):
                    results, _image = self.run_all(self.program(b"rename", build=build))
                    self.assertNotEqual(results[1][0], 0, results)

    def test_a_system_call_needs_none_and_may_state_one(self):
        self.need_rule()
        for arm64 in (False, True):
            def build(arm64=arm64):
                reader = _program(*_function(1, lambda block, params: params[0]), arm64, carrier=False)
                return reader, _api(arm64)[0].exit_group

            for tail in (b"", _need(64)):
                with self.subTest(arm64=arm64, tail=tail.hex()):
                    results, image = self.run_all(self.program(tail, build=build))
                    self.assertEqual([status for status, _ in results], [0, 0], results)
                    if not arm64:
                        image.chmod(0o755)
                        self.assertEqual(subprocess.run([str(image)], timeout=60).returncode, 5)


def _foreign_leaf(*declarations):
    """A leaf that adds its parameters and calls each of ``declarations`` in turn: a ``(bits32) -> bits32`` C function
    or a ``() -> bits32`` one."""
    def body(block, params):
        total = params[0]
        for value in params[1:]:
            total = block.op1(X.Operation.ADD_WRAP, (total, value), B32)
        for declaration in declarations:
            inputs = len(X.decode_foreign_function(declaration).inputs)
            value = block.op1(X.Operation.CALL_FOREIGN, tuple(params[:inputs]), B32, entity=declaration)
            total = block.op1(X.Operation.ADD_WRAP, (total, value), B32)
        return total

    return body


def _imports():
    from xax_linux import c_function

    return {"abs": c_function(b"libc.so.6", b"abs", (B32,), (B32,)),
            "rand": c_function(b"libc.so.6", b"rand", (), (B32,))}


@unittest.skipUnless(LINUX_X86_64, "NOT RUN: Linux x86-64 seed")
class ImportStackBoundTests(unittest.TestCase):
    """The size report's x86-64 bound counts the stated need of each import (ADR-547), where the profile closes the
    program: the bounded-stack member is held and foreign code holds no XAX code address (no export)."""

    setUp = BoundedStackTests.setUp
    xaxc = BoundedStackTests.xaxc

    def need_report(self):
        if not os.environ.get("XAXC") and _pinned_release() < FIRST_RELEASE:
            self.skipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with ADR-547")

    def with_needs(self, reader, declarations, needs, carrier=False):
        """``reader``'s snapshot with ``needs[k]`` (or none) stated by ``declarations[k]``.  ``carrier`` adds the
        bounded-stack member in the same batch: ``edit`` refuses a store that already breaks the rule."""
        stated = [(declaration, need) for declaration, need in zip(declarations, needs) if need is not None]
        if not stated and not carrier:
            return reader.data
        plain, edited, listing = (self.directory / name for name in ("plain.xax", "edited.xax", "listing.txt"))
        plain.write_bytes(reader.data)
        (self.directory / "empty").write_bytes(b"")
        self.assertEqual(self.xaxc("edit", plain, self.directory / "empty", listing), 0)
        lines = [listing.read_text().split("\n")[0]]  # the root line
        lines.append(listing.read_text().split("\n")[1].split()[0])
        if carrier:
            lines += ["define @c", f"object 6 0x{CARRIER.body.hex()}", "end", "member @c"]
        for index, (declaration, need) in enumerate(stated):
            lines += [f"define @d{index}", f"object 6 0x{_with_tail(declaration, _need(need)).body.hex()}", "end",
                      f"replace {declaration.cid.hex()} @d{index}"]
        batch = self.directory / "needs.batch"
        batch.write_text("\n".join(lines) + "\n")
        self.assertEqual(self.xaxc("edit", plain, batch, edited), 0, edited.read_bytes() if edited.exists() else b"")
        return edited.read_bytes()

    def measure(self, data):
        """``build-report``: ``(image path, function rows, the report's import sites)``."""
        snapshot, image, provenance, report = (self.directory / name for name in ("snapshot.xax", "image", "provenance", "report"))
        snapshot.write_bytes(data)
        self.assertEqual(self.xaxc("build-report", snapshot, image, provenance, report), 0)
        image.chmod(0o755)
        raw = report.read_bytes()
        words = [int.from_bytes(raw[k:k + 8], "little") for k in range(0, len(raw), 8)]
        at = 3 + 2 * words[2]
        rows = [words[at + 1 + ROW * k:at + 1 + ROW * (k + 1)] for k in range(words[at])]
        at += 1 + ROW * len(rows)
        return image, rows, [words[at + 1 + 5 * k:at + 6 + 5 * k] for k in range(words[at])]

    def program(self, names, needs, depth=0, live=0, carrier=True, arguments=1):
        """A dynamic x86-64 program: ``depth`` XAX calls above a leaf that calls the imports ``names``."""
        declarations = [_imports()[name] for name in names]
        function, objects = _chain(depth, live, arguments, body=_foreign_leaf(*declarations))
        reader = _program(function, (*objects, *declarations), False, carrier=False,
                          target=X.x86_64_linux_dynamic_exec_target())
        return self.with_needs(reader, declarations, needs, carrier)

    def entry(self, data):
        """``(image, rows, the entry's row, its address)`` of an ELF build."""
        image, rows, sites = self.measure(data)
        address = int.from_bytes(image.read_bytes()[24:32], "little")
        entry = next(row for row in rows if row[4] == address - 0x400000)
        self.assertTrue(sites)
        return image, rows, entry, address

    def test_a_need_adds_to_the_frames_up_to_the_call(self):
        self.need_report()
        for depth, live in ((0, 0), (4, 12)):
            with self.subTest(depth=depth):
                bound = {need: self.entry(self.program(("abs",), (need,), depth, live))[2] for need in (0, 4096, 2**32 - 1)}
                self.assertEqual([row[9] for row in bound.values()], [1, 1, 1], bound)
                self.assertEqual(bound[4096][10] - bound[0][10], 4096)
                self.assertEqual(bound[2**32 - 1][10] - bound[0][10], 2**32 - 1)  # exact: no wrap at 32 bits
                _image, rows, entry, _address = self.entry(self.program(("abs",), (None,), depth, live, carrier=False))
                self.assertEqual((entry[9], entry[10]), (4, 0))
                self.assertEqual(rows[entry[11]][9:11], [4, 0])

    def test_the_largest_need_counts_and_one_missing_need_is_unknown(self):
        self.need_report()
        names = ("abs", "rand")
        base = self.entry(self.program(names, (0, 0), 2, 2))[2][10]
        self.assertEqual(self.entry(self.program(names, (100, 300), 2, 2))[2][10], base + 300)
        self.assertEqual(self.entry(self.program(names, (300, 100), 2, 2))[2][10], base + 300)
        for needs in ((300, None), (None, 300)):
            self.assertEqual(self.entry(self.program(names, needs, 2, 2, carrier=False))[2][9:11], [4, 0])

    def test_without_the_profile_a_need_is_not_counted(self):
        """Outside the profile foreign code may hold a ``function.address``, so the import stays unknown."""
        self.need_report()
        entry = self.entry(self.program(("abs",), (4096,), 2, 2, carrier=False))[2]
        self.assertEqual(entry[9:11], [4, 0])

    def test_the_bound_covers_the_measured_stack(self):
        """Each import's own stack use is measured by single-stepping.  Stated as the need, the entry's bound is the
        stack the run used (plus the return address that ADR-462 counts for a process entry)."""
        self.need_report()
        cases = {"leaf import": (("abs",), 0, 0), "chain": (("abs",), 4, 12), "deeper import": (("rand",), 3, 6),
                 "stack arguments": (("abs",), 2, 3, 8), "two imports": (("abs", "rand"), 3, 40)}
        for name, (names, depth, live, *arguments) in cases.items():
            with self.subTest(case=name):
                image, _rows, entry, address = self.entry(self.program(names, [4096] * len(names), depth, live,
                                                                  arguments=(arguments or [1])[0]))
                span = (0x400000, 0x400000 + image.stat().st_size + 0x10000)
                used, written, foreign = _trace(str(image), address, span)
                self.assertGreaterEqual(foreign, 8)
                self.assertLessEqual(max(used, written), entry[10] - 8)
                print(f"\n  {name}: used {used}, imports {foreign}, bound {entry[10] - 8} at a 4096-byte need")
                if len(names) == 1:
                    exact = self.entry(self.program(names, (foreign,), depth, live, arguments=(arguments or [1])[0]))
                    self.assertEqual(max(_trace(str(exact[0]), exact[3], span)[:2]), exact[2][10] - 8)

    def test_a_windows_executable_counts_the_need_and_a_dll_does_not(self):
        """A DLL's export can be called back by its own import, so under the profile its imports stay unknown."""
        self.need_report()
        from xax_platform import win32_kernel32_api

        api = win32_kernel32_api()
        abi = X.decode_foreign_function(api.exit_process).abi
        identity = X.foreign_function_symbol(b"kernel32.dll", b"GetCurrentProcessId", (), (B32,), abi=abi)
        function, objects = _function(1, _foreign_leaf(identity))
        target = X.x86_64_windows_pe_target()

        def executable(callee=function, declaration=identity, more=objects, members=()):
            graph = GraphBuilder()
            block = graph.block(api.process_effect)
            value = block.op1(X.Operation.CALL_DIRECT, (block.const(api.b32, 5),), api.b32, entity=callee)
            effect = block.op1(X.Operation.CALL_FOREIGN, (value, block.params[0]), api.process_effect, entity=api.exit_process)
            block.ret(value, effect)
            entry = graph.function((api.process_effect,), (api.b32, api.process_effect))
            reader = program_store(entry, target, (*api.types, *api.symbols, *more, declaration, *graph.objects.values()))
            return _snapshot(reader, target, False, members), (declaration, api.exit_process)

        largest = {}
        for need in (0, 4096):
            reader, declarations = executable()
            data = self.with_needs(reader, declarations, [need] * len(declarations), carrier=True)
            _image, rows, sites = self.measure(data)
            self.assertTrue(sites)
            self.assertEqual({row[9] for row in rows}, {1}, rows)
            largest[need] = max(row[10] for row in rows)
        self.assertEqual(largest[4096] - largest[0], 4096)

        tail = _need(4096)
        for export in (b"value", b"v" * 200):  # the long name makes the carrier's lengths two ULEB bytes
            with self.subTest(export=len(export)):
                library, _declared = _dll(tail, export)
                _image, rows, sites = self.measure(self.with_needs(library, (), (), carrier=True))
                self.assertTrue(sites)
                self.assertEqual({(row[9], row[10]) for row in rows}, {(4, 0)}, rows)

        # an export member opens the program in an executable too, where the image does not export it
        with _reads_past(tail):
            declared = _with_tail(identity, tail)
            exported, more = _function(1, _foreign_leaf(declared))
            member = X.windows_export_symbol(exported, b"value")
            reader, declarations = executable(exported, declared, more, (member,))
        data = self.with_needs(reader, (declarations[1],), (4096,), carrier=True)
        _image, rows, sites = self.measure(data)
        self.assertTrue(sites)
        self.assertIn(4, {row[9] for row in rows}, rows)


def _qemu_stack(image, log):
    """The most stack below the first stack pointer in a run under qemu, one instruction per translation block."""
    subprocess.run([QEMU, "-one-insn-per-tb", "-d", "cpu,nochain", "-D", str(log), str(image)], timeout=600)
    values = [int(value, 16) for value in re.findall(r" SP=([0-9a-f]+)", log.read_text())]
    return values[0] - min(values)


def _trace(image, entry=None, outside=None):
    """Single-step ``image`` on x86-64 Linux: ``(most stack below the first stack pointer, lowest byte written below
    it)``, the second as a depth, over a window of 65,536 bytes.  A run ends at its exit or its trap.

    ``entry`` runs an image with a loader up to that address first.  With ``outside``, the image's address range,
    a third value: the most bytes that code outside it used below the stack pointer of the image's last instruction
    before it, the pushed return address and the written red zone included."""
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
        memory = os.open(f"/proc/{child}/mem", os.O_RDWR)
        try:
            if entry is not None:  # a breakpoint at the entry: the loader's own stack is not the program's
                original = os.pread(memory, 1, entry)
                os.pwrite(memory, b"\xcc", entry)
                ptrace(7)  # CONT
                os.waitpid(child, 0)
                ptrace(12, registers)
                registers[16] -= 1  # rip
                ptrace(13, registers)
                os.pwrite(memory, original, entry)
            ptrace(12, registers)
            first = lowest = inside = registers[19]  # rsp
            calls = []  # per stretch of outside code: the image's stack pointer before it and the lowest one in it
            os.pwrite(memory, bytes([paint]) * window, first - window)
            while True:
                ptrace(9)  # SINGLESTEP
                _pid, status = os.waitpid(child, 0)
                if status >> 16 == 6 or os.WIFSTOPPED(status) and os.WSTOPSIG(status) == 4:  # exit, or a trap
                    break
                if not os.WIFSTOPPED(status) or os.WSTOPSIG(status) != 5:
                    raise AssertionError(f"the run ended with wait status {status:#x}")
                ptrace(12, registers)
                lowest = min(lowest, registers[19])
                if outside is not None:
                    if outside[0] <= registers[16] < outside[1]:
                        inside = registers[19]
                    else:
                        if not calls or calls[-1][0] != inside:
                            calls.append([inside, inside])
                        calls[-1][1] = min(calls[-1][1], registers[19])
            below = os.pread(memory, window, first - window)
        finally:
            os.close(memory)
    finally:
        libc.ptrace(17, child, None, None)  # DETACH: SIGKILL alone does not leave an exit stop
        os.kill(child, 9)
        os.waitpid(child, 0)
    written = window - (len(below) - len(below.lstrip(bytes([paint]))))
    if outside is None:
        return first - lowest, written
    used = max((top - low for top, low in calls), default=0)
    if written > first - lowest:  # written below every stack pointer of the run: the deepest call's red zone
        used = max(used, written - max((first - top for top, _low in calls), default=0))
    return first - lowest, written, used


if __name__ == "__main__":
    unittest.main()
