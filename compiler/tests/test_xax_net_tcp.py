"""``xax.net.tcp`` (ADR-544, ADR-550): the committed stores and batches, over loopback only.

Endpoints, sockets and connections are read-only views that only the library makes.  A connection with a result
nothing was done about is another view (``answered``): only ``close_answered`` and ``proceed``, which traps on a
negative result, leave it.  The harness reads two ports from standard input, one to listen on and one where nothing
listens, and exits with the number of the first check that failed.  ``XAXC`` names the compiler; without it the pinned seed runs what it can.  Runs under qemu-user are emulator
runs, not device evidence.
"""

import os
import platform
import shutil
import socket
import struct
import subprocess
import unittest

import xax_compiler as X
from xax_compiler import Kind, Operation, StoreReader

import test_xax_fs_dir as fs

STDLIB = fs.STDLIB
HARNESS = STDLIB / "xax.net.tcp.harness.xax"
LIBRARY = STDLIB / "xax.net.tcp.xax"
GRANTS = ("network", "io", "memory-map", "process")
B16, B32 = X.bits_type(16), X.bits_type(32)
NETC, NETL = fs.capability(0x7002, 1), fs.capability(0x7002, 2)
NETA = fs.capability(0x7002, 3, (1, 2))
IO, MAP, END = (fs.capability(kind) for kind in (0x7008, 0x7004, 0x7003))
CONNECT, LISTEN, CONNECTING, LISTENER, CONNECTION, ANSWERED, BUFFER = (
    X.heap_view_type(n) for n in (16, 24, 32, 40, 48, 56, 4096))
# each export by the views it takes, the views it gives and the rights of its network capability
EXPORTS = {
    "connect_endpoint": ((), (16,), 3), "listen_endpoint": ((), (24,), 3),
    "drop_connect_endpoint": ((16,), (), None), "drop_listen_endpoint": ((24,), (), None),
    "listen": ((24,), (24, 40), 2), "listener_status": ((40,), (40,), None), "accept": ((40,), (40, 56), 2),
    "close_listener": ((40,), (), None), "connect_start": ((16,), (16, 32), 1), "connect_finish": ((32,), (56,), 1),
    "abandon": ((32,), (), None), "status": ((56,), (56,), None), "proceed": ((56,), (48,), None),
    "close_answered": ((56,), (), None), "send": ((48, 4096), (56, 4096), 3),
    "receive": ((48, 4096), (56, 4096), None), "close": ((48,), (), None),
}


def shape(takes, gives, by_cid):
    def extents(types):
        found = (X._heap_view_info(by_cid[cid]) for cid in types)
        return tuple(info[0] for info in found if info)

    network = {NETC.cid: 1, NETL.cid: 2, NETA.cid: 3}
    rights = [network[cid] for cid in takes if cid in network]
    return extents(takes), extents(gives), rights[0] if rights else None


def exports():
    """{name: (function, parameter types, result types)} and the library's objects."""
    by_cid = fs.objects_of(LIBRARY)
    module = next(item for item in by_cid.values() if item.kind == Kind.MODULE)
    found = {}
    for function in (by_cid[cid] for cid in module.references if by_cid[cid].kind == Kind.FUNCTION):
        _, takes, gives = X._decode_function_interface(function, by_cid.__getitem__)
        name = next(name for name, value in EXPORTS.items() if value == shape(takes, gives, by_cid))
        found[name] = function, takes, gives
    return found, by_cid


class Caller:
    """A function of its own store, under the capability rules, that calls library exports."""

    def __init__(self):
        self.found, self.by_cid = exports()
        types = (B16, B32, NETC, NETL, NETA, IO, MAP, END, CONNECT, LISTEN, CONNECTING, LISTENER, CONNECTION, ANSWERED,
                 BUFFER, fs.API.heap_owner, fs.API.process_effect, fs.B8, fs.B64, fs.PTR, fs.MEM, fs.HANDLE_POINTER, fs.API.filesystem_effect)
        self.by_cid.update((item.cid, item) for item in types)

    def call(self, block, name, operands):
        function, _, gives = self.found[name]
        return list(block.op(Operation.CALL_DIRECT, operands, tuple(self.by_cid[cid] for cid in gives),
                             entity=function))

    def store(self, params, results, body) -> bytes:
        return fs.caller_store(params, results, body, self.by_cid)


FX = fs.API.filesystem_effect
P, M = fs.HANDLE_POINTER, fs.MEM


