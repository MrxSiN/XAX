"""ADR-535 (issue #457): ``build`` refuses what the profile's ``import:`` grants do not cover.

A profile grant ``write_artifact("import:<class>")`` turns the rule on for the artifact.  Every foreign-function
declaration of the snapshot (system calls, startup reads, host operations, C, Win32 and COM imports) then needs its
classes granted, or ``build`` rejects with ``CAP-IMPORT``; a request with no such grant builds as before.  Each case is
a request store that ``resolve`` and ``build`` of the compiler under test take (``XAXC``, else the pinned seed); the
accepted Linux x86-64 executables are run.
"""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_build import BuildCapability, BuildCapabilityKind, CapabilityGrant, build_profile, build_request, package
from xax_compiler import (
    EffectDomain, ForeignAllocatorContract, ForeignDeallocatorContract, Kind, Operation, Permission, bits_type, effect_type, foreign_function_symbol,
    heap_view_type, pointer_type, x86_64_linux_exec_target,
)
from xax_graph_builder import GraphBuilder
from xax_linux import encode_syscall_name, linux_api
from xax_linux_aarch64 import linux_aarch64_api
from xax_platform import win32_kernel32_api
from xax_selfhost_diagnostics import decode_record
from xax_selfhost_seed import SEED_PATH

LINUX_X86_64 = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
B8, B32, B64 = bits_type(8), bits_type(32), bits_type(64)
EFFECTS = ("process", "filesystem", "network", "memory")
PROCESS = effect_type(EffectDomain.SYSCALL, 0)
FILESYSTEM = effect_type(EffectDomain.FILESYSTEM, 0)
NETWORK = effect_type(EffectDomain.NETWORK, 0)
BASE = ("process", "memory-map")


def syscall(number, inputs, outputs, *arguments, **contracts):
    return foreign_function_symbol(b"linux", encode_syscall_name(number, arguments or None), inputs, outputs,
                                   abi=b"linux-x86_64-syscall-v1", **contracts)


def program(body, extra=()):
    """``body(block, effects, api)`` returns the exit status; the entry then calls ``exit_group`` with it."""
    api = linux_api()
    effects = (PROCESS, FILESYSTEM, NETWORK, api.memory_effect)
    graph = GraphBuilder()
    graph.track(*api.types, B8, B32, B64, *effects, *extra)
    block = graph.block(*effects)
    state = dict(zip(EFFECTS, block.params))
    status = body(graph, block, state, api)
    state["process"] = block.op1(Operation.CALL_FOREIGN, (status, state["process"]), PROCESS, entity=api.exit_group)
    block.ret(status, *state.values())
    return graph.function(effects, (B32, *effects)), tuple(graph.objects.values())


def low(block, value):
    return block.op1(Operation.INT_TRUNCATE, (value,), B32)


def opens_dev_null(graph, block, state, api):
    """``openat(AT_FDCWD, "/dev/null", O_RDONLY)``: the status is the descriptor, 3."""
    rw = pointer_type(B8, Permission.READ_WRITE, 1, space=2)
    view_type = heap_view_type(4096)
    graph.track(rw, view_type)
    openat = syscall(257, (B32, rw, B32, B32, FILESYSTEM, api.memory_effect), (B64, FILESYSTEM, api.memory_effect))
    raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 4096), state["memory"]),
                                  (api.bytes_rw, api.heap_owner, api.memory_effect), entity=api.mmap_anonymous)
    view, token, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (rw, view_type, api.memory_effect), attributes=(4096, 1))
    for offset, word in ((0, b"/dev/nul"), (8, b"l\0\0\0\0\0\0\0")):
        memory = block.op1(Operation.CHECKED_STORE_BITS_LE, (view, block.const(B32, offset), block.const(B64, int.from_bytes(word, "little")), memory),
                           api.memory_effect, attributes=(8, 1))
    fd, state["filesystem"], memory = block.op(Operation.CALL_FOREIGN, (block.const(B32, 0xFFFFFF9C), view, block.const(B32, 0), block.const(B32, 0),
                                                                        state["filesystem"], memory), (B64, FILESYSTEM, api.memory_effect), entity=openat)
    state["memory"] = block.op(Operation.CALL_FOREIGN, (view, token, memory), (B64, api.memory_effect), entity=api.munmap_view(rw, 4096))[1]
    return low(block, fd)


