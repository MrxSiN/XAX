"""ADR-536 (issue #456): ``xaxc verify`` of a program that carries ``xax-terminates-v1``.

The rule is the native compiler's. This file states small functions in a tooling-only tuple form, builds their canonical
stores with the reference, and compares three things: the native verdict, what the reference verifier accepts without
the carrier, and what the function does.  Every accepted random function is run on every input of its width by the
small interpreter below (a run longer than the number of its states never ends), and some are compiled and run.
``XAXC`` names another compiler than the pinned seed; ``XAX_TERMINATION_CASES`` scales the random part.
"""

from __future__ import annotations

import operator
import os
import platform
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_compiler import Kind, Operation, SemanticObject, StoreReader, bits_type, object_with_refs, uleb, write_store
from xax_graph_builder import GraphBuilder
from xax_selfhost_seed import SEED_PATH

COMPILER = os.environ.get("XAXC", str(SEED_PATH))
CASES = int(os.environ.get("XAX_TERMINATION_CASES", "250"))
FIXTURES = Path(__file__).parents[1] / "bootstrap" / "evolution" / "native" / "0060"
LINUX = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")

COMPARE = {"eq": 1, "ne": 2, "lt": 3, "le": 4, "gt": 5, "ge": 6, "slt": 7, "sle": 8, "sgt": 9, "sge": 10}
OPERATIONS = {"add": Operation.ADD_WRAP, "sub": Operation.SUB_WRAP, "and": Operation.BIT_AND, "or": Operation.BIT_OR}


def carrier(identity=b"xax-terminates-v1"):
    return SemanticObject.create(Kind.TARGET, uleb(len(identity)) + identity)


# -- the tuple form -------------------------------------------------------------------------------------------------------
# A function is a list of blocks (parameter types, nodes, terminator).  Parameter types are "w" (the function's width)
# or "b" (bits<1>).  A value is "p0", "n0", or "1.p0" for a value of block 1.  A node is a string "op a b".  A
# terminator is "br 1 a b", "cbr c | 1 a | 2" or "ret a".  Block 0 is the entry and takes two "w" parameters.

def edges(terminator):
    words = terminator.split()
    if words[0] == "br":
        return [(int(words[1]), words[2:])]
    if words[0] == "cbr":
        parts = [part.split() for part in terminator.split("|")[1:]]
        return [(int(part[0]), part[1:]) for part in parts]
    return []


def build(blocks, width, extra=()):
    """The function object and the objects it needs."""
    word, bit = bits_type(width), bits_type(1)
    graph = GraphBuilder()
    graph.track(word, bit, *extra)
    built = [graph.block(*(word if kind == "w" else bit for kind in parameters)) for parameters, _, _ in blocks]
    values = [{f"p{i}": value for i, value in enumerate(block.params)} for block in built]

    def value(here, name):
        block, _, local = name.rpartition(".")
        return values[int(block) if block else here][local]

    for index, ((_, nodes, _), block) in enumerate(zip(blocks, built)):
        for number, node in enumerate(nodes):
            op, *args = node.split()
            if op == "const":
                result = block.const(word, int(args[0]) % (1 << width))
            elif op in COMPARE:
                result = block.op1(Operation.INT_COMPARE, [value(index, a) for a in args], bit, attributes=(COMPARE[op],))
            elif op == "zext":
                result = block.op1(Operation.INT_ZERO_EXTEND, [value(index, args[0])], word)
            else:
                result = block.op1(OPERATIONS[op], [value(index, a) for a in args], word)
            values[index][f"n{number}"] = result
    for index, ((_, _, terminator), block) in enumerate(zip(blocks, built)):
        words = terminator.split()
        out = [(built[target], [value(index, a) for a in args]) for target, args in edges(terminator)]
        if words[0] == "br":
            block.br(out[0][0], *out[0][1])
        elif words[0] == "cbr":
            block.cbr(value(index, words[1]), out[0][0], out[0][1], out[1][0], out[1][1])
        else:
            block.ret(value(index, words[1]))
    entry = graph.function((word, word), (word,))
    return entry, list(graph.objects.values())


