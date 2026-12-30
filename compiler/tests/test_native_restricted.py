"""ADR-540 (issue #353, OI-71): the strict profile ``restricted-v1`` of ``XAX_SPEC.md`` §7.6, selected by a build request.

A build request selects it with a build profile whose verification level is 2 or 3.  The rules are the native
compiler's; this file states small programs with the reference, and compares the native verdict with and without the
profile.  Every rejected program is accepted without the profile.  The pinned seed of a release before 0062 does not have
the profile, so the tests then skip; ``XAXC`` names another compiler.
"""

from __future__ import annotations

import os
import platform
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_build import build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy
from xax_compiler import (ForeignAllocatorContract, Kind, Operation, SemanticObject, bits_type, call_interface_pointer_type,
                          foreign_entry_pointer_type, function_pointer_type, heap_view_type, object_with_refs, uleb)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_selfhost_seed import SEED_PATH

from test_native_termination import (CASES, NAMED, build as loop_function, carrier, evaluate, loop_of, random_graph,
                                     random_loops, with_entry)

COMPILER = os.environ.get("XAXC", str(SEED_PATH))
FIRST_RELEASE = 62
RELEASES = Path(__file__).parents[1] / "bootstrap" / "RELEASES"
PINNED = max(int(line.split()[1].split("-")[0]) for line in RELEASES.read_text().splitlines() if line.startswith("validated "))
LINUX = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")

B8, B32, B64 = bits_type(8), bits_type(32), bits_type(64)
API = linux_api()
PROCESS, MEMORY = API.process_effect, API.memory_effect

RECURSION = b"RESTRICTED-RECURSION"
INDIRECT = b"RESTRICTED-INDIRECT"
ALLOCATION = b"RESTRICTED-ALLOCATION"
UNUSED = b"RESTRICTED-UNUSED-RESULT"
LOOP = b"RESTRICTED-LOOP-BOUND"


class Program:
    """A process entry ``main`` built block by block; it ends with ``exit_group(status)``."""

    def __init__(self, *extra_blocks):
        self.graph = GraphBuilder()
        self.graph.track(*API.types, *API.symbols, B8, B32, B64)
        self.objects = []

    def block(self, *types):
        return self.graph.block(*types)

    def exit(self, block, status, process, *memory):
        process = block.op1(Operation.CALL_FOREIGN, (status, process), PROCESS, entity=API.exit_group)
        block.ret(status, process, *memory)

    def entry(self, *extra):
        parameters = (PROCESS, *extra)
        return self.graph.function(parameters, (B32, *parameters))


def pure(width=32, value=7):
    """``value() -> value``."""
    graph = GraphBuilder()
    body = graph.block()
    body.ret(body.const(bits_type(width), value))
    function = graph.function((), (bits_type(width),))
    return function, list(graph.objects.values())


def main(body, extra=(), objects=()):
    """A process entry whose single block ``body(program, block) -> status`` fills."""
    program = Program()
    block = program.block(PROCESS, *extra)
    process, *rest = block.params
    status, rest = body(program, block, rest)
    program.exit(block, status, process, *rest)
    entry = program.entry(*extra)
    return entry, [*program.graph.objects.values(), *objects]


def snapshot(entry, objects, verification, members=(), target=None):
    """A snapshot store whose request builds ``entry`` (for Linux x86-64) under the given verification level."""
    target = target or X.x86_64_linux_exec_target()
    module = object_with_refs(Kind.MODULE, (entry, *members))
    app = package(b"app", (module,), build_entries=((b"image", entry),))
    profile, policy = build_profile(verification=verification), trust_policy()
    request = build_request(app, b"image", target, profile)
    available = {item.cid: item for item in (*objects, *API.types, *API.symbols, entry, *members, module, app, target, profile, policy, request)}
    everything, pending = {}, [request.cid, policy.cid]
    while pending:
        cid = pending.pop()
        if cid not in everything:
            everything[cid] = available[cid]
            pending.extend(available[cid].references)
    everything = tuple(everything.values())
    return snapshot_store(resolve_packages(request, everything, policy, b"resolver-v1"), everything).data


@unittest.skipIf("XAXC" not in os.environ and PINNED < FIRST_RELEASE,
                 "NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the profile")