def dependency() -> bytes:
    """Accepted: code that holds one endpoint and the connect right connects, asks and closes."""
    c = Caller()

    def body(block, p):
        at, view, memory, net, stream, maps, effect = p
        at, view, memory, k, kv, km, net, maps, effect = c.call(block, "connect_start",
                                                                [at, view, memory, net, maps, effect])
        o, ov, om, net, stream, maps, effect = c.call(block, "connect_finish",
                                                      [k, kv, km, net, stream, maps, effect])
        _, stream, maps, effect = c.call(block, "close_answered", [o, ov, om, stream, maps, effect])
        return at, view, memory, net, stream, maps, effect

    types = (P, CONNECT, M, NETC, IO, MAP, FX)
    return c.store(types, types, body)


def refused(how) -> bytes:
    """A store that tries something the rules must refuse."""
    c = Caller()
    if how in ("narrowed", "widened", "no-process"):                # naming a new address
        net = fs.capability(0x7002, 1, (3,) if how == "widened" else ())
        c.by_cid[net.cid] = net

        held = () if how == "no-process" else (END,)

        def body(block, p):
            if how == "no-process":                             # it makes the capability that it lacks
                address, port, network, maps, effect = p
                last, effect = block.op(Operation.RESOURCE_ACQUIRE, (effect,), (END, FX))
            else:
                address, port, network, last, maps, effect = p
            if how == "widened":
                network, effect = block.op(Operation.RESOURCE_TRANSITION, (network, effect), (NETA, FX))
            at, view, memory, network, last, maps, effect = c.call(block, "connect_endpoint",
                                                                   [address, port, network, last, maps, effect])
            if how == "widened":
                network, effect = block.op(Operation.RESOURCE_TRANSITION, (network, effect), (net, FX))
            return (at, view, memory, network, *((last,) if held else ()), maps, effect)

        first = NETA if how == "no-process" else net
        return c.store((B32, B16, first, *held, MAP, FX), (P, CONNECT, M, first, *held, MAP, FX), body)
    if how == "change-address":
        def body(block, p):
            memory = block.op1(Operation.CHECKED_STORE_BITS_LE,
                               (p[0], block.const(B32, 4), block.const(fs.B8, 9), p[2]), M, attributes=(1, 1))
            return p[0], p[1], memory
        return c.store((P, CONNECT, M), (P, CONNECT, M), body)
    if how == "listen-endpoint-to-connect":
        def body(block, p):
            at, view, memory, net, maps, effect = p
            made = block.op(Operation.CALL_DIRECT, [at, view, memory, net, maps, effect],
                            (P, LISTEN, M, P, CONNECTING, M, NETC, MAP, FX), entity=c.found["connect_start"][0])
            return made
        return c.store((P, LISTEN, M, NETC, MAP, FX), (P, LISTEN, M, P, CONNECTING, M, NETC, MAP, FX), body)
    if how == "send-while-connecting":
        def body(block, p):
            return block.op(Operation.CALL_DIRECT, p, (P, ANSWERED, M, fs.PTR, BUFFER, M, NETA, MAP, FX),
                            entity=c.found["send"][0])
        params = (P, CONNECTING, M, fs.PTR, BUFFER, M, fs.B64, NETA, MAP, FX)
        return c.store(params, (P, ANSWERED, M, fs.PTR, BUFFER, M, NETA, MAP, FX), body)
    if how == "send-while-answered":                                # the last result was not looked at
        def body(block, p):
            return block.op(Operation.CALL_DIRECT, p, (P, ANSWERED, M, fs.PTR, BUFFER, M, NETA, MAP, FX),
                            entity=c.found["send"][0])
        params = (P, ANSWERED, M, fs.PTR, BUFFER, M, fs.B64, NETA, MAP, FX)
        return c.store(params, (P, ANSWERED, M, fs.PTR, BUFFER, M, NETA, MAP, FX), body)
    if how == "use-after-close":
        def body(block, p):
            at, view, memory, stream, maps, effect = p
            _, stream, maps, effect = c.call(block, "close_answered", [at, view, memory, stream, maps, effect])
            result, at, view, memory = c.call(block, "status", [at, view, memory])
            return result, at, view, memory, stream, maps, effect
        return c.store((P, ANSWERED, M, IO, MAP, FX), (fs.B64, P, ANSWERED, M, IO, MAP, FX), body)
    if how == "never-closed":
        def body(block, p):
            at, view, memory, net, maps, effect = p
            made = c.call(block, "connect_start", [at, view, memory, net, maps, effect])
            return (*made[:3], *made[6:])
        types = (P, CONNECT, M, NETC, MAP, FX)
        return c.store(types, types, body)
    assert how == "own-address"                                     # its own bytes beside a real endpoint's view

    def body(block, p):
        buffer, _, own, at, view, memory, net, maps, effect = p
        tail = block.op1(Operation.ADDRESS_OFFSET, (buffer,), fs.PTR, attributes=(4080,))
        mine = block.op1(Operation.POINTER_CAST, (tail,), P)
        made = c.call(block, "connect_start", [mine, view, memory, net, maps, effect])
        return made[3], made[4], made[5]

    return c.store((fs.PTR, BUFFER, M, P, CONNECT, M, NETC, MAP, FX), (P, CONNECTING, M), body)