def store_of(entries, objects, members=()):
    """A verified program store whose module holds ``entries``, the Linux target and ``members``."""
    target = X.x86_64_linux_exec_target()
    module = object_with_refs(Kind.MODULE, (*entries, target, *members))
    root = object_with_refs(Kind.PROGRAM_ROOT, (module,))
    available = {item.cid: item for item in (*objects, *entries, target, *members, module, root)}
    reachable, pending = {}, [root.cid]
    while pending:
        cid = pending.pop()
        if cid not in reachable:
            reachable[cid] = available[cid]
            pending.extend(reachable[cid].references)
    data = write_store(root.cid, tuple(reachable.values()))
    X.verify_store(StoreReader(data))
    return data


def add_member(data, member):
    """``data`` with ``member`` added to its module."""
    reader = StoreReader(data)
    objects = {item.cid: item for item in reader.objects()}
    module = next(item for item in objects.values() if item.kind == Kind.MODULE)
    root = next(item for item in objects.values() if item.kind == Kind.PROGRAM_ROOT)
    new_module = object_with_refs(Kind.MODULE, [*(objects[c] for c in module.references), member])
    new_root = object_with_refs(Kind.PROGRAM_ROOT, [new_module if c == module.cid else objects[c] for c in root.references])
    del objects[module.cid], objects[root.cid]
    for item in (member, new_module, new_root):
        objects[item.cid] = item
    return write_store(new_root.cid, tuple(objects.values()))


def native_verify(data, directory):
    """``None`` when the compiler accepts ``data``, else the rejection record."""
    path, record = Path(directory) / "s.xax", Path(directory) / "record"
    path.write_bytes(data)
    record.unlink(missing_ok=True)
    status = subprocess.run([COMPILER, "verify", path, record], timeout=600).returncode
    if status == 0:
        return None
    assert status == 1, f"verify exit {status}"
    return record.read_bytes()


# -- what a function does -------------------------------------------------------------------------------------------------

def evaluate(blocks, width, a, b, budget):
    """The returned value, or ``None`` when the run is still going after ``budget`` blocks."""
    mask, sign = (1 << width) - 1, 1 << (width - 1)
    apply = {"add": operator.add, "sub": operator.sub, "and": operator.and_, "or": operator.or_, "zext": lambda x, _: x,
             "eq": operator.eq, "ne": operator.ne, "lt": operator.lt, "le": operator.le, "gt": operator.gt, "ge": operator.ge}

    def reference(name):
        block, _, local = name.rpartition(".")
        return int(block) if block else None, local

    code = []
    for _, nodes, terminator in blocks:
        parsed = []
        for node in nodes:
            op, *args = node.split()
            if op == "const":
                parsed.append((None, int(args[0]) & mask, None, 0))
            else:
                flip = sign if op in COMPARE and op.startswith("s") else 0
                parsed.append((apply[op.lstrip("s") if flip else op], reference(args[0]), reference(args[-1]), flip))
        words = terminator.split()
        chosen = None if words[0] == "br" else reference(words[1])
        code.append((parsed, words[0], chosen, [(to, [reference(x) for x in args]) for to, args in edges(terminator)]))

    seen, at, parameters = {}, 0, [a, b]
    for _ in range(budget):
        nodes, kind, chosen, targets = code[at]
        here = {f"p{i}": v for i, v in enumerate(parameters)}
        seen[at] = here

        def value(ref):
            return here[ref[1]] if ref[0] is None else seen[ref[0]][ref[1]]

        for number, (function, x, y, flip) in enumerate(nodes):
            here[f"n{number}"] = x if function is None else function(value(x) ^ flip, value(y) ^ flip) & mask
        if kind == "ret":
            return value(chosen)
        at, args = targets[0 if kind == "br" or value(chosen) else 1]
        parameters = [value(x) for x in args]
    return None


# -- named functions ------------------------------------------------------------------------------------------------------

def counted(test="lt p0 p1", step="add", amount=1, next_limit="p1", swap=False, header=()):
    """``i = a; n = b; while test(i, n): i = i <step> amount; n = next_limit``."""
    stay, leave = "2 p0 p1", "3 p0"
    return [
        ("ww", [], "br 1 p0 p1"),
        ("ww", [*header, test], f"cbr n{len(header)} | {leave if swap else stay} | {stay if swap else leave}"),
        ("ww", [f"const {amount}", f"{step} p0 n0", "const 1", "add p1 n2"], f"br 1 n1 {next_limit}"),
        ("w", [], "ret p0"),
    ]