def makes_socket(effect="network"):
    """``socket(AF_INET, SOCK_STREAM, 0)``, declared with ``effect``'s token: the status is the descriptor, 3."""
    token = {"network": NETWORK, "filesystem": FILESYSTEM}[effect]

    def body(graph, block, state, api):
        socket = syscall(41, (B32, B32, B32, token), (B64, token))
        fd, state[effect] = block.op(Operation.CALL_FOREIGN, (block.const(B32, 2), block.const(B32, 1), block.const(B32, 0), state[effect]),
                                     (B64, token), entity=socket)
        return low(block, fd)

    return body


def asks_uid(graph, block, state, api):
    """``getuid``, a number the table does not list."""
    value, state["process"] = block.op(Operation.CALL_FOREIGN, (state["process"],), (B64, PROCESS), entity=syscall(102, (PROCESS,), (B64, PROCESS)))
    return block.const(B32, 5)


def only_exits(graph, block, state, api):
    return block.const(B32, 7)


def grants(*classes):
    return tuple(BuildCapability(BuildCapabilityKind.WRITE_ARTIFACT, b"import:" + name.encode()) for name in classes)


def request_store(entry, objects, target, capabilities, extra=()):
    module = X.object_with_refs(Kind.MODULE, (entry, *extra))
    app = package(b"app", (module,), build_entries=((b"image", entry),), capabilities=capabilities)
    profile = build_profile(grants=tuple(CapabilityGrant(b"app", item) for item in capabilities))
    request = build_request(app, b"image", target, profile)
    by_cid = {item.cid: item for item in (*objects, entry, *extra, module, app, target, profile, request)}
    reached, pending = {}, [request.cid]
    while pending:
        cid = pending.pop()
        if cid not in reached:
            reached[cid] = by_cid[cid]
            pending.extend(by_cid[cid].references)
    return X.StoreReader.from_objects(request.cid, reached.values())