def careless(port) -> bytes:
    """A build request for a program that connects to ``port``, receives once and goes on without looking at any
    result."""
    c = Caller()
    pointer, owner, process = fs.PTR, fs.API.heap_owner, fs.API.process_effect

    def declare(number, inputs, outputs, template=None, **contracts):
        return X.foreign_function_symbol(b"linux", fs.encode_syscall_name(number, template), inputs, outputs,
                                         abi=X.LINUX_X86_64_SYSCALL_ABI, **contracts)

    mmap = declare(9, (fs.B64, MAP), (pointer, owner, M, MAP), (0, "$0", 3, 34, 2**64 - 1, 0),
                   allocator=X.ForeignAllocatorContract((0,), 0, 1, 4096, True))
    munmap = declare(11, (pointer, BUFFER, M, MAP), (fs.B64, MAP), ("$0", 4096),
                     deallocator=X.ForeignDeallocatorContract(0, 1))
    leave = declare(231, (B32, END, process), (END, process))
    params = (process, FX, NETA, IO, MAP, END)
    graph = fs.GraphBuilder()
    graph.track(*params, *(item for item in c.by_cid.values() if item.kind == Kind.TYPE))
    block = graph.block(*params)
    proc, effect, net, stream, maps, last = block.params
    raw, own, memory, maps = block.op(Operation.CALL_FOREIGN, (block.const(fs.B64, 4096), maps),
                                      (pointer, owner, M, MAP), entity=mmap)
    data = block.op(Operation.HEAP_VIEW, (raw, own, memory), (pointer, BUFFER, M), attributes=(4096, 1))
    net, piece, effect = block.op(Operation.RESOURCE_SPLIT, (net, effect), (NETA, NETA, FX))
    netc, effect = block.op(Operation.RESOURCE_TRANSITION, (piece, effect), (NETC, FX))
    address, number = block.const(B32, 0x7F000001), block.const(B16, port)
    *to, net, last, maps, effect = c.call(block, "connect_endpoint", [address, number, net, last, maps, effect])
    made = c.call(block, "connect_start", [*to, netc, maps, effect])
    to, connecting, (netc, maps, effect) = made[:3], made[3:6], made[6:]
    *answered, netc, stream, maps, effect = c.call(block, "connect_finish", [*connecting, netc, stream, maps, effect])
    *open_, maps, effect = c.call(block, "proceed", [*answered, maps, effect])
    made = c.call(block, "receive", [*open_, *data, stream, maps, effect])
    answered, data, (stream, maps, effect) = made[:3], made[3:6], made[6:]
    *open_, maps, effect = c.call(block, "proceed", [*answered, maps, effect])
    _, stream, maps, effect = c.call(block, "close", [*open_, stream, maps, effect])
    _, maps, effect = c.call(block, "drop_connect_endpoint", [*to, maps, effect])
    effect = block.op1(Operation.RESOURCE_DISCARD, (netc, effect), FX)
    _, maps = block.op(Operation.CALL_FOREIGN, (*data, maps), (fs.B64, MAP), entity=munmap)
    last, proc = block.op(Operation.CALL_FOREIGN, (block.const(B32, 0), last, proc), (END, process), entity=leave)
    block.ret(proc, effect, net, stream, maps, last)
    entry = graph.function(params, params)
    c.by_cid.update((item.cid, item) for item in (*graph.objects.values(), *params, mmap, munmap, leave, entry))
    return fs.build_store(c.by_cid, entry, rules=False)