def with_entry(start, limit, loop):
    """``loop`` started at ``start`` with the limit ``limit``: each a constant or "a"/"b" for an argument."""
    nodes, args = [], []
    for value in (start, limit):
        if value in ("a", "b"):
            args.append("p0" if value == "a" else "p1")
        else:
            args.append(f"n{len(nodes)}")
            nodes.append(f"const {value}")
    return [("ww", nodes, "br 1 " + " ".join(args)), *loop[1:]]


def loop_of(kind, limit="p1", **rest):
    return counted(test=f"{kind} p0 {limit}", **rest)


ALL = None
LOOP = b"TERMINATION-NOT-PROVED-LOOP"
IRREDUCIBLE = b"TERMINATION-NOT-PROVED-IRREDUCIBLE"
# name: (width, blocks, the rule that refuses or None)
NAMED = {
    "straight": (8, [("ww", ["add p0 p1"], "ret n0")], ALL),
    "up": (8, loop_of("lt"), ALL),
    "up-exit-on-true": (8, loop_of("ge", swap=True), ALL),
    "up-limit-left": (8, counted(test="gt p1 p0"), ALL),
    "up-constant-step": (8, with_entry(0, 100, loop_of("lt", amount=3)), ALL),
    "up-le-constant": (8, with_entry(0, 254, loop_of("le")), ALL),
    "down": (8, with_entry("a", 0, loop_of("gt", step="sub")), ALL),
    "down-to-parameter": (8, loop_of("gt", step="sub"), ALL),
    "down-constant-step": (8, with_entry("a", 2, loop_of("gt", step="sub", amount=3)), ALL),
    "not-equal": (8, loop_of("ne"), ALL),
    "not-equal-down": (8, loop_of("ne", step="sub"), ALL),
    "signed-up": (8, loop_of("slt"), ALL),
    "signed-down": (8, loop_of("sgt", step="sub"), ALL),
    "add-of-minus-one-below-one": (8, with_entry(0, 1, loop_of("lt", amount=255)), ALL),
    "do-while": (8, [("ww", ["const 0"], "br 1 n0 p0"),
                     ("ww", ["const 1", "add p0 n0", "lt n1 p1"], "cbr n2 | 1 n1 p1 | 2 n1"), ("w", [], "ret p0")], ALL),
    "bound-and-flag": (8, [("ww", ["const 0"], "br 1 n0 p0 p1"),
                           ("www", ["lt p0 p1", "zext n0", "const 1", "and n1 p2", "const 0", "ne n3 n4"],
                            "cbr n5 | 2 p0 p1 p2 | 3 p0"),
                           ("www", ["const 1", "add p0 n0", "sub p2 n0"], "br 1 n1 p1 n2"), ("w", [], "ret p0")], ALL),
    "two-back-edges": (8, [("ww", ["const 0"], "br 1 n0 p0 p1"),
                           ("www", ["lt p0 p1"], "cbr n0 | 2 p0 p1 p2 | 4 p0"),
                           ("www", ["const 1", "add p0 n0", "ne p2 n0"], "cbr n2 | 1 n1 p1 p2 | 3 n1 p1 p2"),
                           ("www", [], "br 1 p0 p1 p2"), ("w", [], "ret p0")], ALL),
    "test-below-the-header": (8, [("ww", ["const 0"], "br 1 n0 p0"), ("ww", ["add p0 p1"], "br 2 p0 p1"),
                                  ("ww", ["lt p0 p1"], "cbr n0 | 3 p0 p1 | 4 p0"),
                                  ("ww", ["const 1", "add p0 n0"], "br 1 n1 p1"), ("w", [], "ret p0")], ALL),
    "nested": (8, [("ww", ["const 0"], "br 1 n0 p0"),
                   ("ww", ["lt p0 p1", "const 0"], "cbr n0 | 2 n1 p0 p1 | 4 p0"),
                   ("www", ["lt p0 p1"], "cbr n0 | 3 p0 p1 p2 | 5 p1 p2"),
                   ("www", ["const 1", "add p0 n0"], "br 2 n1 p1 p2"), ("w", [], "ret p0"),
                   ("ww", ["const 1", "add p0 n0"], "br 1 n1 p1")], ALL),
    "limit-computed-before": (8, [("ww", ["const 0", "const 1", "sub p0 n1"], "br 1 n0"),
                                  ("w", ["lt p0 0.n2"], "cbr n0 | 2 p0 | 3 p0"),
                                  ("w", ["const 1", "add p0 n0"], "br 1 n1"), ("w", [], "ret p0")], ALL),

    "step-zero": (8, loop_of("lt", amount=0), LOOP),
    "step-two-can-wrap": (8, loop_of("lt", amount=2), LOOP),
    "step-three-past-the-top": (8, with_entry(0, 254, loop_of("lt", amount=3)), LOOP),
    "le-parameter": (8, loop_of("le"), LOOP),
    "le-largest": (8, with_entry(0, 255, loop_of("le")), LOOP),
    "countdown-two-can-wrap": (8, with_entry("a", 0, loop_of("gt", step="sub", amount=2)), LOOP),
    "ge-zero": (8, with_entry("a", 0, loop_of("ge", step="sub")), LOOP),
    "wrong-direction": (8, loop_of("lt", step="sub"), LOOP),
    "equal": (8, loop_of("eq"), LOOP),
    "not-equal-step-two": (8, loop_of("ne", amount=2), LOOP),
    "limit-moves": (8, loop_of("lt", next_limit="n3"), LOOP),
    "limit-follows-counter": (8, loop_of("lt", next_limit="n1"), LOOP),
    # a limit computed from constants wraps in the counter's width, not in the compiler's
    "limit-wraps-to-the-largest": (8, with_entry(0, "b", loop_of("lt", amount=2, header=("const 0", "const 1", "sub n0 n1"),
                                                              limit="n2")), LOOP),
    "floor-wraps-to-zero": (8, with_entry("a", "b", loop_of("gt", step="sub", amount=2, header=("const 128", "add n0 n0"),
                                                            limit="n1")), LOOP),
    "counter-unchanged-on-one-path": (8, [("ww", ["const 0"], "br 1 n0 p0 p1"),
                                          ("www", ["lt p0 p1"], "cbr n0 | 2 p0 p1 p2 | 4 p0"),
                                          ("www", ["const 1", "add p0 n0", "ne p2 n0"], "cbr n2 | 1 n1 p1 p2 | 3 p0 p1 p2"),
                                          ("www", [], "br 1 p0 p1 p2"), ("w", [], "ret p0")], LOOP),
    "path-around-the-test": (8, [("ww", ["const 0"], "br 1 n0 p0 p1"),
                                 ("www", ["const 0", "ne p2 n0"], "cbr n1 | 2 p0 p1 p2 | 3 p0 p1 p2"),
                                 ("www", ["lt p0 p1"], "cbr n0 | 3 p0 p1 p2 | 4 p0"),
                                 ("www", ["const 1", "add p0 n0"], "br 1 n1 p1 p2"), ("w", [], "ret p0")], LOOP),
    "no-exit": (8, [("ww", [], "br 1 p0"), ("w", [], "br 1 p0")], LOOP),
    "inner-resets-outer": (8, [("ww", ["const 0"], "br 1 n0 p0"),
                               ("ww", ["lt p0 p1", "const 0"], "cbr n0 | 2 n1 p0 p1 | 4 p0"),
                               ("www", ["lt p0 p1"], "cbr n0 | 3 p0 p1 p2 | 5 p1 p2"),
                               ("www", ["const 1", "add p0 n0", "const 0"], "br 2 n1 n2 p2"), ("w", [], "ret p0"),
                               ("ww", ["const 1", "add p0 n0"], "br 1 n1 p1")], LOOP),
    "inner-never-ends": (8, [("ww", ["const 0"], "br 1 n0 p0"),
                             ("ww", ["lt p0 p1", "const 0"], "cbr n0 | 2 n1 p0 p1 | 4 p0"),
                             ("www", ["lt p0 p1"], "cbr n0 | 3 p0 p1 p2 | 5 p1 p2"),
                             ("www", [], "br 2 p0 p1 p2"), ("w", [], "ret p0"),
                             ("ww", ["const 1", "add p0 n0"], "br 1 n1 p1")], LOOP),
    "irreducible": (8, [("ww", ["lt p0 p1"], "cbr n0 | 1 p0 p1 | 2 p0 p1"),
                        ("ww", ["const 1", "add p0 n0", "lt n1 p1"], "cbr n2 | 2 n1 p1 | 3 n1"),
                        ("ww", ["const 1", "add p0 n0", "lt n1 p1"], "cbr n2 | 1 n1 p1 | 3 n1"),
                        ("w", [], "ret p0")], IRREDUCIBLE),
}


