"""ADR-547 step 2: the budget profile ``xax-budget-v1``, declared by a module member of the store.

While a store declares it, every graph outside the budget library (``stdlib/xax.budget.xax``) makes only direct calls,
passes the budget pointer only to direct calls, calls the library's ``step`` on every cycle and, when it calls a
function outside the library, in its entry block.  The limits for steps,
heap bytes and output bytes are three words the host gives on file descriptor 3; exceeding one ends the program with
status 120, 121 or 122.  The rules are the native compiler's; this file states programs with the reference.  The pinned
seed of a release before 0062 does not have the profile, so the tests then skip; ``XAXC`` names another compiler.
"""

from __future__ import annotations

import os
import struct
import subprocess
import unittest
from pathlib import Path

import xax_compiler as X
from xax_compiler import Kind, Operation, Permission, SemanticObject, bits_type, heap_view_type, pointer_type, uleb
from xax_build import ArtifactKind, build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy
from xax_graph_builder import GraphBuilder

import test_native_restricted as restricted  # its class is not imported: pytest would run it again
from test_native_restricted import API, B32, B64, COMPILER, LINUX, MEMORY, PINNED, PROCESS, pure
from xax_selfhost_seed import SEED_PATH

B1, B8 = bits_type(1), bits_type(8)
STORE = Path(__file__).parents[1] / "stdlib" / "xax.budget.xax"
BLOCK = 65536
STATE = pointer_type(B64, Permission.READ_WRITE, 4096, space=2)
BYTES = pointer_type(B8, Permission.READ_WRITE, 1, space=2)
V_STATE, V_BLOCK = heap_view_type(4096), heap_view_type(BLOCK)
FIRST_RELEASE = 62
ROW = 12                # words of a function row of the size report


def library(path=STORE):
    """The store's objects and its exports, told apart by their parameter and result counts."""
    reader = X.StoreReader(path.read_bytes())
    objects = {item.cid: item for item in reader.objects()}
    shapes = {(1, 4): "start", (4, 4): "step", (4, 7): "block", (7, 4): "release", (8, 7): "write",
              (5, 1): "exit", (4, 5): "enter"}
    exports = {}
    for item in objects.values():
        if item.kind == Kind.FUNCTION:
            _graph, parameters, results = X._decode_function_interface(item, objects.__getitem__)
            exports[shapes[len(parameters), len(results)]] = item
    return exports, [item for item in objects.values() if item.kind not in (Kind.PACKAGE, Kind.PROGRAM_ROOT, Kind.MODULE)]


LIB, OBJECTS = library() if STORE.exists() else ({}, [])
TYPES = {"proc": PROCESS, "ps": STATE, "vs": V_STATE, "sm": MEMORY, "ma": MEMORY, "mb": MEMORY,
         "pa": BYTES, "va": V_BLOCK, "pb": BYTES, "vb": V_BLOCK}


class Program:
    """A process entry: ``budget.start``, what the test adds, ``budget.exit``."""

    def __init__(self, memories=0):
        self.graph = GraphBuilder()
        self.graph.track(*API.types, *API.symbols, *TYPES.values(), B1, B8, B32, B64)
        self.objects = []
        self.parameters = (PROCESS, *(MEMORY,) * memories)
        self.at = self.graph.block(*self.parameters)
        proc, *self.memory = self.at.params
        self.env = {"proc": proc}
        self.call("start", "proc", "ps vs sm proc")

    def call(self, name, inputs, outputs, extra=()):
        names = outputs.split()
        values = self.at.op(Operation.CALL_DIRECT, (*(self.env[n] for n in inputs.split()), *extra),
                            tuple(TYPES[n] for n in names), entity=LIB[name])
        self.env.update(zip(names, values))

    def step(self):
        self.call("step", "ps vs sm proc", "ps vs sm proc")

    def allocate(self, block="a"):
        self.call("block", "ps vs sm proc", f"ps vs sm p{block} v{block} m{block} proc")

    def release(self, block="a"):
        self.call("release", f"ps vs sm p{block} v{block} m{block} proc", "ps vs sm proc")
        del self.env["p" + block], self.env["v" + block], self.env["m" + block]

    def write(self, count, block="a"):
        n = self.at.const(B64, count)
        names = f"ps vs sm p{block} v{block} m{block} proc".split()
        inputs = [self.env[x] for x in names[:-1]] + [n, self.env["proc"]]
        values = self.at.op(Operation.CALL_DIRECT, tuple(inputs), tuple(TYPES[x] for x in names), entity=LIB["write"])
        self.env.update(zip(names, values))

    # -- control ------------------------------------------------------------------------------------------------------
    def new(self, *extra):
        """A block whose parameters are every live value, then ``extra``."""
        names = list(self.env)
        block = self.graph.block(*(TYPES[n] for n in names), *extra)
        return block, names

    def args(self, names):
        return tuple(self.env[n] for n in names)

    def enter(self, target):
        block, names = target
        self.at = block
        self.env = dict(zip(names, block.params))
        return block.params[len(names):]

    def jump(self, target, *extra):
        self.at.br(target[0], *self.args(target[1]), *extra)

    def branch(self, condition, yes, no, yes_extra=(), no_extra=()):
        self.at.cbr(condition, yes[0], (*self.args(yes[1]), *yes_extra), no[0], (*self.args(no[1]), *no_extra))

    def below(self, value, limit):
        return self.at.op1(Operation.INT_COMPARE, (value, self.at.const(B64, limit)), B1,
                           attributes=(X.IntCompare.ULT,))

    def loop(self, count, body):
        """``body(self)`` ``count`` times in one loop; whatever charges it makes are the body's."""
        head, done = self.new(B64), self.new()
        self.jump(head, self.at.const(B64, 0))
        (index,) = self.enter(head)
        saved = index
        body(self)
        if self.at is not head[0]:
            raise ValueError("body must leave the loop block open")
        following = self.at.op1(Operation.ADD_WRAP, (saved, self.at.const(B64, 1)), B64)
        self.branch(self.below(following, count), head, done, yes_extra=(following,))
        self.enter(done)

    def finish(self, status=0):
        code = self.at.const(B32, status)
        proc = self.at.op1(Operation.CALL_DIRECT, (self.env["ps"], self.env["vs"], self.env["sm"], code, self.env["proc"]),
                           PROCESS, entity=LIB["exit"])
        self.at.ret(self.at.const(B32, 0), proc, *self.memory)

    def entry(self):
        entry = self.graph.function(self.parameters, (B32, *self.parameters))
        return entry, [*self.graph.objects.values(), *self.objects, *OBJECTS]