class RestrictedProfileTests(unittest.TestCase):
    MALFORMED_REFUSALS = (1,)  # exit codes of ``verify`` for a malformed request

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.work = Path(self.directory.name)

    def tearDown(self):
        self.directory.cleanup()

    def run_compiler(self, command, data, *outputs):
        store = self.work / "s.xax"
        store.write_bytes(data)
        paths = [self.work / name for name in outputs]
        for path in paths:
            path.unlink(missing_ok=True)
        status = subprocess.run([COMPILER, command, store, *paths], timeout=600).returncode
        return status, [path.read_bytes() if path.exists() else None for path in paths]

    def verdict(self, data):
        status, (record,) = self.run_compiler("verify", data, "record")
        if status == 0:
            return None
        self.assertEqual(status, 1, record)
        return record

    def accepted(self, entry, objects, **kwargs):
        for level in (1, 3, 2):
            record = self.verdict(snapshot(entry, objects, level, **kwargs))
            self.assertIsNone(record, (level, record))

    def refused(self, rule, entry, objects, **kwargs):
        record = self.verdict(snapshot(entry, objects, 1, **kwargs))
        self.assertIsNone(record, ("without the profile", record))
        for level in (3, 2):
            record = self.verdict(snapshot(entry, objects, level, **kwargs))
            self.assertIsNotNone(record, rule)
            self.assertIn(b"XAX.BOUNDS.RESTRICTED", record)
            self.assertIn(rule, record)

    def calling(self, function, objects, width=32):
        """A process entry that exits with ``function``'s result."""
        def body(program, block, rest):
            args = tuple(block.const(bits_type(width), 3) for _ in range(2 if function[1] else 0))
            value = block.op1(Operation.CALL_DIRECT, args, bits_type(width), entity=function[0])
            if width < 32:
                value = block.op1(Operation.INT_ZERO_EXTEND, (value,), B32)
            return value, rest
        return main(body, objects=[*objects, function[0]])

    # -- profile value ------------------------------------------------------------------------------------------------
    def test_profile_values(self):
        entry, objects = main(lambda program, block, rest: (block.const(B32, 1), rest))
        for level in (0, 1, 2, 3):
            self.assertIsNone(self.verdict(snapshot(entry, objects, level)), level)
        for level in (4, 5, 127, 200):
            record = self.verdict(snapshot(entry, objects, level))
            self.assertIsNotNone(record, level)
            self.assertIn(b"RESTRICTED-PROFILE", record)

    def test_malformed_requests_keep_their_structural_rule(self):
        """The profile and the entry rules read a request before the structural rules have judged it, so they must not
        judge, or loop on, a malformed request, package or function."""
        entry, objects = main(lambda program, block, rest: (block.const(B32, 1), rest))
        reader = X.StoreReader(snapshot(entry, objects, 3))
        everything = {item.cid: item for item in reader.objects()}
        request = next(o for o in everything.values() if o.kind == Kind.BUILD and o.body[0] == 2)
        name = 3 + request.body[2]                    # form, package, length, name
        package_, target, profile = request.body[1], request.body[name], request.body[name + 1]

        def body(p, t, b):
            return request.body[:1] + bytes((p,)) + request.body[2:name] + bytes((t, b)) + request.body[name + 2:]
        huge = b"\xff\xff\xff\xff\x0f"
        cases = [(request, body(p, t, b)) for p in (*range(len(request.references)), 90)
                 for t in (target, package_, profile, 90) for b in (profile, package_, target, 90)
                 if (p, t, b) != (package_, target, profile)]
        cases += [(request, request.body[:n]) for n in range(2, len(request.body))]
        cases.append((request, request.body[:2] + huge + request.body[3:]))
        app = everything[request.references[package_]]
        modules = 1 + app.body[0]                     # after the name: one module, no dependencies, one build entry
        cases += [(app, app.body[:at] + huge + app.body[at + 1:]) for at in (0, modules, modules + 2, modules + 3, modules + 4)]
        cases += [(entry, entry.body[:at] + huge + entry.body[at + 1:]) for at in range(len(entry.body))]
        for item, changed in cases:
            new = {item.cid: SemanticObject.create(item.kind, changed, item.references, item.schema_version)}
            while True:                               # every referrer up to the root names the changed objects
                stale = [o for cid, o in everything.items() if cid not in new and any(r in new for r in o.references)]
                if not stale:
                    break
                for o in stale:
                    new[o.cid] = SemanticObject.create(o.kind, o.body, [new[r].cid if r in new else r for r in o.references],
                                                       o.schema_version)
            store, record = self.work / "malformed.xax", self.work / "record"
            store.write_bytes(X.write_store(new[reader.root_cid].cid, [new.get(c, o) for c, o in everything.items()]))
            status = subprocess.run([COMPILER, "verify", store, record], timeout=20).returncode
            self.assertIn(status, self.MALFORMED_REFUSALS, (item.kind, changed.hex()))
            self.assertNotIn(b"XAX.BOUNDS.RESTRICTED", record.read_bytes() if record.exists() else b"",
                             (item.kind, changed.hex()))

    def test_target_whose_lowering_may_allocate(self):
        graph = GraphBuilder()
        graph.track(B32)
        block = graph.block()
        block.ret(block.const(B32, 1))
        entry = graph.function((), (B32,))
        target = X.jvm_classfile_general_target()
        self.assertIsNone(self.verdict(snapshot(entry, list(graph.objects.values()), 1, target=target)))
        record = self.verdict(snapshot(entry, list(graph.objects.values()), 3, target=target))
        self.assertIsNotNone(record)
        self.assertIn(b"RESTRICTED-PROFILE", record)

    # -- recursion ----------------------------------------------------------------------------------------------------
    def test_recursion(self):
        from benchmarks import bench_oi03_recursion as bench

        (g0, o0), (g1, o1) = bench.recursive_graph(0, 1), bench.recursive_graph(1, 0)
        members = [X.RecursionMember(g, (bench.B1, bench.B64), (bench.B64,)) for g in (g0, g1)]
        order = X.canonical_recursion_order(members, {o.cid: o for o in (bench.B1, bench.B64, *o0, *o1)}.__getitem__)
        group = X.recursion_group([members[i] for i in order])
        member = X.group_member_function(group, 0)

        def body(program, block, rest):
            block.op1(Operation.CALL_DIRECT, (block.const(bench.B1, 0), block.const(B64, 3)), B64, entity=member)
            return block.const(B32, 0), rest
        entry, objects = main(body, objects=[group, member, bench.B1, bench.B64, *o0, *o1])
        record = self.verdict(snapshot(entry, objects, 1))
        self.assertIsNone(record, record)
        record = self.verdict(snapshot(entry, objects, 3))
        self.assertIsNotNone(record)
        self.assertIn(RECURSION, record)

    # -- indirect calls -----------------------------------------------------------------------------------------------
    def test_indirect(self):
        function, objects = pure()
        interface = call_interface_pointer_type((), (B32,))
        foreign = foreign_entry_pointer_type(X.SYSV_X86_64_C_ABI)
        known = [interface, foreign, X.call_interface_type((), (B32,)), X.foreign_entry_code_type(X.SYSV_X86_64_C_ABI),
                 function, *objects]

        def address(pointer_type, call=False):
            def body(program, block, rest):
                program.graph.track(pointer_type, function)
                pointer = block.op1(Operation.FUNCTION_ADDRESS, (), pointer_type, entity=function)
                if not call:
                    return block.const(B32, 0), rest
                contract = X.call_contract((), (B32,), may_return=True, may_trap=False)
                program.graph.track(contract)
                return block.op1(Operation.CALL_INDIRECT, (pointer,), B32, entity=contract), rest
            return main(body, objects=known)

        self.accepted(*address(foreign))
        self.refused(INDIRECT, *address(interface))
        self.refused(INDIRECT, *address(interface, call=True))

        # a call through a code pointer that was given to the function: no function.address at all
        pointer = function_pointer_type()
        contract = X.call_contract((), (B32,), may_return=True, may_trap=False)
        graph = GraphBuilder()
        graph.track(pointer, contract, B32, X.opaque_type(X.OpaqueKind.FUNCTION))
        block = graph.block(pointer)
        block.ret(block.op1(Operation.CALL_INDIRECT, (block.params[0],), B32, entity=contract))
        apply = graph.function((pointer,), (B32,))
        entry, objects = main(lambda program, block, rest: (block.const(B32, 0), rest), objects=[*graph.objects.values()])
        self.refused(INDIRECT, entry, objects, members=(apply,))

    # -- allocation ---------------------------------------------------------------------------------------------------
    def allocate(self, block, memory):
        raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 4096), memory), (API.bytes_rw, API.heap_owner, MEMORY), entity=API.mmap_anonymous)
        pointer, view, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (API.bytes_rw, heap_view_type(4096), MEMORY), attributes=(4096, 1))
        return pointer, view, memory

    def release(self, block, pointer, view, memory):
        status, memory = block.op(Operation.CALL_FOREIGN, (pointer, view, memory), (B64, MEMORY), entity=API.munmap_view(API.bytes_rw, 4096))
        block.op1(Operation.INT_COMPARE, (status, status), bits_type(1), attributes=(1,))
        return memory

    def allocation_types(self):
        return [heap_view_type(4096), API.munmap_view(API.bytes_rw, 4096), bits_type(1)]

    def test_allocation_in_entry(self):
        def body(program, block, rest):
            (memory,) = rest
            program.graph.track(*self.allocation_types())
            pointer, view, memory = self.allocate(block, memory)
            memory = self.release(block, pointer, view, memory)
            return block.const(B32, 0), [memory]
        self.accepted(*main(body, extra=(MEMORY,), objects=self.allocation_types()))

    def test_allocation_in_callee(self):
        graph = GraphBuilder()
        graph.track(*API.types, *API.symbols, *self.allocation_types())
        block = graph.block(MEMORY)
        (memory,) = block.params
        pointer, view, memory = self.allocate(block, memory)
        memory = self.release(block, pointer, view, memory)
        block.ret(memory)
        callee = graph.function((MEMORY,), (MEMORY,))

        def body(program, block, rest):
            (memory,) = rest
            program.graph.track(callee)
            memory = block.op1(Operation.CALL_DIRECT, (memory,), MEMORY, entity=callee)
            return block.const(B32, 0), [memory]
        self.refused(ALLOCATION, *main(body, extra=(MEMORY,), objects=[*graph.objects.values()]))

    def loop_entry(self, per_iteration, before=None):
        """``main`` that runs ``per_iteration(block, memory)`` three times."""
        program = Program()
        program.graph.track(*self.allocation_types())
        first = program.block(PROCESS, MEMORY)
        head = program.block(PROCESS, MEMORY, B64)
        inside = program.block(PROCESS, MEMORY, B64)
        done = program.block(PROCESS, MEMORY)
        process, memory = first.params
        if before:
            memory = before(first, memory)
        first.br(head, process, memory, first.const(B64, 0))
        p, m, i = head.params
        more = head.op1(Operation.INT_COMPARE, (i, head.const(B64, 3)), bits_type(1), attributes=(3,))
        head.cbr(more, inside, (p, m, i), done, (p, m))
        program.graph.track(bits_type(1))
        p, m, i = inside.params
        m = per_iteration(inside, m)
        inside.br(head, p, m, inside.op1(Operation.ADD_WRAP, (i, inside.const(B64, 1)), B64))
        p, m = done.params
        program.exit(done, done.const(B32, 0), p, m)
        return program.entry(MEMORY), [*program.graph.objects.values(), *self.allocation_types()]

    def test_allocation_on_a_cycle(self):
        def per_iteration(block, memory):
            pointer, view, memory = self.allocate(block, memory)
            return self.release(block, pointer, view, memory)
        self.refused(ALLOCATION, *self.loop_entry(per_iteration))

    def test_release_is_not_restricted(self):
        # the loop only counts; the block allocated before it is released after it in a callee
        self.accepted(*self.loop_entry(lambda block, memory: memory))

    def test_host_argument_member_allocates(self):
        """The Windows lowering of an argument member parses the command line into new memory (ADR-474)."""
        count = X.foreign_function_symbol(b"host.process", b"argument_count", (), (B64,), abi=X.XAX_HOST_ABI)

        def per_iteration(block, memory):
            value = block.op1(Operation.CALL_FOREIGN, (), B64, entity=count)
            block.op1(Operation.INT_COMPARE, (value, value), bits_type(1), attributes=(1,))
            return memory
        entry, objects = self.loop_entry(per_iteration)
        self.refused(ALLOCATION, entry, [*objects, count])

        def once(block, memory):
            per_iteration(block, memory)
            return memory
        self.accepted(*(lambda e, o: (e, [*o, count]))(*self.loop_entry(lambda block, memory: memory, before=once)))

    # -- unused results -----------------------------------------------------------------------------------------------
    def test_unused_results(self):
        function, objects = pure()

        def unused(program, block, rest):
            program.graph.track(function)
            block.op1(Operation.CALL_DIRECT, (), B32, entity=function)
            return block.const(B32, 0), rest

        def used(program, block, rest):
            program.graph.track(function)
            return block.op1(Operation.CALL_DIRECT, (), B32, entity=function), rest

        def compared(program, block, rest):
            program.graph.track(function, bits_type(1))
            value = block.op1(Operation.CALL_DIRECT, (), B32, entity=function)
            block.op1(Operation.INT_COMPARE, (value, value), bits_type(1), attributes=(1,))
            return block.const(B32, 0), rest

        self.refused(UNUSED, *main(unused, objects=[function, *objects]))
        self.accepted(*main(used, objects=[function, *objects]))
        self.accepted(*main(compared, objects=[function, *objects]))

    def test_unused_foreign_result(self):
        def body(program, block, rest):
            fs, = rest
            _, fs = block.op(Operation.CALL_FOREIGN, (block.const(B32, 3), fs), (B64, API.filesystem_effect), entity=API.close)
            return block.const(B32, 0), [fs]
        self.refused(UNUSED, *main(body, extra=(API.filesystem_effect,)))

    def test_unused_float_result(self):
        f64 = X.float_type(X.FloatFormat.BINARY64)
        graph = GraphBuilder()
        graph.track(f64)
        block = graph.block(f64)
        block.ret(block.params[0])
        identity = graph.function((f64,), (f64,))
        caller = GraphBuilder()
        caller.track(f64, identity)
        block = caller.block(f64)
        block.op1(Operation.CALL_DIRECT, (block.params[0],), f64, entity=identity)
        block.ret()
        drop = caller.function((f64,), ())

        def body(program, block, rest):
            program.graph.track(drop, f64)
            return block.const(B32, 0), rest
        entry, objects = main(body, objects=[*graph.objects.values(), *caller.objects.values()])
        # ``drop`` is only a module member: the check covers every graph of the snapshot
        self.refused(UNUSED, entry, objects, members=(drop,))

    # -- loops --------------------------------------------------------------------------------------------------------
    def loop_case(self, blocks, width=8):
        function, objects = loop_function(blocks, width)
        return self.calling((function, True), objects, width)

    def test_counted_loops(self):
        accepted = {
            "up-constant-step": NAMED["up-constant-step"][1],
            "up-le-constant": NAMED["up-le-constant"][1],
            "up-constant": with_entry("a", 100, loop_of("lt")),
            "not-equal-constant": with_entry("a", 100, loop_of("ne")),
            "signed-up-constant": with_entry("a", 100, loop_of("slt")),
            "down-to-zero": NAMED["down"][1],
            "down-constant-step": NAMED["down-constant-step"][1],
            "below-one": NAMED["add-of-minus-one-below-one"][1],
        }
        for name, blocks in accepted.items():
            with self.subTest(name):
                self.accepted(*self.loop_case(blocks))
        refused = {
            "limit-is-a-parameter": NAMED["up"][1],
            "limit-computed-before": NAMED["limit-computed-before"][1],
            "start-constant-limit-parameter": with_entry(0, "b", loop_of("lt")),
        }
        for name, blocks in refused.items():
            with self.subTest(name):
                self.refused(LOOP, *self.loop_case(blocks))

    def test_loops_refused_with_or_without_a_constant(self):
        """What ADR-536 does not prove is not proved here either."""
        for name, (width, blocks, rule) in NAMED.items():
            if rule is None:
                continue
            with self.subTest(name):
                self.refused(LOOP, *self.loop_case(blocks, width))

    def test_random_functions_the_profile_accepts_end(self):
        rng, accepted = random.Random(353), 0
        for case in range(CASES):
            for make in (random_loops, random_graph):
                blocks = make(rng)
                function, objects = loop_function(blocks, 4)
                try:
                    data = snapshot(*self.calling((function, True), objects, 4), 3)
                except X.XaxError:
                    continue  # not a program: a value used where it does not dominate
                record = self.verdict(data)
                if record is not None:
                    self.assertIn(b"XAX.BOUNDS.RESTRICTED", record, blocks)
                    continue
                accepted += 1
                for a in range(16):
                    for b in range(16):
                        self.assertIsNotNone(evaluate(blocks, 4, a, b, len(blocks) * 4096 + 1), (case, a, b, blocks))
        self.assertGreater(accepted, CASES // 10)

    def test_nested_loops(self):
        def nest(inner_limit, outer_limit):
            return [("ww", ["const 0"], "br 1 n0 p0"),
                    ("ww", [f"const {outer_limit}", "lt p0 n0", "const 0"], "cbr n1 | 2 n2 p0 p1 | 4 p0"),
                    ("www", [f"const {inner_limit}", "lt p0 n0"], "cbr n1 | 3 p0 p1 p2 | 5 p1 p2"),
                    ("www", ["const 1", "add p0 n0"], "br 2 n1 p1 p2"), ("w", [], "ret p0"),
                    ("ww", ["const 1", "add p0 n0"], "br 1 n1 p1")]
        self.accepted(*self.loop_case(nest(10, 20)))
        blocks = nest(10, 20)
        blocks[2] = ("www", ["lt p0 p1"], "cbr n0 | 3 p0 p1 p2 | 5 p1 p2")     # inner limit is the outer's parameter
        self.refused(LOOP, *self.loop_case(blocks))

    def test_termination_keeps_its_own_rule(self):
        blocks = NAMED["up"][1]
        function, objects = loop_function(blocks, 8)
        entry, objects = self.calling((function, True), objects, 8)
        self.assertIsNone(self.verdict(snapshot(entry, objects + [carrier()], 1, members=(carrier(),))))
        record = self.verdict(snapshot(entry, objects + [carrier()], 3, members=(carrier(),)))
        self.assertIn(LOOP, record)

    # -- the second bound form: a checked access to a fixed-extent view on every iteration ----------------------------
    def walk(self, width=64, step=1, shift=0, every=True, access=True, nonzero=False):
        """``i = 0; while view[i] != 0: i += step`` over a 4096-byte view."""
        word = bits_type(width)
        program = Program()
        program.graph.track(*self.allocation_types(), word, bits_type(1), B8)
        first = program.block(PROCESS, MEMORY)
        head = program.block(PROCESS, API.bytes_rw, heap_view_type(4096), MEMORY, word)
        latch = program.block(PROCESS, API.bytes_rw, heap_view_type(4096), MEMORY, word)
        done = program.block(PROCESS, API.bytes_rw, heap_view_type(4096), MEMORY, word)
        process, memory = first.params
        pointer, view, memory = self.allocate(first, memory)
        first.br(head, process, pointer, view, memory, first.const(word, 0))
        p, ptr, v, m, i = head.params
        offset = i if not shift else head.op1(Operation.ADD_WRAP, (i, head.const(word, shift)), word)
        if not every:
            guard = program.block(PROCESS, API.bytes_rw, heap_view_type(4096), MEMORY, word)
            odd = head.op1(Operation.INT_COMPARE, (i, head.const(word, 5)), bits_type(1), attributes=(3,))
            head.cbr(odd, guard, (p, ptr, v, m, i), latch, (p, ptr, v, m, i))
            gp, gptr, gv, gm, gi = guard.params
            byte, gm = guard.op(Operation.CHECKED_LOAD_BITS_LE, (gptr, gi, gm), (B8, MEMORY), attributes=(1, 1))
            zero = guard.op1(Operation.INT_COMPARE, (byte, guard.const(B8, 0)), bits_type(1), attributes=(1,))
            guard.cbr(zero, done, (gp, gptr, gv, gm, gi), latch, (gp, gptr, gv, gm, gi))
        elif access:
            byte, m = head.op(Operation.CHECKED_LOAD_BITS_LE, (ptr, offset, m), (B8, MEMORY), attributes=(1, 1))
            zero = head.op1(Operation.INT_COMPARE, (byte, head.const(B8, 0)), bits_type(1), attributes=(2 if nonzero else 1,))
            head.cbr(zero, done, (p, ptr, v, m, i), latch, (p, ptr, v, m, i))
        else:
            # the exit does not depend on the counter: the byte at offset 0
            byte, m = head.op(Operation.CHECKED_LOAD_BITS_LE, (ptr, head.const(word, 0), m), (B8, MEMORY), attributes=(1, 1))
            zero = head.op1(Operation.INT_COMPARE, (byte, head.const(B8, 0)), bits_type(1), attributes=(1,))
            head.cbr(zero, done, (p, ptr, v, m, i), latch, (p, ptr, v, m, i))
        p, ptr, v, m, i = latch.params
        latch.br(head, p, ptr, v, m, latch.op1(Operation.ADD_WRAP, (i, latch.const(word, step)), word))
        p, ptr, v, m, i = done.params
        m = self.release(done, ptr, v, m)
        program.exit(done, done.const(B32, 0), p, m)
        return program.entry(MEMORY), [*program.graph.objects.values(), *self.allocation_types()]

    def test_view_walk(self):
        self.accepted(*self.walk())
        self.accepted(*self.walk(step=8))
        self.accepted(*self.walk(step=1 << 32))
        self.accepted(*self.walk(step=(1 << 64) - 1))
        self.refused(LOOP, *self.walk(step=(1 << 32) + 1))
        self.refused(LOOP, *self.walk(width=32))
        self.refused(LOOP, *self.walk(step=0))
        self.refused(LOOP, *self.walk(shift=1))
        self.refused(LOOP, *self.walk(access=False))
        self.refused(LOOP, *self.walk(every=False))

    # -- handler entries (§7.4) -------------------------------------------------------------------------------------
    def test_handler_graphs_are_checked(self):
        """A handler that a board entry contract names is a graph of the store like any other.  The native compiler builds no
        board image; the reference checks the entry contract, and the profile checks the handler's graph."""
        from benchmarks.aarch64_virt_board import _op, build_board_program
        from xax_board import DEVICE, GICC_IAR
        from xax_structured import Proc

        reader, entry, handler, board = build_board_program()
        objects = [item for item in reader.objects() if item.kind not in (Kind.MODULE, Kind.PROGRAM_ROOT)]
        X.validate_handler_entry(reader, handler.cid, board, 1)
        for level in (1, 3):
            self.assertIsNone(self.verdict(snapshot(entry, objects, level, members=(handler, board), target=board)), level)

        proc = Proc((("dev", DEVICE),))
        proc.let("n", B32, _op(proc, board, GICC_IAR, result=B32))

        def drain(loop):
            loop["n"] = _op(loop, board, GICC_IAR, result=B32)
        proc.while_(lambda loop: loop.cmp(X.IntCompare.NE, loop["n"], 1023), drain)      # ends when the device says so
        proc.ret(proc["dev"])
        spinning = proc.function((DEVICE,))
        objects += [*proc.graph.objects.values(), spinning]
        self.assertIsNone(self.verdict(snapshot(entry, objects, 1, members=(spinning, board), target=board)))
        record = self.verdict(snapshot(entry, objects, 3, members=(spinning, board), target=board))
        self.assertIsNotNone(record)
        self.assertIn(LOOP, record)

    # -- builds ---------------------------------------------------------------------------------------------------------
    @unittest.skipUnless(LINUX, "the executables are Linux x86-64")
    def test_the_profile_changes_no_code(self):
        for name, (entry, objects) in {
            "walk": self.walk(),
            "count": self.loop_case(NAMED["up-constant-step"][1]),
        }.items():
            with self.subTest(name):
                images = []
                for level in (1, 3):
                    status, (image, _) = self.run_compiler("build", snapshot(entry, objects, level), "image", "provenance")
                    self.assertEqual(status, 0, (level, image))
                    images.append(image)
                self.assertEqual(*images)
                path = self.work / "program"
                path.write_bytes(images[1])
                path.chmod(0o755)
                self.assertGreaterEqual(subprocess.run([path], timeout=30).returncode, 0)
        # the view form's bound is the trap: a walk that leaves the view ends there, at the top and below zero
        for step in (1, (1 << 64) - 1):
            status, (image, _) = self.run_compiler("build", snapshot(*self.walk(step=step, nonzero=True), 3), "image", "provenance")
            self.assertEqual(status, 0, image)
            path = self.work / "program"
            path.write_bytes(image)
            path.chmod(0o755)
            self.assertLess(subprocess.run([path], timeout=30).returncode, 0, step)
        status, (record, _) = self.run_compiler("build", snapshot(*self.loop_case(NAMED["up"][1]), 3), "image", "provenance")
        self.assertEqual(status, 1)
        self.assertIn(LOOP, record)


if __name__ == "__main__":
    unittest.main()
