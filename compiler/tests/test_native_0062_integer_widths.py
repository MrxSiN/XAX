"""ADR-548, x86-64: integer widths 33 to 63 give the exact result (and widths below 32 lower on the frame path).

Each program applies one shape of one width to many operands and exits with the number of the first call whose result
differs from Python's integers.  The compiler is ``$XAXC``: the pinned seed of a release before 0062 does not have this
lowering, so without ``XAXC`` the test is not run."""

from __future__ import annotations

import os
import platform
import random
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import xax_compiler as X
from xax_compiler import Operation as O, tuple_type
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_selfhost_diagnostics import decode_record

from test_checked_arithmetic import Trap, operation, unverified_program

B1, B32, B64 = X.bits_type(1), X.bits_type(32), X.bits_type(64)
PATCHING = threading.Lock()  # unverified_program patches the reference, which is not thread safe
PREDICATES = ("eq", "ne", "ult", "ule", "ugt", "uge", "slt", "sle", "sgt", "sge")  # the attribute is 1 + index


def holds(predicate, a, b, width):
    if predicate >= 7:  # signed
        a, b = (value - (value >> (width - 1) << width) for value in (a, b))
    return int((a == b, a != b, a < b, a <= b, a > b, a >= b, a < b, a <= b, a > b, a >= b)[predicate - 1])


def operands(width, count=6):
    mask, top, rnd = (1 << width) - 1, 1 << (width - 1), random.Random(width)
    pairs = [(mask, mask), (top, mask), ((top + 5) & mask, 7), (7, (top + 3) & mask), ((top + 5) & mask, (top + 3) & mask),
             (mask, 3), ((1 << 32) & mask, 1), (0, (1 << 32) & mask), (top - 1, 1), (mask & 0x80000000, mask >> 1), (5, 5)]
    return [(a & mask, b & mask) for a, b in pairs] + [(rnd.getrandbits(width), rnd.getrandbits(width)) for _ in range(count)]


