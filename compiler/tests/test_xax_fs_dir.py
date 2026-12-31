"""``xax.fs.dir`` (ADR-544, ADR-550): the committed stores and batches.

The harness works in a prepared directory: ``sub/f``, a link ``sub/l`` to the file ``secret`` and a link ``sub/ld`` to
the directory above.  A directory is a read-only view that only ``open_root`` and ``open_sub``
make.  ``XAXC`` names the compiler; without it the pinned seed runs what it can.  Runs under qemu-user
are emulator runs, not device evidence.
"""

import ctypes
import os
import platform
import shutil
import signal
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_build import (
    ArtifactKind, BuildCapability, BuildCapabilityKind, CapabilityGrant, build_profile, build_request, package,
    trust_policy,
)
from xax_compiler import Kind, Operation, StoreReader, object_with_refs, write_store
from xax_graph_builder import GraphBuilder
from xax_linux import encode_syscall_name, linux_api

from test_native_capability import carrier, pinned_release

COMPILER = Path(__file__).resolve().parents[1]
STDLIB = COMPILER / "stdlib"
SEED = str(COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
REQUEST = COMPILER / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"
HARNESS = STDLIB / "xax.fs.dir.harness.xax"
LIBRARY = STDLIB / "xax.fs.dir.xax"
GRANTS = ("filesystem", "io", "memory-map", "process")


def objects_of(path):
    return {item.cid: item for item in StoreReader(path.read_bytes()).objects()}


def closure(root, by_cid):
    reached, pending = {}, [root]
    while pending:
        cid = pending.pop()
        if cid not in reached:
            reached[cid] = by_cid[cid]
            pending.extend(by_cid[cid].references)
    return tuple(reached.values())


def build_store(by_cid, entry, grants=(), target=None, rules=True) -> bytes:
    """A build request for ``entry``, with the capability rules on when ``rules``."""
    target = target or X.x86_64_linux_exec_target()
    checked = object_with_refs(Kind.MODULE, (entry, carrier()) if rules else (entry,))
    wanted = tuple(BuildCapability(BuildCapabilityKind.WRITE_ARTIFACT, b"import:" + name.encode()) for name in grants)
    app = package(b"app", (checked,), build_entries=((b"image", entry),), capabilities=wanted)
    profile = build_profile(grants=tuple(CapabilityGrant(b"app", item) for item in wanted))
    policy = trust_policy()
    requested = build_request(app, b"image", target, profile, requested_artifacts=(ArtifactKind.NATIVE_IMAGE,))
    made = (carrier(), checked, app, target, profile, policy, requested)
    by_cid.update((item.cid, item) for item in made)
    return write_store(requested.cid, closure(requested.cid, by_cid))


def request(grants, harness=HARNESS, target=None) -> bytes:
    """A build request, with the capability rules on, for the committed harness entry."""
    by_cid = objects_of(harness)
    module = next(item for item in by_cid.values() if item.kind == Kind.MODULE)
    entry = next(by_cid[cid] for cid in module.references if by_cid[cid].kind == Kind.FUNCTION)
    return build_store(by_cid, entry, grants, target)


# each export by the number of its parameters and the rights of the filesystem capability it takes
EXPORTS = {"open_root": (7, 7), "open_sub": (9, 1), "status": (3, None), "close": (6, None), "read": (12, 1),
           "replace": (13, 7), "remove": (9, 7)}
FLAGS = X.ResourceFlags.AFFINE | X.ResourceFlags.PARTITIONABLE
B8, B32, B64 = X.bits_type(8), X.bits_type(32), X.bits_type(64)
API = linux_api()
PTR, MEM, OWNER = API.bytes_rw, API.memory_effect, API.heap_owner
HANDLE_POINTER = X.pointer_type(B8, X.Permission.READ, space=2)          # a directory: 8 bytes, read only
HANDLE_VIEW = X.heap_view_type(8)


def capability(kind, state=1, transitions=()):
    return X.resource_type(kind, state, flags=FLAGS, transitions=transitions)


def rights(cid):
    return {capability(0x7001).cid: 1, capability(0x7001, 7, (1,)).cid: 7}.get(cid)


def export(name):
    """The library export ``name``, its parameter and result types, and the objects it is in."""
    by_cid = objects_of(LIBRARY)
    module = next(item for item in by_cid.values() if item.kind == Kind.MODULE)
    for function in (by_cid[cid] for cid in module.references):
        if function.kind == Kind.FUNCTION:
            _, takes, gives = X._decode_function_interface(function, by_cid.__getitem__)
            states = [rights(cid) for cid in takes if rights(cid)]
            if (len(takes), states[0] if states else None) == EXPORTS[name]:
                return function, takes, gives, by_cid
    raise AssertionError(f"no export {name}")


def caller_store(params, results, body, by_cid) -> bytes:
    """A store with one function, under the capability rules: ``body`` fills its entry block."""
    graph = GraphBuilder()
    graph.track(*params, *results, B8, B32, B64, PTR, MEM, OWNER, HANDLE_POINTER, HANDLE_VIEW,
                *(item for item in by_cid.values() if item.kind == Kind.TYPE))
    block = graph.block(*params)
    block.ret(*body(block, block.params))
    caller = graph.function(tuple(params), tuple(results))
    module = object_with_refs(Kind.MODULE, (caller, carrier()))
    top = object_with_refs(Kind.PROGRAM_ROOT, (module,))
    made = (*graph.objects.values(), *params, *results, caller, module, top, carrier())
    by_cid.update((item.cid, item) for item in made)
    return write_store(top.cid, closure(top.cid, by_cid))


def calls_without_write_right(name, widen=False) -> bytes:
    """A store whose function hands a read capability to the export ``name``, as it is or after a transition to the
    state with every right."""
    function, takes, gives, by_cid = export(name)
    write = capability(0x7001, 7, (1,))
    read = capability(0x7001, 1, (7,) if widen else ())
    by_cid.update((item.cid, item) for item in (read, write, PTR, MEM, HANDLE_POINTER, HANDLE_VIEW))
    mine = tuple(read if cid == write.cid else by_cid[cid] for cid in takes)
    results = tuple(read if cid == write.cid else by_cid[cid] for cid in gives)

    def body(block, params):
        values = list(params)
        if widen:                                                  # the effect is the last parameter and result
            where = mine.index(read)
            values[where], values[-1] = block.op(Operation.RESOURCE_TRANSITION, (values[where], values[-1]),
                                                 (write, mine[-1]))
        made = list(block.op(Operation.CALL_DIRECT, values, tuple(by_cid[cid] for cid in gives) if widen else results,
                             entity=function))
        if widen:
            where = gives.index(write.cid)
            made[where], made[-1] = block.op(Operation.RESOURCE_TRANSITION, (made[where], made[-1]), (read, results[-1]))
        return made

    return caller_store(mine, results, body, by_cid)


def forged(how) -> bytes:
    """A store in which code without a declaration of its own tries to name a directory with a number of its own.  The
    callee is ``status``, which reads the number that a directory holds."""
    status, takes, gives, by_cid = export("status")
    results = tuple(by_cid[cid] for cid in gives)                  # (number, pointer, view, memory)
    big, effect = X.heap_view_type(4096), API.filesystem_effect
    by_cid.update((item.cid, item) for item in (PTR, MEM, OWNER, big, effect, HANDLE_POINTER, HANDLE_VIEW, B8, B32, B64))
    handle = (HANDLE_POINTER, HANDLE_VIEW, MEM)
    buffer = (PTR, big, MEM)

    def ask(block, triple):
        return block.op(Operation.CALL_DIRECT, triple, results, entity=status)

    def own(block, params):                      # 8 bytes of the caller's own buffer that hold a number, read only
        pointer, _, memory = params[:3]
        memory = block.op1(Operation.CHECKED_STORE_BITS_LE,
                           (pointer, block.const(B32, 4088), block.const(B64, 3), memory), MEM, attributes=(8, 1))
        tail = block.op1(Operation.ADDRESS_OFFSET, (pointer,), PTR, attributes=(4088,))
        return block.op1(Operation.POINTER_CAST, (tail,), HANDLE_POINTER), memory

    if how == "held":                                              # accepted: use of a directory that was given
        return caller_store(handle, results, lambda block, p: ask(block, p), by_cid)
    if how == "number":                                            # a buffer view where a directory view belongs
        def body(block, p):
            pointer = block.op1(Operation.POINTER_CAST, (p[0],), HANDLE_POINTER)
            made = ask(block, (pointer, p[1], p[2]))
            return made[0],
        return caller_store(buffer, (B64,), body, by_cid)
    if how == "write":
        def body(block, p):
            memory = block.op1(Operation.CHECKED_STORE_BITS_LE, (p[0], block.const(B32, 0), block.const(B64, 3), p[2]),
                               MEM, attributes=(8, 1))
            return p[0], p[1], memory
        return caller_store(handle, handle, body, by_cid)
    if how == "cast":
        def body(block, p):
            writable = block.op1(Operation.POINTER_CAST, (p[0],), PTR)
            memory = block.op1(Operation.CHECKED_STORE_BITS_LE, (writable, block.const(B32, 0), block.const(B64, 3), p[2]),
                               MEM, attributes=(8, 1))
            return p[0], p[1], memory
        return caller_store(handle, handle, body, by_cid)
    if how == "other-pointer":                                     # its own bytes beside a directory's view
        def body(block, p):
            pointer, _ = own(block, p)
            return ask(block, (pointer, p[4], p[5]))[0],
        return caller_store(buffer + handle, (B64,), body, by_cid)
    if how == "made-view":                                         # a view and its owner from nothing
        def body(block, p):
            pointer, memory = own(block, p)
            view, _ = block.op(Operation.RESOURCE_ACQUIRE, (p[3],), (HANDLE_VIEW, effect))
            return ask(block, (pointer, view, memory))[0],
        return caller_store(buffer + (effect,), (B64,), body, by_cid)
    assert how == "made-owner"

    def body(block, p):
        memory = p[2]
        raw = block.op1(Operation.ADDRESS_OFFSET, (p[0],), PTR, attributes=(4088,))
        owner, _ = block.op(Operation.RESOURCE_ACQUIRE, (p[3],), (OWNER, effect))
        pointer, view, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (PTR, HANDLE_VIEW, MEM),
                                         attributes=(8, 1))
        return ask(block, (block.op1(Operation.POINTER_CAST, (pointer,), HANDLE_POINTER), view, memory))[0],

    return caller_store(buffer + (effect,), (B64,), body, by_cid)