def tree(levels, branch_only=False):
    """``f(ps, vs, sm, proc)``: ``levels`` functions that each charge in the entry block and call the next one twice,
    over an empty leaf.  With ``branch_only`` the charge is not in the entry block."""
    types = (STATE, V_STATE, MEMORY, PROCESS)
    graph = GraphBuilder()
    graph.track(*API.types, STATE, V_STATE, B1, B64)
    leaf = graph.block(*types)
    leaf.ret(*leaf.params)
    function = graph.function(types, types)
    everything = [*graph.objects.values()]
    for _ in range(levels):
        graph = GraphBuilder()
        graph.track(*API.types, STATE, V_STATE, B1, B64, function)
        block = graph.block(*types)
        values = block.params
        if branch_only:
            after = graph.block(*types)
            block.br(after, *values)
            block, values = after, after.params
        values = block.op(Operation.CALL_DIRECT, values, types, entity=function)
        values = block.op(Operation.CALL_DIRECT, values, types, entity=function)
        values = block.op(Operation.CALL_DIRECT, values, types, entity=LIB["step"])
        block.ret(*values)
        function = graph.function(types, types)
        everything += graph.objects.values()
    return function, everything


def calling(function):
    """A ``fill`` part: one call of ``function`` with the budget values."""
    def fill(p):
        values = p.at.op(Operation.CALL_DIRECT, p.args(("ps", "vs", "sm", "proc")), (STATE, V_STATE, MEMORY, PROCESS),
                         entity=function)
        p.env.update(zip(("ps", "vs", "sm", "proc"), values))

    return fill


def program(fill, memories=0):
    built = Program(memories)
    fill(built)
    built.finish()
    return built.entry()


def request(entry, objects, members=(), target=None, resolved=False):
    """An unresolved build request for ``entry``.  The reference cannot state calls that take a memory effect and give a
    new view (``block``, ``release``), so the native ``resolve`` makes the snapshot.  With ``resolved`` the reference makes
    one, for a program without them."""
    target = target or X.x86_64_linux_exec_target()
    module = X.object_with_refs(Kind.MODULE, (entry, *members))
    app = package(b"app", (module,), build_entries=((b"image", entry),))
    profile, policy = build_profile(), trust_policy()
    requested = build_request(app, b"image", target, profile, requested_artifacts=(ArtifactKind.NATIVE_IMAGE,))
    have = {item.cid: item for item in (*objects, *API.types, *API.symbols, entry, *members, module, app, target, profile,
                                        policy, requested)}
    reached, pending = {}, [requested.cid]
    while pending:
        cid = pending.pop()
        if cid not in reached:
            reached[cid] = have[cid]
            pending.extend(have[cid].references)
    if resolved:
        everything = (*reached.values(), policy)     # the snapshot refers to it; the request does not
        return snapshot_store(resolve_packages(requested, everything, policy, b"resolver-v1"), everything).data
    return X.write_store(requested.cid, tuple(reached.values()))


def carrier(identity=b"xax-budget-v1", references=()):
    return SemanticObject.create(Kind.TARGET, uleb(len(identity)) + identity, references)


def walker(charge, count=3):
    """``charge``: True for the library's ``step``, a function to call in its place, or False."""
    """``walk(ps, vs, sm, proc) -> (ps, vs, sm, proc)`` with one loop of ``count`` turns."""
    graph = GraphBuilder()
    graph.track(*API.types, STATE, V_STATE, B1, B32, B64)
    types = (STATE, V_STATE, MEMORY, PROCESS)
    start, head, done = graph.block(*types), graph.block(*types, B64), graph.block(*types)
    start.br(head, *start.params, start.const(B64, 0))
    ps, vs, sm, proc, index = head.params
    if charge:
        step = LIB["step"] if charge is True else charge
        ps, vs, sm, proc = head.op(Operation.CALL_DIRECT, (ps, vs, sm, proc), types, entity=step)
    following = head.op1(Operation.ADD_WRAP, (index, head.const(B64, 1)), B64)
    again = head.op1(Operation.INT_COMPARE, (following, head.const(B64, count)), B1, attributes=(X.IntCompare.ULT,))
    head.cbr(again, head, (ps, vs, sm, proc, following), done, (ps, vs, sm, proc))
    done.ret(*done.params)
    function = graph.function(types, types)
    return function, list(graph.objects.values())


@unittest.skipIf("XAXC" not in os.environ and PINNED < FIRST_RELEASE,
                 "NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the profile")