def binary(width):
    """name -> (operation, attributes, result width, exact result or None where it traps)"""
    mask = (1 << width) - 1
    out = {
        "add": (O.ADD_WRAP, (), width, lambda a, b: (a + b) & mask),
        "sub": (O.SUB_WRAP, (), width, lambda a, b: (a - b) & mask),
        "mul": (O.MUL_WRAP, (), width, lambda a, b: (a * b) & mask),
        "and": (O.BIT_AND, (), width, lambda a, b: a & b),
        "or": (O.BIT_OR, (), width, lambda a, b: a | b),
        "xor": (O.BIT_XOR, (), width, lambda a, b: a ^ b),
        "udiv": (O.UDIV, (), width, lambda a, b: a // b if b else None),
        "urem": (O.UREM, (), width, lambda a, b: a % b if b else None),
    }
    for number in range(79, 96):
        def exact(a, b, number=number):
            try:
                return operation(number, a, b, width)
            except Trap:
                return None
        out[f"op{number}"] = (number, (), width, exact)
    for predicate, name in enumerate(PREDICATES, 1):
        out[name] = (O.INT_COMPARE, (predicate,), 1, lambda a, b, p=predicate: holds(p, a, b, width))
    return out


# A case is (name, parameter types, result type, maker(graph), [(arguments, expected)]).
def operation_cases(width, shape):
    """Every operation on two parameters in one shape."""
    t, mask = X.bits_type(width), (1 << width) - 1
    for name, (op, attributes, result_width, exact) in binary(width).items():
        rt = X.bits_type(result_width)
        if shape == "branch" and result_width != 1:
            continue
        if shape == "pressure" and op == O.INT_COMPARE:
            continue
        constants = [mask, 7, 1 << (width - 1), (1 << 32) & mask] if shape == "const" else [None]
        for constant in constants:
            def make(graph, op=op, attributes=attributes, rt=rt, constant=constant, shape=shape):
                block = graph.block(t, t)
                x, y = block.params
                if shape == "moves":  # the operands go through block parameters in swapped order
                    block, previous = graph.block(t, t), block
                    previous.br(block, y, x)
                    y, x = block.params
                live = [block.op1(O.ADD_WRAP, (x, block.const(t, k)), t) for k in range(1, 15)] if shape == "pressure" else []
                if constant is not None:
                    y = block.const(t, constant)
                value = block.op1(op, (x, y), rt, attributes=attributes)
                if shape == "frame":
                    made = block.op1(O.AGGREGATE_MAKE, (value, y), tuple_type((rt, t)))
                    block.ret(block.op1(O.AGGREGATE_GET, (made,), rt, attributes=(0,)))
                elif shape == "branch":
                    yes, no = graph.block(), graph.block()
                    block.cbr(value, yes, (), no, ())
                    yes.ret(yes.const(rt, 1))
                    no.ret(no.const(rt, 0))
                elif shape == "pressure":
                    total = live[0]
                    for item in live[1:]:
                        total = block.op1(O.BIT_XOR, (total, item), t)
                    block.ret(block.op1(O.BIT_XOR, (value, total), rt))
                else:
                    block.ret(value)

            calls = []
            for a, b in operands(width):
                want = exact(a, b if constant is None else constant)
                if want is None:
                    continue
                if shape == "pressure":
                    for k in range(1, 15):
                        want ^= (a + k) & mask
                calls.append(((a, b), want))
            yield name if constant is None else f"{name} {constant:#x}", (t, t), rt, make, calls


def constant_compare_cases(width, shape):
    """Compares with a constant: small, above 2**31 and 2**32, and negative (a sign-extended immediate)."""
    t, mask = X.bits_type(width), (1 << width) - 1
    constants = sorted({c & mask for c in (0, 5, 2**31 - 1, 2**31, 2**32 - 1, 2**32 + 5, 1 << (width - 1), mask,
                                           mask - 2**31)})
    for constant in constants:
        for predicate, name in enumerate(PREDICATES, 1):
            def make(graph, predicate=predicate, constant=constant):
                block = graph.block(t)
                k, x = block.const(t, constant), block.params[0]
                pair = (k, x) if shape == "constant-first" else (x, k)
                value = block.op1(O.INT_COMPARE, pair, B1, attributes=(predicate,))
                if shape == "constant-branch":
                    yes, no = graph.block(), graph.block()
                    block.cbr(value, yes, (), no, ())
                    yes.ret(yes.const(B1, 1))
                    no.ret(no.const(B1, 0))
                else:
                    block.ret(value)

            values = sorted({v & mask for v in (constant, constant + 1, constant - 1, constant ^ (1 << (width - 1)),
                                                constant + (1 << 32), 5, mask)})
            yield (f"{name} {constant:#x}", (t,), B1, make,
                   [((v,), holds(predicate, constant, v, width) if shape == "constant-first"
                     else holds(predicate, v, constant, width)) for v in values])


def flow_cases(width, shape):
    """A compare kept across other work, choosing a block parameter, among many live values, and as a loop's exit."""
    t, mask = X.bits_type(width), (1 << width) - 1
    for predicate, name in enumerate(PREDICATES, 1):
        def compare(block, a, b, predicate=predicate):
            return block.op1(O.INT_COMPARE, (a, b), B1, attributes=(predicate,))

        def stored(graph, compare=compare):
            block = graph.block(t, t)
            x, y = block.params
            bit = compare(block, x, y)
            other = block.op1(O.BIT_XOR, (block.op1(O.ADD_WRAP, (x, y), t), x), t)
            join = graph.block(B1, t)
            block.br(join, bit, other)
            yes, no = graph.block(), graph.block()
            join.cbr(join.params[0], yes, (), no, ())
            yes.ret(yes.const(B1, 1))
            no.ret(no.const(B1, 0))

        def select(graph, compare=compare):
            block = graph.block(t, t)
            x, y = block.params
            join = graph.block(t)
            block.cbr(compare(block, x, y), join, (x,), join, (y,))
            join.ret(join.params[0])

        def spilled(graph, compare=compare):
            block = graph.block(t, t)
            x, y = block.params
            live = [block.op1(O.ADD_WRAP, (x, block.const(t, k)), t) for k in range(1, 15)]
            other = [block.op1(O.ADD_WRAP, (y, block.const(t, k)), t) for k in range(1, 4)]
            bits = [compare(block, a, b) for a, b in ((live[0], other[0]), (other[1], live[1]), (live[13], live[0]))]
            total = live[0]
            for item in live[1:] + other[1:]:
                total = block.op1(O.BIT_XOR, (total, item), t)
            for bit in bits:
                total = block.op1(O.ADD_WRAP, (total, total), t)
                total = block.op1(O.ADD_WRAP, (total, block.op1(O.INT_ZERO_EXTEND, (bit,), t)), t)
            block.ret(total)

        def loop(graph, compare=compare):  # a counter of the width that wraps, until it equals the end
            block = graph.block(t, t)
            head, done = graph.block(t, t, t), graph.block(t)
            block.br(head, block.params[0], block.const(t, 0), block.params[1])
            i, total, end = head.params
            total = head.op1(O.ADD_WRAP, (head.op1(O.MUL_WRAP, (total, head.const(t, 3)), t),
                                          head.op1(O.INT_ZERO_EXTEND, (compare(head, i, end),), t)), t)
            total = head.op1(O.BIT_XOR, (total, i), t)
            following = head.op1(O.ADD_WRAP, (i, head.const(t, 1)), t)
            head.cbr(head.op1(O.INT_COMPARE, (i, end), B1, attributes=(2,)), head, (following, total, end), done, (total,))
            done.ret(done.params[0])

        def spilled_model(a, b, predicate=predicate):
            live = [(a + k) & mask for k in range(1, 15)]
            other = [(b + k) & mask for k in range(1, 4)]
            total = 0
            for item in live + other[1:]:
                total ^= item
            for u, v in ((live[0], other[0]), (other[1], live[1]), (live[13], live[0])):
                total = (total * 2 + holds(predicate, u, v, width)) & mask
            return total

        def loop_model(a, end, predicate=predicate):
            i, total = a, 0
            while True:
                total = ((total * 3 + holds(predicate, i, end, width)) & mask) ^ i
                if i == end:
                    return total
                i = (i + 1) & mask

        pairs = operands(width)
        if shape == "stored":
            yield name, (t, t), B1, stored, [((a, b), holds(predicate, a, b, width)) for a, b in pairs]
        elif shape == "select":
            yield name, (t, t), t, select, [((a, b), a if holds(predicate, a, b, width) else b) for a, b in pairs]
        elif shape == "spilled":
            yield name, (t, t), t, spilled, [((a, b), spilled_model(a, b)) for a, b in pairs[:8]]
        else:
            starts = sorted({s & mask for s in (0, mask - 3, (1 << (width - 1)) - 3, 2**32 - 3, 2**31 - 3)})
            yield (name, (t, t), t, loop,
                   [((s, (s + 6) & mask), loop_model(s, (s + 6) & mask)) for s in starts])


def call_cases(width):
    """Values that overflowed cross calls and are then operands."""
    t, mask = X.bits_type(width), (1 << width) - 1
    exact = {"add": (O.ADD_WRAP, lambda a, b: (a + b) & mask), "sub": (O.SUB_WRAP, lambda a, b: (a - b) & mask),
             "mul": (O.MUL_WRAP, lambda a, b: (a * b) & mask), "udiv": (O.UDIV, lambda a, b: a // b if b else None),
             "urem": (O.UREM, lambda a, b: a % b if b else None)}
    for first in ("add", "sub", "mul"):
        for second, (op2, g) in exact.items():
            op1, f = exact[first]

            def make(graph, op1=op1, op2=op2):
                inner_graph = GraphBuilder()
                block = inner_graph.block(t, t)
                block.ret(block.op1(op1, block.params, t))
                inner = inner_graph.function((t, t), (t,))
                graph.extra = [*inner_graph.objects.values(), inner]
                block = graph.block(t, t)
                x, y = block.params
                v = block.op1(O.CALL_DIRECT, (x, y), t, entity=inner)
                u = block.op1(O.CALL_DIRECT, (block.op1(op1, (y, x), t), v), t, entity=inner)
                block.ret(block.op1(op2, (u, v), t))

            calls = []
            for a, b in operands(width):
                v = f(a, b)
                want = g(f(f(b, a), v), v)
                if want is not None:
                    calls.append(((a, b), want))
            yield f"{first} {second}", (t, t), t, make, calls


def truncation_cases(width):
    """Truncation of a 64-bit result of operands of the width, whose range the compiler may know."""
    t, mask = X.bits_type(width), (1 << width) - 1
    for kind, (op, f) in {"add": (O.ADD_WRAP, lambda a, b: a + b), "sub": (O.SUB_WRAP, lambda a, b: a - b),
                          "mul": (O.MUL_WRAP, lambda a, b: a * b), "and": (O.BIT_AND, lambda a, b: a & b),
                          "or": (O.BIT_OR, lambda a, b: a | b), "xor": (O.BIT_XOR, lambda a, b: a ^ b)}.items():
        for target in sorted({1, 31, 32, 33, 48, width, 63}):
            out = X.bits_type(target)

            def make(graph, op=op, out=out):
                block = graph.block(t, t)
                x, y = (block.op1(O.INT_ZERO_EXTEND, (v,), B64) if width < 64 else v for v in block.params)
                block.ret(block.op1(O.INT_TRUNCATE, (block.op1(op, (x, y), B64),), out))

            calls = [((a, b), f(a, b) % 2**64 & ((1 << target) - 1)) for a, b in operands(width, 2)]
            yield f"{kind} to {target}", (t, t), out, make, calls


OPERATION_SHAPES = ("value", "const", "branch", "frame", "moves", "pressure")
CONSTANT_SHAPES = ("constant", "constant-first", "constant-branch")
FLOW_SHAPES = ("stored", "select", "spilled", "loop")


def cases_of(width, shape):
    if shape in OPERATION_SHAPES:
        return operation_cases(width, shape)
    if shape in CONSTANT_SHAPES:
        return constant_compare_cases(width, shape)
    if shape in FLOW_SHAPES:
        return flow_cases(width, shape)
    return call_cases(width) if shape == "calls" else truncation_cases(width)


def access_cases(width):
    """Loads and stores of the middle one of three elements on the stack, plain and checked: it reads back its value
    and the elements beside it keep theirs.  ``load`` and ``store`` use one direction only."""
    t, size = X.bits_type(width), width // 8
    memory_type, owner_type = X.memory_effect_type(), X.resource_type(1, 1)
    pointer = X.pointer_type(t, X.Permission.READ_WRITE, 1)
    mine, others = 0x8877665544332211 & ((1 << width) - 1), 0x1122334455667788 & ((1 << width) - 1)
    for kind in ("checked", "before", "after", "plain", "load", "store"):
        def make(graph, kind=kind):
            graph.track(pointer, owner_type, memory_type, t)
            block = graph.block(t, t)
            x, y = block.params
            base, owner, memory = block.op(O.STACK_ALLOC, (), (pointer, owner_type, memory_type), attributes=(3 * size, 1))

            def element(k):
                return base if k == 0 else block.op1(O.ADDRESS_OFFSET, (base,), pointer, attributes=(k * size,))

            for k in range(3):
                memory = block.op1(O.STORE_BITS_LE, (element(k), y, memory), memory_type, attributes=(size, 1))
            if kind == "plain":
                memory = block.op1(O.STORE_BITS_LE, (element(1), x, memory), memory_type, attributes=(size, 1))
                out, memory = block.op(O.LOAD_BITS_LE, (element(1), memory), (t, memory_type), attributes=(size, 1))
            else:
                if kind != "load":
                    offset = block.const(B64, size)
                    memory = block.op1(O.CHECKED_STORE_BITS_LE, (base, offset, x, memory), memory_type, attributes=(size, 1))
                out = x
                if kind != "store":
                    offset = block.const(B64, {"before": 0, "after": 2}.get(kind, 1) * size)
                    out, memory = block.op(O.CHECKED_LOAD_BITS_LE, (base, offset, memory), (t, memory_type), attributes=(size, 1))
            block.op(O.STACK_END, (owner, memory), ())
            block.ret(out)

        want = mine if kind in ("checked", "plain", "store") else others
        yield kind, (t, t), t, make, [((mine, others), want)]


def program(cases):
    """An x86-64 Linux program that makes every call and exits with 0, or 1 + the case's number (mod 250)."""
    api = linux_api()
    graph = GraphBuilder()
    block = graph.block(api.process_effect, api.filesystem_effect)
    process, filesystem = block.params
    objects, types = [], {B1, B32}
    # close(-1) returns -9 at run time: a zero the compiler cannot fold, so that every call runs the generated code
    # and not the constant folder.  The entry block dominates every block that uses one of these zeros.
    closed, filesystem = block.op(O.CALL_FOREIGN, (block.const(B32, 2**32 - 1), filesystem), (B64, api.filesystem_effect),
                                  entity=api.close)
    zero = block.op1(O.ADD_WRAP, (closed, block.const(B64, 9)), B64)
    low = block.op1(O.INT_TRUNCATE, (zero,), B32)

    def zero_of(t):  # no truncation above 32 bits: a release before this one refuses it, and the test is about values
        width = X.decode_bits_width(t)
        if width in (32, 64):
            return low if width == 32 else zero
        return block.op1(*((O.INT_ZERO_EXTEND, (low,)) if width > 32 else (O.INT_TRUNCATE, (zero,))), t)

    zeros = {t.cid: zero_of(t) for t in {t.cid: t for case in cases for t in case[1]}.values()}
    for index, (_, parameters, result, make, calls) in enumerate(cases):
        inner = GraphBuilder()
        inner.extra = []
        make(inner)
        entity = inner.function(parameters, (result,))
        objects += [*inner.extra, *inner.objects.values(), entity]
        types.update(parameters)
        types.add(result)
        types.update(o for o in inner.objects.values() if o.kind == X.Kind.TYPE)
        for arguments, want in calls:
            values = tuple(block.op1(O.BIT_XOR, (block.const(t, v), zeros[t.cid]), t) for t, v in zip(parameters, arguments))
            got = block.op1(O.CALL_DIRECT, values, result, entity=entity)
            same = block.op1(O.INT_COMPARE, (got, block.const(result, want)), B1, attributes=(1,))
            after, failed = (graph.block(api.process_effect, api.filesystem_effect) for _ in range(2))
            block.cbr(same, after, (process, filesystem), failed, (process, filesystem))
            p, f = failed.params
            code = failed.const(B32, index % 250 + 1)
            p = failed.op1(O.CALL_FOREIGN, (code, p), api.process_effect, entity=api.exit_group)
            failed.ret(code, p, f)
            block, (process, filesystem) = after, after.params
    code = block.const(B32, 0)
    process = block.op1(O.CALL_FOREIGN, (code, process), api.process_effect, entity=api.exit_group)
    block.ret(code, process, filesystem)
    entry = graph.function((api.process_effect, api.filesystem_effect), (B32, api.process_effect, api.filesystem_effect))
    types.update((B32, B64, *(X.bits_type(w) for w in (1, 31, 32, 33, 48, 63))))
    everything = {o.cid: o for o in (*objects, *types, *graph.objects.values(), *api.types)}
    # the reference verifier does not know operations 79 to 95; the compiler under test verifies the request
    with PATCHING:
        return unverified_program(tuple(everything.values()), entry, X.x86_64_linux_exec_target())


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64" and "XAXC" in os.environ,
                     "NOT RUN: needs Linux x86-64 and XAXC (the pinned seed does not have this lowering)")
class IntegerWidths(unittest.TestCase):
    def build(self, data, directory):
        """(artifact path, None) or (None, rule that rejected)"""
        (directory / "s").write_bytes(data)
        done = subprocess.run([os.environ["XAXC"], "build", directory / "s", directory / "a", directory / "p"],
                              capture_output=True, timeout=600)
        if done.returncode == 1:
            record = (directory / "a").read_bytes()
            return None, decode_record([int.from_bytes(record[k:k + 8], "little") for k in range(0, len(record), 8)]).rule
        self.assertEqual(done.returncode, 0, done.stderr)
        (directory / "a").chmod(0o755)
        return directory / "a", None

    def check(self, width, shape):
        cases = list(cases_of(width, shape))
        with tempfile.TemporaryDirectory() as directory:
            artifact, rule = self.build(program(cases), Path(directory))
            self.assertIsNone(rule, (width, shape))
            code = subprocess.run([artifact], timeout=60).returncode
        names = [name for index, (name, *_) in enumerate(cases) if index % 250 + 1 == code]
        self.assertEqual(code, 0, (width, shape, names))

    def run_all(self, widths, shapes):
        with ThreadPoolExecutor(2) as pool:
            for future in [pool.submit(self.check, w, s) for w in widths for s in shapes]:
                future.result()

    def test_operations(self):
        self.run_all((33, 47, 63), OPERATION_SHAPES)

    def test_compares_with_constants(self):
        self.run_all((31, 33, 63), CONSTANT_SHAPES)

    def test_compares_in_flow(self):
        self.run_all((31, 33, 47, 63), FLOW_SHAPES)

    def test_calls_and_truncations(self):
        self.run_all((31, 33, 63), ("calls", "truncate"))

    def test_elements_without_an_encoding(self):
        """A 3, 5, 6 or 7 byte access is refused; the 1, 2, 4 and 8 byte ones keep their neighbours."""
        for width in (8, 16, 24, 32, 40, 48, 56, 64):
            for case in access_cases(width):
                with self.subTest(width=width, kind=case[0]), tempfile.TemporaryDirectory() as directory:
                    artifact, rule = self.build(program([case]), Path(directory))
                    if width in (8, 16, 32, 64):
                        self.assertIsNone(rule)
                        self.assertEqual(subprocess.run([artifact], timeout=60).returncode, 0)
                    else:
                        self.assertEqual(rule, "MEMORY-BYTE-ADDRESSABLE-VALUE")

    def test_boundaries(self):
        """32 and 64 bits as before; below 32 the frame path now lowers the divisions and checked operations."""
        self.run_all((32, 64), OPERATION_SHAPES + FLOW_SHAPES)
        self.run_all((1, 8, 31), ("frame",))


if __name__ == "__main__":
    unittest.main()