FORGERIES = {"number": b"GRAPH-CALL-CONTRACT", "write": b"MEMORY-WRITE-PERMISSION",
             "other-pointer": b"HEAP-VIEW-CALL-BASE", "made-view": b"RESOURCE-ACQUIRE-ALLOWED",
             "made-owner": b"RESOURCE-ACQUIRE-ALLOWED", "cast": None}


def probe(kind, count=0) -> bytes:
    """A build request for a program that opens the current directory and calls one export with it.  ``names`` opens the
    subdirectory named on standard input, ``read`` reads ``f`` and ``replace`` replaces ``f`` through ``t`` with
    ``count`` zero bytes.  It exits with the low byte of the result."""
    exports = {name: export(name) for name in EXPORTS}
    by_cid = exports["status"][3]
    for found in exports.values():
        by_cid.update(found[3])
    view = X.heap_view_type(4096)
    filesystem, io, mapping, end = (capability(*item) for item in ((0x7001, 7, (1,)), (0x7008,), (0x7004,), (0x7003,)))
    read_only, effect, process = capability(0x7001), API.filesystem_effect, API.process_effect

    def call(number, inputs, outputs, template=None, **contracts):
        return X.foreign_function_symbol(b"linux", encode_syscall_name(number, template), inputs, outputs,
                                         abi=X.LINUX_X86_64_SYSCALL_ABI, **contracts)

    mmap = call(9, (B64, mapping), (PTR, OWNER, MEM, mapping), (0, "$0", 3, 34, 2**64 - 1, 0),
                allocator=X.ForeignAllocatorContract((0,), 0, 1, 4096, True))
    munmap = call(11, (PTR, view, MEM, mapping), (B64, mapping), ("$0", 4096),
                  deallocator=X.ForeignDeallocatorContract(0, 1))
    stdin = call(0, (B64, PTR, MEM, io, effect), (B64, MEM, io, effect), ("$0", "$1", 4096))
    leave = call(231, (B32, end, process), (end, process))
    texts = {"names": (b".", None), "read": (b".", b"f", b""),
             "replace": (b".", b"t".ljust(256, b"\0") + b"f", b"")}[kind]

    params = (process, effect, filesystem, io, mapping, end)
    graph = GraphBuilder()
    graph.track(*params, B8, B32, B64, PTR, MEM, OWNER, view, HANDLE_POINTER, HANDLE_VIEW, read_only)
    block = graph.block(*params)
    proc, fx, fs, stream, maps, last = block.params
    views = []
    for text in texts:
        raw, owner, memory, maps = block.op(Operation.CALL_FOREIGN, (block.const(B64, 4096), maps),
                                            (PTR, OWNER, MEM, mapping), entity=mmap)
        at, whole, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (PTR, view, MEM), attributes=(4096, 1))
        if text is None:
            _, memory, stream, fx = block.op(Operation.CALL_FOREIGN, (block.const(B64, 0), at, memory, stream, fx),
                                             (B64, MEM, io, effect), entity=stdin)
        for offset, byte in enumerate(text or b""):
            memory = block.op1(Operation.CHECKED_STORE_BITS_LE,
                               (at, block.const(B32, offset), block.const(B8, byte), memory), MEM, attributes=(1, 1))
        views.append([at, whole, memory])

    def use(name, operands):
        function, _, gives, _ = exports[name]
        return block.op(Operation.CALL_DIRECT, operands, tuple(by_cid[cid] for cid in gives), entity=function)

    opened = use("open_root", [*views[0], fs, last, maps, fx])
    root, (views[0], fs, last, maps, fx) = list(opened[3:6]), (list(opened[:3]), *opened[6:])
    if kind == "names":
        fs, reader, fx = block.op(Operation.RESOURCE_SPLIT, (fs, fx), (filesystem, filesystem, effect))
        reader, fx = block.op(Operation.RESOURCE_TRANSITION, (reader, fx), (read_only, effect))
        made = use("open_sub", [*root, *views[1], reader, maps, fx])
        root, views[1], sub_handle = list(made[:3]), list(made[3:6]), list(made[6:9])
        reader, maps, fx = made[9:]
        result, *sub_handle = use("status", sub_handle)
        _, stream, maps, fx = use("close", [*sub_handle, stream, maps, fx])
        fx = block.op1(Operation.RESOURCE_DISCARD, (reader, fx), effect)
    elif kind == "read":
        fs, reader, fx = block.op(Operation.RESOURCE_SPLIT, (fs, fx), (filesystem, filesystem, effect))
        reader, fx = block.op(Operation.RESOURCE_TRANSITION, (reader, fx), (read_only, effect))
        made = use("read", [*root, *views[1], *views[2], reader, stream, fx])
        result, root, views[1], views[2] = made[0], list(made[1:4]), list(made[4:7]), list(made[7:10])
        reader, stream, fx = made[10:]
        fx = block.op1(Operation.RESOURCE_DISCARD, (reader, fx), effect)
    else:
        made = use("replace", [*root, *views[1], *views[2], block.const(B64, count), fs, stream, fx])
        result, root, views[1], views[2] = made[0], list(made[1:4]), list(made[4:7]), list(made[7:10])
        fs, stream, fx = made[10:]
    _, stream, maps, fx = use("close", [*root, stream, maps, fx])
    status = block.op1(Operation.INT_TRUNCATE, (result,), B32)
    for triple in views:
        _, maps = block.op(Operation.CALL_FOREIGN, (*triple, maps), (B64, mapping), entity=munmap)
    last, proc = block.op(Operation.CALL_FOREIGN, (status, last, proc), (end, process), entity=leave)
    block.ret(status, proc, fx, fs, stream, maps, last)
    main = graph.function(params, (B32, process, effect, filesystem, io, mapping, end))
    made = (*graph.objects.values(), *params, B8, B32, B64, PTR, MEM, OWNER, view, HANDLE_POINTER, HANDLE_VIEW,
            read_only, mmap, munmap, stdin, leave, main)
    by_cid.update((item.cid, item) for item in made)
    return build_store(by_cid, main, rules=False)


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class FsDirTest(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        self.compiler = os.path.abspath(os.environ.get("XAXC") or SEED)

    def rules(self):
        if not os.environ.get("XAXC") and pinned_release() < 62:
            self.skipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")

    def run_tool(self, *arguments, expect=0):
        done = subprocess.run([self.compiler, *arguments], capture_output=True, cwd=self.directory)
        self.assertEqual(done.returncode, expect, done.stderr)

    def edit(self, store, batch, name):
        output = self.directory / f"{name}.xax"
        self.run_tool("edit", store, batch, output)
        return output

    def image(self, store, name):
        snapshot, image = self.directory / f"{name}.snapshot", self.directory / f"{name}.bin"
        self.run_tool("verify", store, self.directory / f"{name}.verified")
        self.run_tool("resolve", store, snapshot)
        self.run_tool("build", snapshot, image, self.directory / f"{name}.provenance")
        image.chmod(0o755)
        return image

    def prepared(self):
        work = Path(tempfile.mkdtemp(dir=self.directory))
        (work / "sub").mkdir()
        (work / "sub" / "f").write_bytes(b"old\n")
        (work / "secret").write_bytes(b"s\n")
        (work / "sub" / "l").symlink_to("../secret")
        (work / "sub" / "ld").symlink_to("..")
        return work

    def check_run(self, command):
        work = self.prepared()
        done = subprocess.run(command, cwd=work, timeout=60)
        self.assertEqual(done.returncode, 0, "the number of the harness step that failed")
        self.assertEqual((work / "sub" / "f").read_bytes(), b"new\n")
        self.assertEqual((work / "secret").read_bytes(), b"s\n")
        self.assertEqual(sorted(os.listdir(work / "sub")), ["f", "l", "ld"])

    def test_the_harness_is_its_batch(self):
        self.assertEqual(self.edit(REQUEST, STDLIB / "xax.fs.dir.batch", "harness").read_bytes(), HARNESS.read_bytes())

    def test_the_harness_runs(self):
        self.check_run([self.image(HARNESS, "harness")])

    def stop_at_every_system_call(self, command, repeatable=True):
        """Run the harness again and again, killed with SIGKILL at the first, the second, ... system call stop."""
        libc = ctypes.CDLL(None, use_errno=True)
        seen, stops, left = [], 0, None
        while True:
            stops += 1
            work = self.prepared()
            child = subprocess.Popen(command, cwd=work, preexec_fn=lambda: libc.ptrace(0, 0, 0, 0))  # TRACEME
            status = os.waitpid(child.pid, 0)[1]                                                    # stopped at exec
            for _ in range(stops):
                libc.ptrace(24, child.pid, 0, 0)                                                    # SYSCALL
                status = os.waitpid(child.pid, 0)[1]
                if not os.WIFSTOPPED(status):
                    break
            if os.WIFSTOPPED(status):
                os.kill(child.pid, signal.SIGKILL)
                os.waitpid(child.pid, 0)
            child.returncode = 0
            seen.append((work / "sub" / "f").read_bytes())
            if seen[-1] == b"old\n" and (work / "sub" / "t.tmp").exists():
                left = work                                              # stopped between create and rename
            if not os.WIFSTOPPED(status):
                break
        self.assertEqual(os.waitstatus_to_exitcode(status), 0)
        self.assertEqual(set(seen), {b"old\n", b"new\n"})
        if repeatable:                                                   # else stop N is not the same point each run
            self.assertEqual(seen, sorted(seen, reverse=True), "old, then new from the rename on")
        self.assertGreater(stops, 40)
        # the next replace with the same temporary name refuses (step 4) and keeps the old file
        self.assertIsNotNone(left)
        self.assertEqual(subprocess.run(command, cwd=left, timeout=60).returncode, 4)
        self.assertEqual((left / "sub" / "f").read_bytes(), b"old\n")

    def test_a_stop_at_any_system_call_leaves_the_old_or_the_new_file(self):
        self.stop_at_every_system_call([str(self.image(HARNESS, "harness"))])

    def test_the_library_is_the_harness_exports(self):
        functions = lambda path: {cid for cid, item in objects_of(path).items() if item.kind == Kind.FUNCTION}
        self.assertLess(functions(LIBRARY), functions(HARNESS))
        self.run_tool("verify", LIBRARY, self.directory / "library.verified")

    def test_only_an_open_makes_a_directory(self):
        """No function of the library takes a number and gives a directory."""
        by_cid = objects_of(LIBRARY)
        makers = []
        for function in by_cid.values():
            if function.kind == Kind.FUNCTION:
                _, takes, gives = X._decode_function_interface(function, by_cid.__getitem__)
                if gives.count(HANDLE_VIEW.cid) > takes.count(HANDLE_VIEW.cid):
                    self.assertFalse({B8.cid, B32.cid, B64.cid} & set(takes), "takes a number")
                    makers.append(function.cid)
        self.assertEqual(sorted(makers), sorted(export(name)[0].cid for name in ("open_root", "open_sub")))

    def test_names_that_leave_the_directory_are_refused(self):
        work = self.prepared()
        refused, missing, opened = 255, 254, 4                  # -4097, -ENOENT and the descriptor after the root's
        cases = ((b"sub", opened), (b"...", missing), (b"..x", missing), (b".x", missing), (b"a" * 255, missing),
                 (b"a" * 256, refused), (b"", refused), (b".", refused), (b"..", refused), (b"/", refused),
                 (b"/tmp", refused), (b"sub/..", refused), (b"sub/", refused), (b"../secret", refused))
        store = self.directory / "probe.xax"
        store.write_bytes(probe("names"))
        image = self.image(store, "probe")
        for name, want in (*cases, (b"a" * 4096, refused)):                  # the last one has no NUL at all
            with self.subTest(name=name[:16], length=len(name)):
                done = subprocess.run([image], cwd=work, input=name, timeout=60)
                self.assertEqual(done.returncode, want)

    def test_sizes_at_the_boundary(self):
        too_large = 254                                              # the low byte of -4098
        work = self.prepared()
        store = self.directory / "read.xax"
        store.write_bytes(probe("read"))
        image = self.image(store, "read")
        for size, want in ((0, 0), (1, 1), (4095, 4095 & 255), (4096, too_large), (5000, too_large)):
            with self.subTest(read=size):
                (work / "f").write_bytes(b"x" * size)
                self.assertEqual(subprocess.run([image], cwd=work, timeout=60).returncode, want)
        for count, want, after in ((4096, 0, bytes(4096)), (4097, too_large, b"old"), (2**64 - 1, too_large, b"old")):
            with self.subTest(replace=count):
                store = self.directory / "replace.xax"
                store.write_bytes(probe("replace", count))
                (work / "f").write_bytes(b"old")
                image = self.image(store, "replace")
                self.assertEqual(subprocess.run([image], cwd=work, timeout=60).returncode, want)
                self.assertEqual((work / "f").read_bytes(), after)
                self.assertFalse((work / "t").exists())

    def test_a_made_up_directory_is_refused(self):
        self.rules()
        store, record = self.directory / "forged.xax", self.directory / "record"
        store.write_bytes(forged("held"))
        self.run_tool("verify", store, record)
        for how, rule in FORGERIES.items():
            with self.subTest(how=how):
                store.write_bytes(forged(how))
                record.unlink(missing_ok=True)
                if rule is None:                     # a cast that adds the write right is declined: nothing is built
                    self.run_tool("verify", store, record, expect=2)
                else:
                    self.run_tool("verify", store, record, expect=1)
                    self.assertIn(rule, record.read_bytes())

    def test_a_holder_without_the_process_capability_cannot_open_a_root(self):
        self.rules()
        function, takes, gives, by_cid = export("open_root")
        process, effect = capability(0x7003), API.filesystem_effect
        by_cid.update((item.cid, item) for item in (PTR, MEM, HANDLE_POINTER, HANDLE_VIEW, process, effect))
        where = takes.index(process.cid)
        mine = tuple(by_cid[cid] for k, cid in enumerate(takes) if k != where)
        results = tuple(by_cid[cid] for cid in gives if cid != process.cid)

        def body(block, params):                            # make the missing capability from nothing
            made, fx = block.op(Operation.RESOURCE_ACQUIRE, (params[-1],), (process, effect))
            values = [*params[:-1], fx]
            values.insert(where, made)
            out = list(block.op(Operation.CALL_DIRECT, values, tuple(by_cid[cid] for cid in gives), entity=function))
            del out[gives.index(process.cid)]
            return out

        store, record = self.directory / "mint.xax", self.directory / "record"
        store.write_bytes(caller_store(mine, results, body, by_cid))
        self.run_tool("verify", store, record, expect=1)
        self.assertIn(b"CAP-SOURCE", record.read_bytes())

    def test_under_the_capability_rules(self):
        self.rules()
        store = self.directory / "request.xax"
        store.write_bytes(request(GRANTS))
        self.run_tool("verify", LIBRARY, self.directory / "library.verified")
        self.check_run([self.image(store, "checked")])
        for missing in GRANTS:
            with self.subTest(missing=missing):
                store.write_bytes(request(tuple(name for name in GRANTS if name != missing)))
                record = self.directory / "record"
                self.run_tool("verify", store, record, expect=1)
                self.assertIn(b"CAP-GRANT", record.read_bytes())

    def test_replace_and_remove_need_the_write_right(self):
        store, record = self.directory / "breach.xax", self.directory / "record"
        for name in ("replace", "remove", "open_root"):
            with self.subTest(export=name):
                store.write_bytes(calls_without_write_right(name))
                self.run_tool("verify", store, record, expect=1)
                self.assertIn(b"CALL", record.read_bytes())

    def test_the_read_right_cannot_be_widened(self):
        self.rules()
        store, record = self.directory / "widen.xax", self.directory / "record"
        for name in ("replace", "remove", "open_root"):
            with self.subTest(export=name):
                store.write_bytes(calls_without_write_right(name, widen=True))
                self.run_tool("verify", store, record, expect=1)
                self.assertIn(b"CAP-NARROW", record.read_bytes())

    def aarch64(self):
        emulator = shutil.which("qemu-aarch64")
        if not emulator:
            self.skipTest("NOT RUN: qemu-aarch64")
        return emulator, self.edit(HARNESS, STDLIB / "xax.fs.dir.aarch64.batch", "arm")

    def test_aarch64_under_qemu(self):
        """An emulator, not device evidence."""
        emulator, store = self.aarch64()
        self.check_run([emulator, self.image(store, "arm")])

    def test_aarch64_stops_under_qemu(self):
        """The stops are the emulator's own system calls, which hold the guest's and differ in number from run to run,
        so only "old or new, never anything else" is checked.  Not device evidence."""
        emulator, store = self.aarch64()
        self.stop_at_every_system_call([emulator, str(self.image(store, "arm"))], repeatable=False)

    def test_aarch64_under_the_capability_rules(self):
        self.rules()
        emulator, harness = self.aarch64()
        store = self.directory / "arm-request.xax"
        store.write_bytes(request(GRANTS, harness, X.aarch64_linux_exec_target()))
        self.check_run([emulator, self.image(store, "arm-checked")])


if __name__ == "__main__":
    unittest.main()