REFUSED = {"narrowed": b"CALL", "widened": b"CAP-NARROW", "no-process": b"RESOURCE-ACQUIRE-ALLOWED",
           "change-address": b"MEMORY-WRITE-PERMISSION", "listen-endpoint-to-connect": b"CALL",
           "send-while-connecting": b"CALL", "send-while-answered": b"CALL", "use-after-close": b"THREAD-SHARE-RELEASE",
           "never-closed": b"RESOURCE-LINEAR-CONTINUATION", "own-address": b"HEAP-VIEW-CALL-BASE"}


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class NetTcpTest(unittest.TestCase):
    setUp, rules, run_tool = fs.FsDirTest.setUp, fs.FsDirTest.rules, fs.FsDirTest.run_tool
    edit, image = fs.FsDirTest.edit, fs.FsDirTest.image

    def run_harness(self, command, taken=False) -> int:
        """Exit status with two free loopback ports; ``taken``: the port to listen on is held by another socket."""
        holders = [socket.socket(), socket.socket()]
        for holder in holders:
            self.addCleanup(holder.close)
            holder.bind(("127.0.0.1", 0))
        ports = struct.pack("<HH", *(holder.getsockname()[1] for holder in holders))
        for holder in holders[1 if taken else 0:]:
            holder.close()
        return subprocess.run(command, input=ports, cwd=self.directory, timeout=60).returncode

    def aarch64(self):
        emulator = shutil.which("qemu-aarch64")
        if not emulator:
            self.skipTest("NOT RUN: qemu-aarch64")
        return emulator, self.edit(HARNESS, STDLIB / "xax.net.tcp.aarch64.batch", "arm")

    def test_the_harness_is_its_batch(self):
        made = self.edit(fs.REQUEST, STDLIB / "xax.net.tcp.batch", "harness")
        self.assertEqual(made.read_bytes(), HARNESS.read_bytes())

    def test_the_library_is_the_harness_exports(self):
        functions = lambda path: {cid for cid, item in fs.objects_of(path).items() if item.kind == Kind.FUNCTION}
        self.assertLess(functions(LIBRARY), functions(HARNESS))
        self.run_tool("verify", LIBRARY, self.directory / "library.verified")

    def test_only_an_endpoint_function_takes_a_number_and_makes_an_object(self):
        found, by_cid = exports()
        self.assertEqual(set(found), set(EXPORTS))
        views = {cid.cid for cid in (CONNECT, LISTEN, CONNECTING, LISTENER, CONNECTION, ANSWERED)}
        makers = {name for name, (_, takes, _) in found.items() if not views & set(takes)}
        for name in makers:
            self.assertIn(NETA.cid, found[name][1])
            self.assertIn(END.cid, found[name][1])
        self.assertEqual(makers, {"connect_endpoint", "listen_endpoint"})

    def test_the_harness_runs(self):
        self.assertEqual(self.run_harness([self.image(HARNESS, "harness")]), 0)

    def test_a_taken_port_stops_the_harness(self):
        """The control: the listen fails, so no connection is open, and the harness cannot proceed."""
        self.assertLess(self.run_harness([self.image(HARNESS, "harness")], taken=True), 0)

    def test_a_program_that_ignores_a_loss_stops(self):
        for said, ended in ((b"x", lambda status: status == 0), (b"", lambda status: status < 0)):
            with self.subTest(said=said), socket.socket() as server:
                server.bind(("127.0.0.1", 0))
                server.listen()
                server.settimeout(30)
                store = self.directory / "careless.xax"
                store.write_bytes(careless(server.getsockname()[1]))
                program = subprocess.Popen([self.image(store, "careless%d" % len(said))], cwd=self.directory)
                self.addCleanup(program.kill)
                with server.accept()[0] as peer:
                    peer.sendall(said)
                self.assertTrue(ended(program.wait(30)), program.returncode)

    def test_aarch64_under_qemu(self):
        """An emulator, not device evidence."""
        emulator, store = self.aarch64()
        self.assertEqual(self.run_harness([emulator, self.image(store, "arm")]), 0)

    def test_under_the_capability_rules(self):
        self.rules()
        store = self.directory / "request.xax"
        store.write_bytes(fs.request(GRANTS, HARNESS))
        self.assertEqual(self.run_harness([self.image(store, "checked")]), 0)
        for missing in GRANTS:
            with self.subTest(missing=missing):
                store.write_bytes(fs.request(tuple(name for name in GRANTS if name != missing), HARNESS))
                record = self.directory / "record"
                self.run_tool("verify", store, record, expect=1)
                self.assertIn(b"CAP-GRANT", record.read_bytes())

    def test_aarch64_under_the_capability_rules(self):
        self.rules()
        emulator, harness = self.aarch64()
        store = self.directory / "arm-request.xax"
        store.write_bytes(fs.request(GRANTS, harness, X.aarch64_linux_exec_target()))
        self.assertEqual(self.run_harness([emulator, self.image(store, "arm-checked")]), 0)

    def test_a_holder_of_one_endpoint_connects_to_it(self):
        self.rules()
        store = self.directory / "dependency.xax"
        store.write_bytes(dependency())
        self.run_tool("verify", store, self.directory / "record")

    def test_what_the_rules_refuse(self):
        self.rules()
        store, record = self.directory / "refused.xax", self.directory / "record"
        for how, rule in REFUSED.items():
            with self.subTest(how=how):
                store.write_bytes(refused(how))
                record.unlink(missing_ok=True)
                self.run_tool("verify", store, record, expect=1)
                self.assertIn(rule, record.read_bytes())


if __name__ == "__main__":
    unittest.main()