@unittest.skipUnless(LINUX_X86_64, "UNAVAILABLE: the compiler runs on Linux x86-64 only")
class CapabilityTests(unittest.TestCase):
    compiler = os.environ.get("XAXC", str(SEED_PATH))

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.temporary.name)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def build(self, store):
        """``(status, artifact or record bytes)`` of ``resolve`` then ``build``."""
        request, snapshot, artifact, provenance = (self.directory / name for name in ("request.xax", "snapshot.xax", "artifact", "provenance"))
        request.write_bytes(store.data)
        artifact.unlink(missing_ok=True)
        self.assertEqual(subprocess.run([self.compiler, "resolve", request, snapshot]).returncode, 0)
        status = subprocess.run([self.compiler, "build", snapshot, artifact, provenance]).returncode
        return status, artifact.read_bytes() if artifact.exists() else b""

    def accepted(self, body, classes, exit_status=None, target=None, extra=(), parts=None):
        entry, objects = parts or program(body)
        status, artifact = self.build(request_store(entry, objects, target or x86_64_linux_exec_target(), grants(*classes), extra))
        self.assertEqual(status, 0, self.record(artifact) if status == 1 else status)
        if exit_status is not None:
            path = self.directory / "image"
            path.write_bytes(artifact)
            path.chmod(0o755)
            self.assertEqual(subprocess.run([path]).returncode, exit_status)
        return artifact

    def rejected(self, body, classes, rule, missing, subject=None, target=None, extra=(), parts=None):
        entry, objects = parts or program(body)
        status, data = self.build(request_store(entry, objects, target or x86_64_linux_exec_target(), grants(*classes), extra))
        self.assertEqual(status, 1)
        found = self.record(data)
        self.assertEqual((found.code, found.rule, found.expected), ("XAX.BUILD.CAPABILITY", rule, missing), found)
        if subject is not None:
            self.assertEqual(found.actual, subject)
        return found

    @staticmethod
    def record(data):
        return decode_record([int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)])

    def test_without_an_import_grant_nothing_changes(self):
        plain = self.accepted(makes_socket(), (), 3)
        entry, objects = program(makes_socket())
        other = (BuildCapability(BuildCapabilityKind.WRITE_ARTIFACT, b"releases/"),)
        status, artifact = self.build(request_store(entry, objects, x86_64_linux_exec_target(), other))
        self.assertEqual((status, artifact), (0, plain))
        self.assertEqual(self.accepted(makes_socket(), ("process", "network")), plain)  # the grant adds no byte

    def test_filesystem(self):
        self.accepted(opens_dev_null, (*BASE, "filesystem"), 3)
        self.rejected(opens_dev_null, (*BASE, "network"), "CAP-IMPORT", "filesystem", ["linux-x86_64-syscall-v1", "linux", "257"])

    def test_network(self):
        self.accepted(makes_socket(), (*BASE, "network"), 3)
        self.rejected(makes_socket(), (*BASE, "filesystem"), "CAP-IMPORT", "network", ["linux-x86_64-syscall-v1", "linux", "41"])

    def test_a_system_call_number_overrides_its_declared_effect(self):
        self.rejected(makes_socket("filesystem"), (*BASE, "filesystem"), "CAP-IMPORT", "network")
        self.accepted(makes_socket("filesystem"), (*BASE, "network"), 3)

    def test_unlisted_system_call_needs_all(self):
        self.rejected(asks_uid, ("process", "filesystem", "network", "memory-map", "time", "random", "device", "io"), "CAP-IMPORT", "all",
                      ["linux-x86_64-syscall-v1", "linux", "102"])
        self.accepted(asks_uid, ("all",), 5)

    def test_an_empty_grant_and_an_unknown_class_grant_nothing(self):
        for classes in (("",), ("Process",), ("process ",), ("proces",)):
            with self.subTest(classes=classes):
                self.rejected(only_exits, classes, "CAP-IMPORT", "process", ["linux-x86_64-syscall-v1", "linux", "231"])
        self.accepted(only_exits, ("process",), 7)

    def test_only_the_anonymous_mapping_is_memory_map(self):
        def maps(protection):
            def body(graph, block, state, api):
                call = syscall(9, (B64, api.memory_effect), (api.bytes_rw, api.heap_owner, api.memory_effect),
                               0, "$0", protection, 34, (1 << 64) - 1, 0, allocator=ForeignAllocatorContract((0,), 0, 1, 4096, True))
                raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 4096), state["memory"]),
                                              (api.bytes_rw, api.heap_owner, api.memory_effect), entity=call)
                unmap = syscall(11, (api.bytes_rw, api.heap_owner, api.memory_effect), (B64, api.memory_effect), "$0", 4096,
                                deallocator=ForeignDeallocatorContract(0, 1))
                state["memory"] = block.op(Operation.CALL_FOREIGN, (raw, owner, memory), (B64, api.memory_effect), entity=unmap)[1]
                return block.const(B32, 0)
            return body

        self.accepted(maps(3), BASE, 0)
        self.rejected(maps(7), BASE, "CAP-IMPORT", "all")  # an executable mapping

    def test_c_imports_need_their_declared_domains(self):
        dynamic = X.x86_64_linux_dynamic_exec_target()

        def calls(name, inputs, outputs, constants, state_names, result):
            def body(graph, block, state, api):
                graph.track(*inputs, *outputs)
                declaration = foreign_function_symbol(b"libc.so.6", name, inputs, outputs, abi=b"sysv-x86_64-c")
                operands = (*(block.const(B32, value) for value in constants), *(state[key] for key in state_names))
                values = block.op(Operation.CALL_FOREIGN, operands, outputs, entity=declaration)
                for key, value in zip(state_names, values[1:]):
                    state[key] = value
                return block.const(B32, result)
            return body

        socket = calls(b"socket", (B32, B32, B32, NETWORK), (B32, NETWORK), (2, 1, 0), ("network",), 1)
        self.accepted(socket, ("process", "network"), 1, dynamic)
        self.rejected(socket, ("process", "filesystem"), "CAP-IMPORT", "network", ["sysv-x86_64-c", "libc.so.6", "socket"], dynamic)

        umask = calls(b"umask", (B32, FILESYSTEM), (B32, FILESYSTEM), (18,), ("filesystem",), 2)
        self.accepted(umask, ("process", "filesystem"), 2, dynamic)
        self.rejected(umask, ("process", "network"), "CAP-IMPORT", "filesystem", None, dynamic)

        # A declaration that names no effect declares none: only "all" covers it.
        pid = calls(b"getpid", (), (B32,), (), (), 4)
        self.rejected(pid, ("process", "filesystem", "network"), "CAP-IMPORT", "all", ["sysv-x86_64-c", "libc.so.6", "getpid"], dynamic)
        self.accepted(pid, ("all",), 4, dynamic)

    def test_every_class_of_system_call(self):
        for name, number, arguments in (("time", 201, (0,)), ("random", 318, (0, 0, 0)), ("io", 3, (100,)), ("memory-map", 11, (0, 0))):
            with self.subTest(name=name):
                def calls(graph, block, state, api, number=number, arguments=arguments):
                    declaration = syscall(number, (PROCESS,), (B64, PROCESS), *arguments)
                    _, state["process"] = block.op(Operation.CALL_FOREIGN, (state["process"],), (B64, PROCESS), entity=declaration)
                    return block.const(B32, 6)

                self.accepted(calls, ("process", name), 6)
                others = tuple(item for item in ("process", "filesystem", "network", "memory-map", "time", "random", "device", "io") if item != name)
                found = self.rejected(calls, others, "CAP-IMPORT", name)
                self.assertEqual(found.actual[2].partition(":")[0], str(number))

    def test_a_device_import_needs_device(self):
        device = effect_type(EffectDomain.DEVICE, 0)

        dynamic = X.x86_64_linux_dynamic_exec_target()

        def with_device():
            api = linux_api()
            graph = GraphBuilder()
            graph.track(*api.types, B32, PROCESS, device)
            block = graph.block(PROCESS, device)
            process, token = block.params
            declaration = foreign_function_symbol(b"libc.so.6", b"sync", (device,), (device,), abi=b"sysv-x86_64-c")
            token = block.op1(Operation.CALL_FOREIGN, (token,), device, entity=declaration)
            status = block.const(B32, 6)
            process = block.op1(Operation.CALL_FOREIGN, (status, process), PROCESS, entity=api.exit_group)
            block.ret(status, process, token)
            return graph.function((PROCESS, device), (B32, PROCESS, device)), tuple(graph.objects.values())

        self.accepted(None, ("process", "device"), 6, dynamic, parts=with_device())
        self.rejected(None, ("process", "io"), "CAP-IMPORT", "device", ["sysv-x86_64-c", "libc.so.6", "sync"], dynamic, parts=with_device())

    def test_aarch64_linux(self):
        def parts():
            api = linux_aarch64_api()
            graph = GraphBuilder()
            graph.track(*api.types)
            block = graph.block(api.process_effect)
            status = block.const(api.b32, 7)
            process = block.op1(Operation.CALL_FOREIGN, (status, block.params[0]), api.process_effect, entity=api.exit_group)
            block.ret(status, process)
            return graph.function((api.process_effect,), (api.b32, api.process_effect)), tuple(graph.objects.values())

        target = X.aarch64_linux_exec_target()
        self.accepted(None, ("process",), target=target, parts=parts())
        self.rejected(None, ("io",), "CAP-IMPORT", "process", target=target, parts=parts())

    def test_windows_imports(self):
        def parts():
            api = win32_kernel32_api()
            graph = GraphBuilder()
            graph.track(*api.types)
            block = graph.block(api.process_effect)
            handle, process = block.op(Operation.CALL_FOREIGN, (block.const(api.b32, 0xFFFFFFF5), block.params[0]),
                                       (api.b64, api.process_effect), entity=api.get_std_handle)
            status = block.const(api.b32, 7)
            process = block.op1(Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_process)
            block.ret(status, process)
            return graph.function((api.process_effect,), (api.b32, api.process_effect)), tuple(graph.objects.values())

        target = X.x86_64_windows_pe_target()
        image = self.accepted(None, ("process", "io"), target=target, parts=parts())
        if os.environ.get("XAX_CAPABILITY_PE"):  # keep the executable, to run it on Windows
            Path(os.environ["XAX_CAPABILITY_PE"]).write_bytes(image)
        self.rejected(None, ("process",), "CAP-IMPORT", "io", ["win64-c", "kernel32.dll", "GetStdHandle"], target=target, parts=parts())
        self.rejected(None, ("io",), "CAP-IMPORT", "process", ["win64-c", "kernel32.dll", "ExitProcess"], target=target, parts=parts())

    def test_an_import_that_hands_out_a_code_pointer_needs_all(self):
        code = X.call_interface_type((B32,), (B32,))
        pointer = X.call_interface_pointer_type((B32,), (B32,))

        def looks_up(graph, block, state, api):
            graph.track(code, pointer)
            declaration = foreign_function_symbol(b"libc.so.6", b"dlsym", (FILESYSTEM,), (pointer, FILESYSTEM), abi=b"sysv-x86_64-c")
            _, state["filesystem"] = block.op(Operation.CALL_FOREIGN, (state["filesystem"],), (pointer, FILESYSTEM), entity=declaration)
            return block.const(B32, 0)

        dynamic = X.x86_64_linux_dynamic_exec_target()
        self.rejected(looks_up, ("process", "filesystem"), "CAP-IMPORT", "all", ["sysv-x86_64-c", "libc.so.6", "dlsym"], dynamic)
        self.accepted(looks_up, ("all",), None, dynamic)

    def test_types_that_leave_the_rule(self):
        for extra, rule, what in ((effect_type(EffectDomain.UNSAFE), "CAP-UNSAFE", "unsafe effect"),
                                  (X.function_pointer_type(), "CAP-INDIRECT", "function pointer type")):
            with self.subTest(rule=rule):
                referenced = (extra, X.opaque_type(X.OpaqueKind.FUNCTION)) if rule == "CAP-INDIRECT" else (extra,)
                entry, objects = program(only_exits)
                parts = (entry, (*objects, *referenced))
                self.rejected(None, ("process",), rule, "all", what, extra=(extra,), parts=parts)
                self.accepted(None, ("all",), 7, extra=(extra,), parts=parts)

    def test_a_host_memory_operation_needs_memory_map(self):
        def parts():
            api = linux_api()
            graph = GraphBuilder()
            graph.track(*api.types, FILESYSTEM)
            block = graph.block(api.process_effect, api.memory_effect)
            process, memory = block.params
            commit = foreign_function_symbol(b"host.file", b"commit", (B64, api.memory_effect),
                                             (api.bytes_rw, api.heap_owner, api.memory_effect), abi=X.XAX_HOST_ABI,
                                             allocator=ForeignAllocatorContract((0,), 0, 1, 4096, True))
            free = foreign_function_symbol(b"host.file", b"free", (api.bytes_rw, heap_view_type(4096), api.memory_effect),
                                           (B64, api.memory_effect), abi=X.XAX_HOST_ABI,
                                           deallocator=ForeignDeallocatorContract(0, 1))
            raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 4096), memory),
                                          (api.bytes_rw, api.heap_owner, api.memory_effect), entity=commit)
            view, token, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory),
                                           (api.bytes_rw, heap_view_type(4096), api.memory_effect), attributes=(4096, 1))
            _result, memory = block.op(Operation.CALL_FOREIGN, (view, token, memory), (B64, api.memory_effect), entity=free)
            process = block.op1(Operation.CALL_FOREIGN, (block.const(B32, 7), process), api.process_effect, entity=api.exit_group)
            block.ret(block.const(B32, 7), process, memory)
            effects = (api.process_effect, api.memory_effect)
            return graph.function(effects, (B32, *effects)), tuple(graph.objects.values())

        self.accepted(None, ("process", "filesystem", "memory-map"), 7, parts=parts())
        self.rejected(None, ("process", "filesystem"), "CAP-IMPORT", "memory-map", parts=parts())

    def test_other_targets_are_rejected_under_a_grant(self):
        graph = GraphBuilder()
        graph.track(B32)
        block = graph.block()
        block.ret(block.const(B32, 7))
        parts = (graph.function((), (B32,)), tuple(graph.objects.values()))
        target = X.riscv64_baremetal_target()
        self.accepted(None, (), target=target, parts=parts)
        self.rejected(None, ("all",), "CAP-TARGET", "x86_64 Linux, AArch64 Linux or Windows x86_64 PE", target=target, parts=parts)


if __name__ == "__main__":
    unittest.main()