class NativeCompileTimeTests(unittest.TestCase):
    """ADR-500 amendment 1 (issue #460): nothing is evaluated at compile time, so a ``meta`` operation never builds."""

    def test_compile_time_operation_never_builds(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot, out, record = (Path(directory) / name for name in ("snapshot", "artifact", "provenance"))
            store = FIXTURES / "compile-time-operation.xax"
            self.assertEqual(subprocess.run([COMPILER, "verify", store, record]).returncode, 0)
            self.assertEqual(subprocess.run([COMPILER, "resolve", store, snapshot]).returncode, 0)
            self.assertEqual(subprocess.run([COMPILER, "build", snapshot, out, record]).returncode, 1)
            written = b"".join(path.read_bytes() for path in (out, record) if path.exists())
            self.assertIn(b"NATIVE-OP-TARGET-SUPPORTED", written)

    def test_no_target_lists_a_compile_time_operation(self):
        targets = 0
        for name, factory in vars(X).items():
            if name.endswith("_target") and not name.startswith(("_", "decode", "call")) and callable(factory):
                try:
                    decoded = X.decode_native_target(factory())
                except TypeError:
                    continue  # not a target constructor
                targets += 1
                self.assertFalse(set(decoded.supported_operations) & set(X.META_OPERATIONS), name)
        self.assertGreater(targets, 20)


class NativeTerminationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.work = self.directory.name

    def tearDown(self):
        self.directory.cleanup()

    def verdict(self, data):
        return native_verify(data, self.work)

    def assertRefused(self, data, rule):
        record = self.verdict(data)
        self.assertIsNotNone(record, rule)
        self.assertIn(b"XAX.BOUNDS.TERMINATION", record)
        self.assertIn(rule, record)

    def check(self, blocks, width, rule):
        entry, objects = build(blocks, width)
        self.assertIsNone(self.verdict(store_of((entry,), objects)), "refused without the carrier")
        data = store_of((entry,), objects, (carrier(),))
        if rule is None:
            record = self.verdict(data)
            self.assertIsNone(record, record)
        else:
            self.assertRefused(data, rule)

    def test_named(self):
        for name, (width, blocks, rule) in NAMED.items():
            with self.subTest(name):
                self.check(blocks, width, rule)

    def test_accepted_named_functions_end_on_every_small_input(self):
        for name, (width, blocks, rule) in NAMED.items():
            if rule is not None:
                continue
            with self.subTest(name):
                for a in range(1 << width):
                    for b in (0, 1, 2, 3, 127, 128, 254, 255):
                        self.assertIsNotNone(evaluate(blocks, width, a, b, 1 << 19), (a, b))

    def test_not_proved_is_not_does_not_end(self):
        # step 2 from 0 to an even limit ends, and the rule still refuses it
        blocks = loop_of("lt", amount=2)
        blocks = [("ww", ["const 0", "const 254", "and p0 n1"], "br 1 n0 n2"), *blocks[1:]]
        for a in range(256):
            self.assertIsNotNone(evaluate(blocks, 8, a, 0, 1000))
        self.check(blocks, 8, LOOP)

    def test_every_function_of_the_store_is_checked(self):
        good, a = build(NAMED["up"][1], 8)
        bad, b = build(NAMED["no-exit"][1], 8)
        self.assertRefused(store_of((good, bad), a + b, (carrier(),)), LOOP)

    def test_carrier(self):
        entry, objects = build(NAMED["no-exit"][1], 8)
        for identity in (b"xax-terminates-v2", b"xax-terminates-v10", b"xax-terminatesxv1"):
            with self.subTest(identity):
                self.assertRefused(store_of((entry,), objects, (carrier(identity),)), b"TERMINATION-CARRIER")
        self.assertIsNone(self.verdict(store_of((entry,), objects, (carrier(b"xax-terminate"),))))

    def test_capacity(self):
        for count, rule in ((4096, None), (4097, b"TERMINATION-NOT-PROVED-CAPACITY")):
            with self.subTest(count):
                chain = [("ww", [], f"br {i} p0 p1") for i in range(1, count)] + [("ww", [], "ret p0")]
                self.check(chain, 8, rule)

    def test_calls(self):
        recursion = (FIXTURES / "stack-base-recursion.xax").read_bytes()
        indirect = (FIXTURES / "stack-base-indirect.xax").read_bytes()
        for name, data, rule in (("recursion", recursion, b"TERMINATION-NOT-PROVED-RECURSION"),
                                 ("indirect", indirect, b"TERMINATION-NOT-PROVED-INDIRECT-CALL")):
            with self.subTest(name):
                self.assertIsNone(self.verdict(data))
                self.assertRefused(add_member(data, carrier()), rule)
        for name in ("stack-base-direct.xax", "stack-base-callback.xax"):
            with self.subTest(name):
                self.assertIsNone(self.verdict(add_member((FIXTURES / name).read_bytes(), carrier())))

    def test_mutual_recursion(self):
        from benchmarks import bench_oi03_recursion as bench

        (g0, o0), (g1, o1) = bench.recursive_graph(0, 1), bench.recursive_graph(1, 0)
        members = [X.RecursionMember(g, (bench.B1, bench.B64), (bench.B64,)) for g in (g0, g1)]
        order = X.canonical_recursion_order(members, {o.cid: o for o in (bench.B1, bench.B64, *o0, *o1)}.__getitem__)
        group = X.recursion_group([members[i] for i in order])
        functions = [X.group_member_function(group, i) for i in range(2)]
        data = store_of(functions, [group, bench.B1, bench.B64, *o0, *o1])
        self.assertIsNone(self.verdict(data))
        self.assertRefused(add_member(data, carrier()), b"TERMINATION-NOT-PROVED-RECURSION")

    def test_random_functions_proved_to_end(self):
        rng = random.Random(456)
        proved, run = {"loops": 0, "graph": 0}, []
        for shape, make in (("loops", random_loops), ("graph", random_graph)):
            for case in range(CASES):
                blocks = make(rng)
                entry, objects = build(blocks, 4)
                try:
                    data = store_of((entry,), objects, (carrier(),))
                except X.XaxError:
                    continue  # not a program: a value used where it does not dominate
                record = self.verdict(data)
                if record is not None:
                    self.assertIn(b"TERMINATION-NOT-PROVED", record, blocks)
                    continue
                proved[shape] += 1
                # A function has at most len(blocks) * 16**3 states, so a longer run never ends.
                inputs = [(a, b) for a in range(16) for b in range(16)]
                for a, b in inputs:
                    self.assertIsNotNone(evaluate(blocks, 4, a, b, len(blocks) * 4096 + 1), (shape, case, a, b, blocks))
                if len(run) < 12 and any(t.startswith("cbr") for _, _, t in blocks):
                    entry, objects = build(blocks, 8)
                    # a proof at width 4 says nothing at width 8, so the executable run needs its own
                    if self.verdict(store_of((entry,), objects, (carrier(),))) is None:
                        run.append(blocks)
        self.assertGreater(proved["loops"], CASES // 10)
        self.assertGreater(proved["graph"], CASES // 25)
        if LINUX:
            for blocks in run:
                self.execute(blocks, 8, [(0, 0), (1, 200), (255, 3), (128, 127)])

    @unittest.skipUnless(LINUX, "the executables are Linux x86-64")
    def test_accepted_named_functions_run(self):
        for name, (width, blocks, rule) in NAMED.items():
            if rule is None:
                with self.subTest(name):
                    self.execute(blocks, width, [(0, 0), (1, 200), (255, 3), (128, 127)])

    def execute(self, blocks, width, inputs):
        """Compile ``exit(f(a, b))`` with the reference's Linux backend and run it."""
        from xax_linux import compile_linux_executable, linux_api

        api = linux_api()
        word, b32 = bits_type(width), bits_type(32)
        for a, b in inputs:
            entry, objects = build(blocks, width)
            graph = GraphBuilder()
            graph.track(*api.types, word, b32)
            main = graph.block(api.process_effect)
            (process,) = main.params
            result = main.op1(Operation.CALL_DIRECT, (main.const(word, a), main.const(word, b)), word, entity=entry)
            status = main.op1(Operation.INT_ZERO_EXTEND, (result,), b32) if width < 32 else result
            process = main.op1(Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_group)
            main.ret(status, process)
            start = graph.function((api.process_effect,), (b32, api.process_effect))
            target = X.x86_64_linux_exec_target()
            data = store_of((start,), [*objects, entry, *graph.objects.values(), *api.types, *api.symbols])
            image = compile_linux_executable(StoreReader(data), start.cid, target.cid).data
            path = Path(self.work) / "program"
            path.write_bytes(image)
            path.chmod(0o755)
            self.assertEqual(subprocess.run([path], timeout=30).returncode, evaluate(blocks, width, a, b, 1 << 20) & 255, (a, b))


# -- random functions -----------------------------------------------------------------------------------------------------

def random_loops(rng):
    """One loop or two nested loops around counters, with the test, the steps and the limits perturbed at random."""
    kind = rng.choice([*COMPARE, "lt", "lt", "ne", "gt", "gt"])
    step = rng.choice(["add", "add", "sub"])
    amount = rng.choice([1, 1, 1, 0, 2, 3, 15, rng.randrange(16)])
    limit = rng.choice(["p0", "p1", "n1"])
    start = rng.choice(["n0", "p0", "p1"])
    bound = rng.choice([0, 1, 7, 8, 14, 15, rng.randrange(16)])
    test = rng.choice(["p0 p1", "p0 p1", "p1 p0"])
    swap = rng.random() < 0.3
    stay, leave = "2 p0 p1", "3 p0"
    moved = rng.choice(["p1"] * 6 + ["n2", "n1"])
    counter = rng.choice(["n1"] * 6 + ["p0"])
    entry = ("ww", [f"const {rng.randrange(16)}", f"const {bound}"], f"br 1 {start} {limit}")
    nodes = [f"{kind} {test}"]
    if rng.random() < 0.3:  # a limit computed from constants, which may wrap
        nodes = [f"const {rng.randrange(16)}", f"const {rng.randrange(16)}", f"{rng.choice(['add', 'sub'])} n0 n1",
                 f"{kind} {test.replace('p1', 'n2')}"]
    header = ("ww", nodes, f"cbr n{len(nodes) - 1} | {leave if swap else stay} | {stay if swap else leave}")
    body = [f"const {amount}", f"{step} p0 n0", "add p1 n0"]
    shape = rng.choice(["plain", "plain", "branch", "do", "nested"])
    if shape == "plain":
        return [entry, header, ("ww", body, f"br 1 {counter} {moved}"), ("w", [], "ret p0")]
    if shape == "branch":
        other = rng.choice(["n1", "n1", "p0", "n2"])
        return [entry, header, ("ww", [*body, f"{rng.choice(list(COMPARE))} p0 p1"], f"cbr n3 | 1 {counter} {moved} | 4 {other} p1"),
                ("w", [], "ret p0"), ("ww", [], "br 1 p0 p1")]
    if shape == "do":
        tested = rng.choice(["n1", "n1", "p0"])
        return [entry, ("ww", [*body, f"{kind} {tested} p1"], f"cbr n3 | 1 {counter} {moved} | 2 {counter}"), ("w", [], "ret p0")]
    inner_kind = rng.choice(["lt", "lt", "ne", "gt", "le"])
    inner_step = rng.choice(["const 1", "const 1", "const 2", "const 0"])
    outer_limit = rng.choice(["p2", "p2", "p1", "p0"])
    return [entry, ("ww", [f"{kind} {test}", "const 0"], "cbr n0 | 2 n1 p0 p1 | 4 p0"),
            ("www", [f"{inner_kind} p0 p1"], "cbr n0 | 3 p0 p1 p2 | 5 p1 p2"),
            ("www", [inner_step, "add p0 n0"], f"br 2 n1 p1 {outer_limit}"), ("w", [], "ret p0"),
            ("ww", [f"const {amount}", f"{step} p0 n0"], "br 1 n1 p1")]


def random_graph(rng):
    """Blocks of two parameters with random arithmetic, compares and targets: any control flow."""
    count = rng.randrange(2, 6)
    blocks = []
    for index in range(count):
        nodes = [f"const {rng.choice([0, 1, 1, 1, 15, rng.randrange(16)])}", f"{rng.choice(['add', 'add', 'sub'])} p{rng.randrange(2)} n0",
                 f"{rng.choice([*COMPARE, 'lt', 'gt', 'ne'])} {rng.choice(['p0', 'n1', 'p0'])} {rng.choice(['p1', 'n0', 'p1'])}"]

        def target():
            to = rng.randrange(1, count)
            first = rng.choice(["p0", "n1", "n1"])
            return f"{to} {first} {rng.choice(['p1', 'p1', 'p1', 'n0', 'p0'])}"

        pick = rng.random()
        if index == count - 1 or pick < 0.1:
            terminator = "ret p0"
        elif pick < 0.45:
            terminator = f"br {target()}"
        else:
            terminator = f"cbr n2 | {target()} | {target()}"
        blocks.append(("ww", nodes, terminator))
    return blocks


if __name__ == "__main__":
    unittest.main()
