"""One foreign symbol declared twice with different signatures (release 0062, issue #457).

The native Linux AArch64 emitter declined such a program.  A C import now has one symbol and one thunk for all its
declarations; system call declarations share a thunk exactly when their thunks have the same bytes, so a declaration
with the allocator contract and one without it keep their own.

The compiler under test is ``$XAXC``; without it the test is not run (the pinned seed declines these programs).
AArch64 programs run under qemu-user, an emulator, not device evidence.  C imports are compared with the reference
image; they run only where the sysroot has an AArch64 glibc."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_compiler import Operation, StoreReader, aarch64_linux_exec_target
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_linux_aarch64 import SYSROOT, compile_linux_aarch64_executable, linux_aarch64_api

import test_xax_fs_dir as fs

B8, B32, B64 = X.bits_type(8), X.bits_type(32), X.bits_type(64)
EXTENT = 4096


def redeclared(symbol, inputs, outputs, abi=None):
    """The symbol of ``symbol`` with another signature."""
    d = X.decode_foreign_function(symbol)
    return X.foreign_function_symbol(d.library, d.name, inputs, outputs, abi=abi or d.abi)


def build(arm, compute, extra=(), dynamic=False):
    """A build request whose entry maps a page, sets its first byte to "a", runs ``compute(api, block, read, write,
    memory, filesystem) -> (status, memory, filesystem)``, unmaps and exits with the low byte of ``status``."""
    api = linux_aarch64_api() if arm else linux_api()
    unmap = api.munmap_view(api.bytes_rw, EXTENT)
    graph = GraphBuilder()
    block = graph.block(api.process_effect, api.filesystem_effect, api.memory_effect)
    process, filesystem, memory = block.params
    raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, EXTENT), memory),
                                  (api.bytes_rw, api.heap_owner, api.memory_effect), entity=api.mmap_anonymous)
    pointer, view, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory),
                                     (api.bytes_rw, X.heap_view_type(EXTENT), api.memory_effect), attributes=(EXTENT, 1))
    memory = block.op1(Operation.STORE_BITS_LE, (pointer, block.const(B8, 97), memory), api.memory_effect,
                       attributes=(1, 1))
    read = block.op1(Operation.POINTER_CAST, (pointer,), api.bytes_read)
    status, memory, filesystem = compute(api, block, read, pointer, memory, filesystem)
    _done, memory = block.op(Operation.CALL_FOREIGN, (pointer, view, memory), (B64, api.memory_effect), entity=unmap)
    low = block.op1(Operation.INT_TRUNCATE, (status,), B32)
    process = block.op1(Operation.CALL_FOREIGN, (low, process), api.process_effect, entity=api.exit_group)
    block.ret(low, process, filesystem, memory)
    params = (api.process_effect, api.filesystem_effect, api.memory_effect)
    entry = graph.function(params, (B32, *params))
    by_cid = {item.cid: item for item in (
        *api.types, B8, B32, B64, X.heap_view_type(EXTENT), api.mmap_anonymous, api.exit_group, unmap, *extra,
        *graph.objects.values(), entry)}
    if arm:
        target = aarch64_linux_exec_target(dynamic=dynamic)
    else:
        target = X.x86_64_linux_dynamic_exec_target() if dynamic else X.x86_64_linux_exec_target()
    return fs.build_store(by_cid, entry, target=target, rules=False), entry, target


def writes(arm, count):
    """``count`` calls of write, 1, 2, 3, ... bytes to standard output, call ``k`` by declaration ``k % len``."""
    api = linux_aarch64_api() if arm else linux_api()
    tokens = (api.filesystem_effect, api.memory_effect)
    declarations = (
        api.write,
        redeclared(api.write, (B32, api.bytes_rw, B64, *tokens), (B64, *tokens)),
        redeclared(api.write, (B64, api.bytes_read, B64, *tokens), (B32, *tokens)),
    )

    def calls(distinct, total):
        def compute(api, block, read, write, memory, filesystem):
            status = block.const(B64, 0)
            for k in range(total):
                which = k % distinct
                result = B32 if which == 2 else B64
                done, filesystem, memory = block.op(
                    Operation.CALL_FOREIGN,
                    (block.const(B64 if which == 2 else B32, 1), write if which == 1 else read,
                     block.const(B64, k + 1), filesystem, memory),
                    (result, *tokens), entity=declarations[which])
                if result is B32:
                    done = block.op1(Operation.INT_ZERO_EXTEND, (done,), B64)
                status = block.op1(Operation.ADD_WRAP, (status, done), B64)
            return status, memory, filesystem

        return build(arm, compute, declarations[:distinct])

    return calls(*count)


def mappings(arm, order, view=False):
    """mmap by a declaration without the allocator contract ("raw": 2**62 bytes fail, the result is -ENOMEM) and by
    the one with it, in ``order``.  ``view``: the allocator one asks for 2**62 bytes too, and its null stops."""
    api = linux_aarch64_api() if arm else linux_api()
    raw = redeclared(api.mmap_anonymous, (B64, api.memory_effect), (B64, api.memory_effect))
    unmap = api.munmap_view(api.bytes_rw, EXTENT)

    def compute(api, block, read, write, memory, filesystem):
        result = None
        for which in order:
            if which == "raw":
                result, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 1 << 62), memory),
                                          (B64, api.memory_effect), entity=raw)
            else:
                pointer, owner, memory = block.op(
                    Operation.CALL_FOREIGN, (block.const(B64, 1 << 62 if view else EXTENT), memory),
                    (api.bytes_rw, api.heap_owner, api.memory_effect), entity=api.mmap_anonymous)
                pointer, held, memory = block.op(
                    Operation.HEAP_VIEW, (pointer, owner, memory),
                    (api.bytes_rw, X.heap_view_type(EXTENT), api.memory_effect), attributes=(EXTENT, 1))
                _done, memory = block.op(Operation.CALL_FOREIGN, (pointer, held, memory), (B64, api.memory_effect),
                                         entity=unmap)
        return result, memory, filesystem

    return build(arm, compute, (raw,))


def imports(second, dynamic=True, arm=True):
    """strlen of the page by two declarations: one that takes a read pointer and ``second``."""
    api = linux_aarch64_api() if arm else linux_api()
    first = X.foreign_function_symbol(b"libc.so.6", b"strlen", (api.bytes_read, api.memory_effect),
                                      (B64, api.memory_effect),
                                      abi=X.AAPCS64_LINUX_C_ABI if arm else X.SYSV_X86_64_C_ABI)
    other = second(api)

    def compute(api, block, read, write, memory, filesystem):
        total = block.const(B64, 0)
        for pointer, entity in ((read, first), (write, other), (write, other)):
            length, memory = block.op(Operation.CALL_FOREIGN, (pointer, memory), (B64, api.memory_effect), entity=entity)
            total = block.op1(Operation.ADD_WRAP, (total, length), B64)
        return total, memory, filesystem

    return build(arm, compute, (first, other), dynamic=dynamic)


def writable_strlen(api, library=b"libc.so.6", abi=X.AAPCS64_LINUX_C_ABI):
    return X.foreign_function_symbol(library, b"strlen", (api.bytes_rw, api.memory_effect), (B64, api.memory_effect),
                                     abi=abi)


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
@unittest.skipUnless(os.environ.get("XAXC"), "NOT RUN: XAXC names no compiler")
class TwoDeclarationsTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)

    def compile(self, data, name, expect=0):
        """The image the compiler builds from the request store, or its exit status is ``expect``."""
        steps = [(name + ".xax", "verify", name + ".record"), (name + ".xax", "resolve", name + ".snapshot"),
                 (name + ".snapshot", "build", name + ".bin", name + ".provenance")]
        (self.directory / (name + ".xax")).write_bytes(data)
        for source, command, *outputs in steps:
            done = subprocess.run([os.environ["XAXC"], command, source, *outputs], cwd=self.directory,
                                  capture_output=True)
            if done.returncode:
                self.assertEqual((command, done.returncode), (command, expect), done.stderr)
                return None
        self.assertEqual(expect, 0, "accepted")
        image = self.directory / (name + ".bin")
        image.chmod(0o755)
        return image

    def run_program(self, arm, data, name):
        image = self.compile(data, name)
        emulator = shutil.which("qemu-aarch64") if arm else None
        if arm and not emulator:
            self.skipTest("NOT RUN: qemu-aarch64")
        done = subprocess.run([emulator, image] if arm else [image], capture_output=True, timeout=60)
        return done.returncode, done.stdout

    def assert_reference(self, data, entry, target, name):
        reference = compile_linux_aarch64_executable(StoreReader(data), entry.cid, target.cid, frontend="python")
        self.assertEqual(self.compile(data, name).read_bytes(), reference.data)

    def test_writes_by_one_two_and_three_declarations(self):
        # (declarations, calls): one; one twice; two; two, each twice; three; three, the first ones again
        for count in ((1, 1), (1, 2), (2, 2), (2, 4), (3, 3), (3, 5)):
            status = sum(range(1, count[1] + 1))
            for arm in (True, False):
                with self.subTest(count=count, arm=arm):
                    data, entry, target = writes(arm, count)
                    name = "w%d%d%d" % (*count, arm)
                    self.assertEqual(self.run_program(arm, data, name), (status, b"".join(b"a" + bytes(k) for k in range(count[1]))))
                    if arm:
                        self.assert_reference(data, entry, target, name)

    def test_the_allocator_contract_keeps_its_own_thunk(self):
        stops = (-4, -5, 132, 133)
        for arm in (True, False):
            for order in (("raw", "alloc"), ("alloc", "raw"), ("raw", "alloc", "raw", "alloc")):
                with self.subTest(arm=arm, order=order):
                    name = "m%d%s" % (arm, "".join(word[0] for word in order))
                    self.assertEqual(self.run_program(arm, mappings(arm, order)[0], name)[0], 244)   # -ENOMEM
                    self.assertIn(self.run_program(arm, mappings(arm, order, view=True)[0], name + "v")[0], stops)

    def test_c_imports_have_one_symbol(self):
        data, entry, target = imports(writable_strlen)
        self.assert_reference(data, entry, target, "c")
        image = (self.directory / "c.bin").read_bytes()
        self.assertEqual(image.count(b"strlen\x00"), 1)
        if os.path.exists(os.path.join(SYSROOT, "lib", "libc.so.6")) and shutil.which("qemu-aarch64"):
            done = subprocess.run([shutil.which("qemu-aarch64"), "-L", SYSROOT, self.directory / "c.bin"], timeout=60)
            self.assertEqual(done.returncode, 3)
        control = imports(lambda api: writable_strlen(api, abi=X.SYSV_X86_64_C_ABI), arm=False)[0]
        self.assertEqual(self.run_program(False, control, "x")[0], 3)

    def test_what_is_still_refused(self):
        cases = {
            "one symbol from two libraries": imports(lambda api: writable_strlen(api, library=b"libz.so.1")),
            "another platform's convention": imports(lambda api: writable_strlen(api, abi=b"android-aapcs64-c")),
            "c imports in a static image": imports(writable_strlen, dynamic=False),
        }
        for number, (case, (data, _entry, _target)) in enumerate(cases.items()):
            with self.subTest(case):
                name = "r%d" % number
                (self.directory / (name + ".xax")).write_bytes(data)
                codes = []
                for command, source, output in (("resolve", ".xax", ".snapshot"), ("build", ".snapshot", ".bin")):
                    extra = [name + ".provenance"] if command == "build" else []
                    done = subprocess.run([os.environ["XAXC"], command, name + source, name + output, *extra],
                                          cwd=self.directory, capture_output=True)
                    codes.append(done.returncode)
                    if done.returncode:
                        break
                self.assertIn(codes[-1], (1, 2), codes)


if __name__ == "__main__":
    unittest.main()