class BudgetProfileTests(unittest.TestCase):
    setUp, tearDown = restricted.RestrictedProfileTests.setUp, restricted.RestrictedProfileTests.tearDown
    run_compiler = restricted.RestrictedProfileTests.run_compiler
    verdict = restricted.RestrictedProfileTests.verdict

    def store(self, entry, objects, member=None, target=None):
        member = member or carrier()
        return request(entry, [*objects, member], members=(member,), target=target)

    def accepted(self, entry, objects, member=None):
        record = self.verdict(self.store(entry, objects, member))
        self.assertIsNone(record, record)

    def refused(self, rule, entry, objects, member=None):
        """Accepted without the carrier, refused with it for ``rule``."""
        plain = self.verdict(request(entry, objects))
        self.assertIsNone(plain, ("without the carrier", plain))
        record = self.verdict(self.store(entry, objects, member))
        self.assertIsNotNone(record, rule)
        self.assertIn(b"XAX.BUDGET", record)
        self.assertIn(rule, record)

    def binary(self, fill_or_pair, target=None):
        entry, objects = program(fill_or_pair) if callable(fill_or_pair) else fill_or_pair
        status, (data,) = self.run_compiler("resolve", self.store(entry, objects, target=target), "snapshot")
        self.assertEqual(status, 0, data and data[:200])
        status, (image, _provenance) = self.run_compiler("build", data, "image", "provenance")
        self.assertEqual(status, 0, image and image[:200])
        path = self.work / "image"
        path.chmod(0o755)
        return path

    def run_with(self, image, steps=1000, heap=1 << 20, output=1 << 20, raw=None):
        limits = self.work / "limits"
        limits.write_bytes(struct.pack("<3Q", steps, heap, output) if raw is None else raw)
        done = subprocess.run(["sh", "-c", 'exec "$0" 3<"$1"', str(image), str(limits)], capture_output=True, timeout=60)
        return done.returncode, done.stdout

    # -- accepted and run ---------------------------------------------------------------------------------------------
    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_step_limit(self):
        image = self.binary(lambda p: p.loop(5, Program.step))
        for steps, status in ((4, 120), (5, 0), (6, 0), (0, 120), (2**64 - 1, 0)):
            self.assertEqual(self.run_with(image, steps=steps)[0], status, steps)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_heap_limit(self):
        def two(p):
            p.allocate("a")
            p.allocate("b")
            p.release("b")
            p.release("a")

        def again(p):
            for _ in range(3):
                p.allocate("a")
                p.release("a")

        image = self.binary(two)
        for heap, status in ((2 * BLOCK - 1, 121), (2 * BLOCK, 0), (2 * BLOCK + 1, 0), (0, 121), (2**64 - 1, 0)):
            self.assertEqual(self.run_with(image, heap=heap)[0], status, heap)
        image = self.binary(again)
        self.assertEqual(self.run_with(image, heap=BLOCK)[0], 0)
        self.assertEqual(self.run_with(image, heap=BLOCK - 1)[0], 121)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_output_limit(self):
        def twice(p):
            p.allocate()
            p.write(4)
            p.write(6)
            p.release()

        image = self.binary(twice)
        self.assertEqual(self.run_with(image, output=9), (122, bytes(4)))
        self.assertEqual(self.run_with(image, output=10), (0, bytes(10)))
        self.assertEqual(self.run_with(image, output=11), (0, bytes(10)))

        def large(p):
            p.allocate()
            p.write(BLOCK + 1)
            p.release()

        self.assertEqual(self.run_with(self.binary(large)), (123, b""))

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_limits_come_from_the_host(self):
        image = self.binary(lambda p: p.step())
        self.assertEqual(self.run_with(image)[0], 0)
        self.assertEqual(self.run_with(image, raw=bytes(23))[0], 123)
        self.assertEqual(self.run_with(image, raw=b"")[0], 123)
        self.assertEqual(subprocess.run([str(image)], capture_output=True, timeout=60).returncode, 123)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_reserved_statuses_are_not_the_programs(self):
        for status in (7, 119, 124):
            built = Program()
            built.finish(status)
            self.assertEqual(self.run_with(self.binary(built.entry()))[0], status)
        for status in (120, 121, 122, 123):
            built = Program()
            built.finish(status)
            self.assertLess(self.run_with(self.binary(built.entry()))[0], 0, status)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_reserved_statuses_after_the_kernel_truncates(self):
        for status in (256 + 120, 256 + 123, 0xFFFFFF79, 0x10000 + 122):
            built = Program()
            built.finish(status)
            self.assertLess(self.run_with(self.binary(built.entry()))[0], 0, hex(status))
        built = Program()
        built.finish(256 + 7)
        self.assertEqual(self.run_with(self.binary(built.entry()))[0], 7)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_return_without_exit_is_not_a_budget_status(self):
        graph = GraphBuilder()
        graph.track(B32, PROCESS)
        block = graph.block(PROCESS)
        block.ret(block.const(B32, 120), block.params[0])
        entry = graph.function((PROCESS,), (B32, PROCESS))
        image = self.binary((entry, [*graph.objects.values()]))
        self.assertLess(self.run_with(image)[0], 0)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_second_start(self):
        def again(p):
            held = {n: p.env[n] for n in ("ps", "vs", "sm")}
            p.call("start", "proc", "ps vs sm proc")
            second = {n: p.env[n] for n in ("ps", "vs", "sm")}
            p.env.update(held)
            p.env["proc"] = p.at.op1(Operation.CALL_DIRECT, (second["ps"], second["vs"], second["sm"],
                                                             p.at.const(B32, 0), p.env["proc"]), PROCESS, entity=LIB["exit"])

        self.assertEqual(self.run_with(self.binary(again))[0], 123)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_zero_limits(self):
        def nothing(p):
            p.allocate()
            p.write(0)
            p.release()

        image = self.binary(nothing)
        self.assertEqual(self.run_with(image, steps=0, output=0), (0, b""))
        self.assertEqual(self.run_with(image, heap=0), (121, b""))

        def one(p):
            p.allocate()
            p.write(1)
            p.release()

        image = self.binary(one)
        self.assertEqual(self.run_with(image, output=0), (122, b""))
        self.assertEqual(self.run_with(image, output=2**64 - 1), (0, bytes(1)))

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_charged_loop_in_a_called_function(self):
        walk, more = walker(charge=True)

        def fill(p):
            p.step()
            calling(walk)(p)

        entry, objects = program(fill)
        image = self.binary((entry, [*objects, *more, walk]))
        self.assertEqual(self.run_with(image, steps=3)[0], 120)
        self.assertEqual(self.run_with(image, steps=4)[0], 0)

    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_calls_are_charged(self):
        """Three levels that double: 7 charges in them and 1 in the process entry."""
        function, more = tree(3)

        def fill(p):
            p.step()
            calling(function)(p)

        entry, objects = program(fill)
        image = self.binary((entry, [*objects, *more, function]))
        for steps, status in ((7, 120), (8, 0), (9, 0)):
            self.assertEqual(self.run_with(image, steps=steps)[0], status, steps)

    def test_irreducible_cycle_with_charges(self):
        entry, objects = program(lambda p: self.irreducible(p, charged=("left", "right")))
        self.accepted(entry, objects)

    @unittest.skipUnless(LINUX and Path("/lib64/ld-linux-x86-64.so.2").exists(), "needs the glibc loader")
    def test_the_dynamic_executable(self):
        """The other accepted target: the same limits, and an entry that returns gives no budget status either."""
        target = X.x86_64_linux_dynamic_exec_target()

        def work(p):
            p.allocate()
            p.loop(3, Program.step)
            p.write(5)
            p.release()

        image = self.binary(work, target)
        self.assertEqual(self.run_with(image), (0, bytes(5)))
        for limits, status in ((dict(steps=2), 120), (dict(heap=BLOCK - 1), 121), (dict(output=4), 122)):
            self.assertEqual(self.run_with(image, **limits)[0], status, limits)
        graph = GraphBuilder()
        graph.track(B32, PROCESS)
        block = graph.block(PROCESS)
        block.ret(block.const(B32, 120), block.params[0])
        entry = graph.function((PROCESS,), (B32, PROCESS))
        status = self.run_with(self.binary((entry, [*graph.objects.values()]), target))[0]
        self.assertNotIn(status, (120, 121, 122, 123))

    # -- refused: cycles ----------------------------------------------------------------------------------------------
    def irreducible(self, p, charged):
        """Two blocks that form one cycle entered at either; each runs ``step`` when it is named in ``charged``."""
        left, right, done = p.new(B64), p.new(B64), p.new()
        p.branch(p.below(p.at.const(B64, 1), 2), left, right, yes_extra=(p.at.const(B64, 0),),
                 no_extra=(p.at.const(B64, 0),))
        for name, block, other in (("left", left, right), ("right", right, left)):
            (index,) = p.enter(block)
            if name in charged:
                p.step()
            following = p.at.op1(Operation.ADD_WRAP, (index, p.at.const(B64, 1)), B64)
            p.branch(p.below(following, 4), other, done, yes_extra=(following,))
        p.enter(done)

    def test_cycle_needs_a_charge(self):
        entry, objects = program(lambda p: p.loop(5, lambda q: None))     # a proven loop still needs one
        self.refused(b"BUDGET-CYCLE", entry, objects)
        entry, objects = program(lambda p: self.irreducible(p, charged=()))
        self.refused(b"BUDGET-CYCLE", entry, objects)

    def test_charge_on_one_path_only(self):
        def fill(p):
            head, yes, no, tail, done = (p.new(B64), p.new(B64), p.new(B64), p.new(B64), p.new())
            p.jump(head, p.at.const(B64, 0))
            (index,) = p.enter(head)
            p.branch(p.below(index, 2), yes, no, yes_extra=(index,), no_extra=(index,))
            (index,) = p.enter(yes)
            p.step()
            p.jump(tail, index)
            (index,) = p.enter(no)
            p.jump(tail, index)
            (index,) = p.enter(tail)
            following = p.at.op1(Operation.ADD_WRAP, (index, p.at.const(B64, 1)), B64)
            p.branch(p.below(following, 4), head, done, yes_extra=(following,))
            p.enter(done)

        self.refused(b"BUDGET-CYCLE", *program(fill))

    def test_uncharged_loop_behind_a_charge(self):
        def fill(p):
            p.step()
            p.loop(3, lambda q: None)

        self.refused(b"BUDGET-CYCLE", *program(fill))

        def nested(p):
            def outer(q):
                q.step()

            p.loop(3, outer)
            p.loop(3, lambda q: None)

        self.refused(b"BUDGET-CYCLE", *program(nested))

    def test_uncharged_loop_in_a_called_function(self):
        walk, more = walker(charge=False)
        built = Program()
        built.step()
        values = built.at.op(Operation.CALL_DIRECT, built.args(("ps", "vs", "sm", "proc")),
                             (STATE, V_STATE, MEMORY, PROCESS), entity=walk)
        built.env.update(zip(("ps", "vs", "sm", "proc"), values))
        built.finish()
        entry, objects = built.entry()
        self.refused(b"BUDGET-CYCLE", entry, [*objects, *more, walk])

    def test_a_charge_behind_a_branch_never_taken_charges_nothing(self):
        """The only ``step`` of the loop stands behind a condition that is false on every turn."""
        def fill(p):
            head, never, tail, done = p.new(B64), p.new(B64), p.new(B64), p.new()
            p.jump(head, p.at.const(B64, 0))
            (index,) = p.enter(head)
            p.branch(p.below(index, 0), never, tail, yes_extra=(index,), no_extra=(index,))
            (index,) = p.enter(never)
            p.step()
            p.jump(tail, index)
            (index,) = p.enter(tail)
            following = p.at.op1(Operation.ADD_WRAP, (index, p.at.const(B64, 1)), B64)
            p.branch(p.below(following, 3), head, done, yes_extra=(following,))
            p.enter(done)

        self.refused(b"BUDGET-CYCLE", *program(fill))

    def test_a_block_that_no_path_reaches_cannot_charge(self):
        """The view rules refuse a ``step`` there, with or without the carrier."""
        def fill(p):
            head, done, dead = p.new(B64), p.new(), p.new(B64)
            p.jump(head, p.at.const(B64, 0))
            (index,) = p.enter(head)
            following = p.at.op1(Operation.ADD_WRAP, (index, p.at.const(B64, 1)), B64)
            p.branch(p.below(following, 3), head, done, yes_extra=(following,))
            (index,) = p.enter(dead)
            p.step()
            p.jump(head, index)
            p.enter(done)

        self.not_accepted(fill)

    def test_a_step_of_the_programs_own_is_no_charge(self):
        types = (STATE, V_STATE, MEMORY, PROCESS)
        graph = GraphBuilder()
        graph.track(*API.types, STATE, V_STATE)
        block = graph.block(*types)
        block.ret(*block.params)
        fake = graph.function(types, types)
        walk, more = walker(charge=fake)

        def fill(p):
            p.step()
            calling(walk)(p)

        entry, objects = program(fill)
        self.refused(b"BUDGET-CYCLE", entry, [*objects, *more, *graph.objects.values(), fake, walk])

    def test_a_call_needs_a_charge_in_the_entry_block(self):
        walk, more = walker(charge=True)
        entry, objects = program(calling(walk))     # the process entry
        self.refused(b"BUDGET-CALL", entry, [*objects, *more, walk])
        function, more = tree(1, branch_only=True)  # a called function, charged after its first block

        def fill(p):
            p.step()
            calling(function)(p)

        entry, objects = program(fill)
        self.refused(b"BUDGET-CALL", entry, [*objects, *more, function])

    def test_resolve_and_build_refuse_too(self):
        entry, objects = program(lambda p: p.loop(5, lambda q: None))
        status, (record,) = self.run_compiler("resolve", self.store(entry, objects), "snapshot")
        self.assertEqual(status, 1)
        self.assertIn(b"BUDGET-CYCLE", record)
        member = carrier()
        snapshot = request(entry, [*objects, member], members=(member,), resolved=True)
        self.assertIn(b"BUDGET-CYCLE", self.verdict(snapshot) or b"")
        self.assertEqual(self.run_compiler("build", snapshot, "image", "provenance")[0], 1)
        plain = request(entry, objects, resolved=True)
        self.assertEqual(self.run_compiler("build", plain, "image", "provenance")[0], 0)

    @unittest.skipUnless(LINUX and PINNED < FIRST_RELEASE, "needs a pinned Linux seed that predates the profile")
    def test_snapshot_of_a_compiler_without_the_rule(self):
        """The pinned compiler resolves the store; this one refuses its snapshot."""
        def fill(p):
            p.allocate()
            p.loop(3, lambda q: None)
            p.release()

        data = self.store(*program(fill))
        store, out = self.work / "old.xax", self.work / "old.snapshot"
        store.write_bytes(data)
        self.assertEqual(subprocess.run([SEED_PATH, "resolve", store, out], timeout=600).returncode, 0)
        self.assertIn(b"BUDGET-CYCLE", self.verdict(out.read_bytes()) or b"")
        self.assertEqual(self.run_compiler("build", out.read_bytes(), "image", "provenance")[0], 1)

    def test_edit_refuses_too(self):
        """The fourth command that checks a store: a change that leaves a rule broken is not written."""
        entry, objects = program(lambda p: p.loop(5, lambda q: None))
        status = []
        for data in (request(entry, objects), self.store(entry, objects)):
            (self.work / "edit.batch").write_bytes(b"")
            (self.work / "edit.in").write_bytes(data)
            out = self.work / "edit.out"
            out.unlink(missing_ok=True)
            done = subprocess.run([COMPILER, "edit", self.work / "edit.in", self.work / "edit.batch", out], timeout=600)
            status.append((done.returncode, out.read_bytes() if out.exists() else b""))
        self.assertEqual(status[0][0], 0, status[0][1][:200])
        self.assertEqual(status[1][0], 1, status[1][1][:200])
        self.assertIn(b"BUDGET-CYCLE", status[1][1])

    # -- refused: ways around the library -----------------------------------------------------------------------------
    def test_direct_system_call(self):
        def fill(p):
            p.env["proc"] = p.at.op1(Operation.CALL_FOREIGN, (p.at.const(B32, 0), p.env["proc"]), PROCESS,
                                     entity=API.exit_group)

        self.refused(b"BUDGET-OPERATION", *program(fill))

    def test_allocator_past_the_library(self):
        def fill(p):
            p.env["ma"] = p.memory[0]
            raw, owner, memory = p.at.op(Operation.CALL_FOREIGN, (p.at.const(B64, 4096), p.env["ma"]),
                                         (API.bytes_rw, API.heap_owner, MEMORY), entity=API.mmap_anonymous)
            pointer, view, p.env["ma"] = p.at.op(Operation.HEAP_VIEW, (raw, owner, memory),
                                                 (BYTES, heap_view_type(4096), MEMORY), attributes=(4096, 1))
            p.env["ma"] = p.at.op(Operation.CALL_FOREIGN, (pointer, view, p.env["ma"]), (B64, MEMORY),
                                  entity=API.munmap_view(API.bytes_rw, 4096))[1]
            p.memory[0] = p.env.pop("ma")

        self.refused(b"BUDGET-OPERATION", *program(fill, memories=1))

    def test_function_address(self):
        function, more = pure()
        address = X.call_interface_pointer_type((), (B32,))
        known = (address, X.call_interface_type((), (B32,)))

        def fill(p):
            p.graph.track(address, function)
            p.at.op1(Operation.FUNCTION_ADDRESS, (), address, entity=function)

        entry, objects = program(fill)
        self.refused(b"BUDGET-OPERATION", entry, [*objects, *more, *known, function])

    def test_indirect_call_through_a_given_pointer(self):
        pointer = X.function_pointer_type()
        contract = X.call_contract((), (B32,), may_return=True, may_trap=False)
        graph = GraphBuilder()
        graph.track(pointer, contract, B32, X.opaque_type(X.OpaqueKind.FUNCTION))
        block = graph.block(pointer)
        block.ret(block.op1(Operation.CALL_INDIRECT, (block.params[0],), B32, entity=contract))
        apply = graph.function((pointer,), (B32,))
        entry, objects = program(lambda p: None)
        plain = self.verdict(request(entry, [*objects, *graph.objects.values(), apply], members=(apply,)))
        self.assertIsNone(plain, plain)
        record = self.verdict(request(entry, [*objects, *graph.objects.values(), apply, carrier()], members=(apply, carrier())))
        self.assertIn(b"BUDGET-OPERATION", record or b"")

    def test_recursion(self):
        from benchmarks import bench_oi03_recursion as bench

        (g0, o0), (g1, o1) = bench.recursive_graph(0, 1), bench.recursive_graph(1, 0)
        members = [X.RecursionMember(g, (bench.B1, bench.B64), (bench.B64,)) for g in (g0, g1)]
        order = X.canonical_recursion_order(members, {o.cid: o for o in (bench.B1, bench.B64, *o0, *o1)}.__getitem__)
        group = X.recursion_group([members[i] for i in order])
        member = X.group_member_function(group, 0)

        def fill(p):
            p.graph.track(bench.B1)
            p.step()
            p.at.op1(Operation.CALL_DIRECT, (p.at.const(bench.B1, 0), p.at.const(B64, 3)), B64, entity=member)

        entry, objects = program(fill)
        self.refused(b"BUDGET-OPERATION", entry, [*objects, group, member, bench.B1, bench.B64, *o0, *o1])

    def test_a_changed_library_is_not_the_library(self):
        """The exemption is by graph identity: a ``step`` that takes nothing off the account is checked like the
        program, and its store operations are refused."""
        source = STORE.with_suffix(".batch").read_text()
        head, body = source.split("define @budget_step\n")
        body, tail = body.split("\nend\n", 1)
        changed = body.replace("constant 120 ->", "constant 119 ->")
        self.assertNotEqual(changed, body)
        def edit(store, batch):
            (self.work / "edit.batch").write_bytes(batch)
            out = self.work / "edit.xax"
            done = subprocess.run([COMPILER, "edit", store, self.work / "edit.batch", out], timeout=600)
            self.assertEqual(done.returncode, 0, out.read_bytes()[:200] if out.exists() else None)
            return out.read_bytes()

        allow = STORE.with_name("xax.budget.allow.batch").read_bytes()
        (self.work / "base.xax").write_bytes(edit(STORE.with_name("xax.sandbox.seccomp.xax"), allow))
        data = edit(self.work / "base.xax", f"{head}define @budget_step\n{changed}\nend\n{tail}".encode())
        path = self.work / "changed.xax"
        path.write_bytes(data)
        exports, objects = library(path)
        self.assertNotEqual(exports["step"].cid, LIB["step"].cid)
        # the same first node as the library's step and another identity: the exemption goes by the whole graph
        self.assertEqual(body.split("\n")[:3], source.split("define @budget_step\n")[1].split("\n")[:3])
        built = Program()
        built.call("step", "ps vs sm proc", "ps vs sm proc")
        values = built.at.op(Operation.CALL_DIRECT, built.args(("ps", "vs", "sm", "proc")),
                             (STATE, V_STATE, MEMORY, PROCESS), entity=exports["step"])
        built.env.update(zip(("ps", "vs", "sm", "proc"), values))
        built.finish()
        entry, mine = built.entry()
        seen = {item.cid for item in mine}
        self.refused(b"BUDGET-STATE", entry, [*mine, *(item for item in objects if item.cid not in seen)])

    # -- refused: the budget pointer ----------------------------------------------------------------------------------
    def test_budget_pointer_only_goes_to_direct_calls(self):
        def read(p):
            _value, p.env["sm"] = p.at.op(Operation.CHECKED_LOAD_BITS_LE, (p.env["ps"], p.at.const(B32, 0), p.env["sm"]),
                                          (B64, MEMORY), attributes=(8, 1))

        def refill(p):
            p.env["sm"] = p.at.op1(Operation.CHECKED_STORE_BITS_LE,
                                   (p.env["ps"], p.at.const(B32, 0), p.at.const(B64, 1000), p.env["sm"]), MEMORY,
                                   attributes=(8, 1))

        def weaken(p):
            weaker = pointer_type(B64, Permission.READ_WRITE, 8, space=2)
            p.graph.track(weaker)
            p.at.op1(Operation.POINTER_CAST, (p.env["ps"],), weaker)

        def address(p):
            p.at.op1(Operation.POINTER_ADDRESS, (p.env["ps"],), B64, attributes=(1,))

        for fill in (read, refill, weaken, address):
            with self.subTest(fill.__name__):
                self.refused(b"BUDGET-STATE", *program(fill))

    def test_budget_pointer_does_not_pass_as_another_type(self):
        weaker = pointer_type(B64, Permission.READ_WRITE, 8, space=2)

        def fill(p):
            p.graph.track(weaker)
            graph = GraphBuilder()
            graph.track(weaker, V_STATE, MEMORY)
            body = graph.block(weaker, V_STATE, MEMORY)
            body.ret(*body.params)
            function = graph.function((weaker, V_STATE, MEMORY), (weaker, V_STATE, MEMORY))
            p.objects += [*graph.objects.values(), function]
            p.at.op(Operation.CALL_DIRECT, p.args(("ps", "vs", "sm")), (weaker, V_STATE, MEMORY), entity=function)

        self.assertIsNotNone(self.verdict(self.store(*program(fill))))

    def test_budget_value_is_not_used_twice(self):
        def fill(p):
            stale = p.args(("ps", "vs", "sm", "proc"))
            p.step()
            p.at.op(Operation.CALL_DIRECT, stale, (STATE, V_STATE, MEMORY, PROCESS), entity=LIB["step"])

        self.assertIsNotNone(self.verdict(self.store(*program(fill))))

    def test_budget_pointer_is_not_made(self):
        def fill(p):
            p.allocate()
            p.at.op1(Operation.POINTER_CAST, (p.env["pa"],), STATE)
            p.release()

        self.not_accepted(fill)

    # -- refused by the language's own view rules, which the limits rest on ---------------------------------------------
    def not_accepted(self, fill):
        """Rejected with a record, or declined: either way nothing is built."""
        status, _ = self.run_compiler("verify", self.store(*program(fill)), "record")
        self.assertIn(status, (1, 2))

    def test_release_needs_the_base_of_the_block(self):
        def offset(p):
            p.allocate()
            p.env["pa"] = p.at.op1(Operation.ADDRESS_OFFSET, (p.env["pa"], p.at.const(B64, 4096)), BYTES)
            p.release()

        def other(p):
            p.allocate("a")
            p.allocate("b")
            p.env["pa"], p.env["pb"] = p.env["pb"], p.env["pa"]
            p.release("a")
            p.release("b")

        for fill in (offset, other):
            with self.subTest(fill.__name__):
                self.not_accepted(fill)

    def test_write_needs_the_base_of_the_block(self):
        def offset(p):
            p.allocate()
            held = p.env["pa"]
            p.env["pa"] = p.at.op1(Operation.ADDRESS_OFFSET, (held, p.at.const(B64, 4096)), BYTES)
            p.write(BLOCK)
            p.env["pa"] = held
            p.release()

        def other(p):
            p.allocate("a")
            p.allocate("b")
            p.env["pa"], p.env["pb"] = p.env["pb"], p.env["pa"]
            p.write(1, "a")
            p.env["pa"], p.env["pb"] = p.env["pb"], p.env["pa"]
            p.release("a")
            p.release("b")

        def state(p):
            p.allocate()
            held = p.env["pa"]
            p.env["pa"] = p.env["ps"]
            p.write(24)
            p.env["pa"] = held
            p.release()

        for fill in (offset, other, state):
            with self.subTest(fill.__name__):
                self.not_accepted(fill)

    def test_released_block_is_not_read(self):
        def fill(p):
            p.allocate()
            held = p.env["pa"]
            p.release()
            p.at.op(Operation.CHECKED_LOAD_BITS_LE, (held, p.at.const(B32, 0), p.env["sm"]), (B8, MEMORY),
                    attributes=(1, 1))

        self.not_accepted(fill)

    def test_block_is_released_once(self):
        def twice(p):
            p.allocate()
            held = {n: p.env[n] for n in ("pa", "va", "ma")}
            p.release()
            p.env.update(held)
            p.release()

        def split(p):
            p.allocate()
            one, two = p.at.op(Operation.RESOURCE_SPLIT, (p.env["va"],), (V_BLOCK, V_BLOCK))
            p.env["va"] = one
            p.release()

        def forged(p):
            p.allocate()
            real, p.env["va"] = p.env["va"], p.at.op1(Operation.RESOURCE_ACQUIRE, (), V_BLOCK)
            p.release()

        for fill in (twice, split, forged):
            with self.subTest(fill.__name__):
                self.not_accepted(fill)

    def test_entry_takes_no_block(self):
        """A release gives its block's bytes back, so no block may reach the program past ``block``.  The process entry is
        the one other way in: the compiler builds no entry that takes a pointer, and declines one that takes a view's
        token.  If it starts to accept the second, the profile needs a rule of its own."""
        types = (PROCESS, V_BLOCK)
        graph = GraphBuilder()
        graph.track(*API.types, *types, STATE, V_STATE, BYTES, B32, B64)
        at = graph.block(*types)
        proc, given = at.params
        ps, vs, sm, proc = at.op(Operation.CALL_DIRECT, (proc,), (STATE, V_STATE, MEMORY, PROCESS), entity=LIB["start"])
        ps, vs, sm, pb, vb, bm, proc = at.op(Operation.CALL_DIRECT, (ps, vs, sm, proc),
                                             (STATE, V_STATE, MEMORY, BYTES, V_BLOCK, MEMORY, PROCESS), entity=LIB["block"])
        ps, vs, sm, proc = at.op(Operation.CALL_DIRECT, (ps, vs, sm, pb, given, bm, proc),
                                 (STATE, V_STATE, MEMORY, PROCESS), entity=LIB["release"])
        proc = at.op1(Operation.CALL_DIRECT, (ps, vs, sm, at.const(B32, 0), proc), PROCESS, entity=LIB["exit"])
        at.ret(at.const(B32, 0), proc, vb)
        entry = graph.function(types, (B32, *types))
        status, _ = self.run_compiler("verify", self.store(entry, [*graph.objects.values(), *OBJECTS]), "record")
        self.assertIn(status, (1, 2))

    def test_entry_takes_no_budget_pointer(self):
        """Nor does the entry take the pointer to the account: such a program verifies as a function and is not built."""
        types = (PROCESS, STATE)
        graph = GraphBuilder()
        graph.track(*API.types, *types, B32)
        at = graph.block(*types)
        at.ret(at.const(B32, 0), at.params[0])
        entry = graph.function(types, (B32, PROCESS))
        status, (data,) = self.run_compiler("resolve", self.store(entry, [*graph.objects.values()]), "snapshot")
        if status == 0:
            status = self.run_compiler("build", data, "image", "provenance")[0]
        self.assertIn(status, (1, 2))

    def test_block_capacity(self):
        """A graph of 4,096 blocks is checked; one more is refused."""
        def chain(blocks):
            types = (STATE, V_STATE, MEMORY, PROCESS)
            graph = GraphBuilder()
            graph.track(*API.types, STATE, V_STATE)
            at = [graph.block(*types) for _ in range(blocks)]
            for block, following in zip(at, at[1:]):
                block.br(following, *block.params)
            at[-1].ret(*at[-1].params)
            function = graph.function(types, types)
            entry, objects = program(lambda p: (p.step(), calling(function)(p)))
            return entry, [*objects, *graph.objects.values(), function]

        self.accepted(*chain(4096))
        self.refused(b"BUDGET-CAPACITY", *chain(4097))

    # -- the target -------------------------------------------------------------------------------------------------
    def test_target(self):
        graph = GraphBuilder()
        graph.track(B32)
        block = graph.block()
        block.ret(block.const(B32, 1))
        entry = graph.function((), (B32,))
        objects = [*graph.objects.values()]
        others = (X.x86_64_windows_target, X.x86_64_views_target, X.x86_64_views_syscall_target,
                  X.x86_64_views_exec_target, X.x86_64_windows_general_target, X.x86_64_windows_pe_target,
                  X.wasm32_wasi_target, X.wasm32_browser_target, X.wasm32_target, X.jvm_classfile_general_target,
                  X.riscv64_baremetal_target, X.spirv_vulkan_compute_target, X.aarch64_baremetal_general_target,
                  X.aarch64_linux_exec_target, X.android_arm64_shared_general_target)
        for target in (make() for make in others):
            with self.subTest(target.body[1:40]):
                record = self.verdict(request(entry, [*objects, carrier()], members=(carrier(),), target=target))
                self.assertIn(b"BUDGET-TARGET", record or b"")
        windows = X.x86_64_windows_target()       # a snapshot names its target the same way
        record = self.verdict(request(entry, [*objects, carrier()], members=(carrier(),), target=windows, resolved=True))
        self.assertIn(b"BUDGET-TARGET", record or b"")
        for target in (X.x86_64_linux_exec_target(), X.x86_64_linux_dynamic_exec_target()):
            self.accepted_for(entry, objects, target)

    def accepted_for(self, entry, objects, target):
        record = self.verdict(request(entry, [*objects, carrier()], members=(carrier(),), target=target))
        self.assertIsNone(record, record)

    # -- isolation: the bounded stack and the sandbox at once -----------------------------------------------------------
    @unittest.skipUnless(LINUX, "runs a Linux x86-64 binary")
    def test_with_the_bounded_stack_and_the_sandbox(self):
        """Row 34: one program under the budget profile and the bounded stack, running behind the seccomp filter that the
        library's ``start`` installs."""
        stack = SemanticObject.create(Kind.TARGET, uleb(20) + b"xax-bounded-stack-v1")

        def fill(p):
            p.allocate()

            def body(q):
                q.step()
                q.write(BLOCK)

            p.loop(4, body)
            p.release()

        entry, objects = program(fill)
        members = (carrier(), stack)
        data = request(entry, [*objects, *members], members=members)
        status, (data,) = self.run_compiler("resolve", data, "snapshot")
        self.assertEqual(status, 0, data and data[:200])
        status, (image, _provenance, report) = self.run_compiler("build-report", data, "image", "provenance", "report")
        self.assertEqual(status, 0, image and image[:200])
        words = [int.from_bytes(report[k:k + 8], "little") for k in range(0, len(report), 8)]
        offset = int.from_bytes(image[24:32], "little") - 0x400000
        rows = [words[20 + ROW * k:20 + ROW * (k + 1)] for k in range(words[19])]
        row = next(r for r in rows if r[4] == offset)
        self.assertEqual(row[9], 1)                 # the entry has a stack bound
        path = self.work / "image"
        path.chmod(0o755)
        self.assertEqual(self.run_with(path, steps=3)[0], 120)
        self.assertEqual(self.run_with(path, output=4 * BLOCK - 1)[0], 122)
        self.assertEqual(self.run_with(path, heap=BLOCK - 1)[0], 121)
        # blocked on a full pipe, the process is behind a seccomp filter (mode 2)
        limits = self.work / "limits"
        limits.write_bytes(struct.pack("<3Q", 4, BLOCK, 4 * BLOCK))
        read_end, write_end = os.pipe()
        with open(limits, "rb") as given:
            child = os.posix_spawn(str(path), [str(path)], {}, file_actions=(
                (os.POSIX_SPAWN_DUP2, given.fileno(), 3), (os.POSIX_SPAWN_DUP2, write_end, 1)))
        os.close(write_end)
        try:
            first = os.read(read_end, 1)            # the program is past ``start`` and writing
            mode = [line for line in Path(f"/proc/{child}/status").read_text().split("\n") if line.startswith("Seccomp:")]
            total = len(first)
            while chunk := os.read(read_end, BLOCK):
                total += len(chunk)
        finally:
            os.close(read_end)
            _, waited = os.waitpid(child, 0)
        self.assertEqual(mode, ["Seccomp:\t2"])
        self.assertEqual((os.waitstatus_to_exitcode(waited), total), (0, 4 * BLOCK))

    # -- the carrier --------------------------------------------------------------------------------------------------
    def test_carrier(self):
        entry, objects = program(lambda p: p.loop(3, lambda q: None))
        self.assertIsNone(self.verdict(request(entry, objects)))
        other = carrier(b"xax-terminates-v1")
        self.assertIsNone(self.verdict(request(entry, [*objects, other], members=(other,))))
        for member in (carrier(b"xax-budget-v2"), carrier(b"xax-budget"), carrier(b"xax-budget-v10"),
                       carrier(references=(B64.cid,))):
            entry, objects = program(lambda p: p.step())
            record = self.verdict(self.store(entry, [*objects, B64], member))
            self.assertIsNotNone(record, member.body)
            self.assertIn(b"BUDGET-CARRIER", record)


if __name__ == "__main__":
    unittest.main()
