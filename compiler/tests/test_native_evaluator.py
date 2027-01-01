"""ADR-554 amendment 1 (issue #460): ``build`` evaluates the calls that obligations of scope 2 name.

Every operation is evaluated against exact integer arithmetic: an obligation states the arguments and the result
Python gives, so the build accepts only if the evaluator computes the same; the artifact then computes the same
functions on the same arguments at run time (x86-64 directly, AArch64 under qemu).  Each refusal has its rule, and
each limit is accepted exactly and refused one below.

The forms are the native compiler's; the tests skip with a pinned seed of a release before 0062 (``XAXC``).
"""

from __future__ import annotations

import os
import platform
import random
import shutil
import subprocess
import unittest

import xax_compiler as X
from xax_build import BuildCapability, BuildCapabilityKind, build_request, package, snapshot, trust_policy
from xax_compiler import (IntCompare, Kind, Operation, Permission, RecursionMember, SemanticObject, bits_type,
                          group_member_function, object_with_refs, recursion_group, tuple_type)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_linux_aarch64 import linux_aarch64_api

import test_native_restricted as R
import test_xax_selfhost_capability as C
from test_checked_arithmetic import Trap, operation
from test_native_contracts import closure, contract, grants, obligation
from test_native_restricted import LINUX
from test_xax_recursion import factorial_group

B1, B32, B64 = bits_type(1), bits_type(32), bits_type(64)
WIDTHS = (1, 8, 31, 32, 33, 47, 63, 64)
# x86-64 results at widths 33 to 63 are lowered wrongly or refused today (issue #349 work), so those widths run at
# run time on AArch64 only.
RUN_X86 = (1, 8, 31, 32, 64)


def x86_lowers(op, width, result):
    """The x86-64 back end refuses to lower ``rotate.right`` at a width other than 32 or 64 (``NATIVE-ROTATE-RIGHT``)
    and a truncation to 33 to 63 bits, with or without a profile.  Those calls are evaluated here and run on AArch64."""
    return not (op == 63 and width not in (32, 64) or op == 71 and 32 < result < 64)
BINARY = (1, 2, 3, 62, 67, 68, 69, 70, *range(79, 96))
STEPS, DEPTH, MEMORY = 1 << 24, 64, 1 << 19
QEMU = shutil.which("qemu-aarch64")


def model(op, attribute, a, b, width, result):
    """``op`` on two patterns of ``width`` bits (``XAX_SPEC.md`` 4.2), or ``Trap``."""
    mask = (1 << width) - 1
    if op >= 79:
        return operation(op, a, b, width)
    if op in (69, 70):
        if b == 0:
            raise Trap(2)
        return a // b if op == 69 else a % b
    if op == 57:
        def signed(x):
            return x - (1 << width) if x >> (width - 1) else x
        x, y = (signed(a), signed(b)) if attribute >= 7 else (a, b)
        kind = attribute - 4 if attribute >= 7 else attribute
        return int((x == y, x != y, x < y, x <= y, x > y, x >= y)[kind - 1])
    if op == 63:
        return ((a >> attribute) | (a << (width - attribute))) & mask
    if op == 71:
        return a & ((1 << result) - 1)
    if op == 72:
        return a
    return {1: a + b, 2: a - b, 3: a * b, 62: a ^ b, 67: a & b, 68: a | b}[op] & mask


def pairs(width, rnd):
    mask, sign = (1 << width) - 1, 1 << (width - 1)
    chosen = [(0, 0), (0, 1), (1, 0), (mask, mask), (mask, 1), (1, mask), (sign, mask), (sign, 1), (sign - 1, 1),
              (sign - 1, mask), (sign, sign), (mask, sign)]
    chosen += [(rnd.getrandbits(width), rnd.getrandbits(width)) for _ in range(3)]
    chosen += [(rnd.getrandbits(width), 1 + rnd.randrange(min(mask, 9)))]
    return sorted({(a & mask, b & mask) for a, b in chosen})


def built(parameters, result, body):
    """``(function, objects)`` of one block that returns ``body(block, *params)``."""
    graph = GraphBuilder()
    block = graph.block(*parameters)
    block.ret(body(block, *block.params))
    return graph.function(parameters, (result,)), list(graph.objects.values())


def applies(op, width, result_width, attribute=None):
    """``g(operands..., want) = (op(operands) == want)``, its parameter types and the operand count."""
    operand, result = bits_type(width), bits_type(result_width)
    arity = 1 if op in (63, 71, 72) else 2
    parameters = (operand,) * arity + (result,)

    def body(block, *params):
        attributes = () if attribute is None else (attribute,)
        value = block.op1(op, params[:arity], result, attributes=attributes)
        return block.op1(Operation.INT_COMPARE, (value, params[arity]), B1, attributes=(IntCompare.EQ,))

    return built(parameters, B1, body), parameters


def identity_post(parameters):
    """``post(params..., r) = r`` for a subject of one ``bits<1>`` result."""
    return built((*parameters, B1), B1, lambda block, *params: params[-1])


def variants(width):
    """``(operation, attribute, result width)`` for every operation at ``width``."""
    for op in BINARY:
        yield op, None, width
    for kind in range(1, 11):
        yield 57, kind, 1
    for amount in sorted({0, 1 % width, width - 1}):
        yield 63, amount, width
    for narrow in sorted({1, max(1, width // 2), width - 1} - {0, width}):
        yield 71, None, narrow
    for wide in sorted({64, min(64, width + 1)} - {width}):
        yield 72, None, wide


def evaluation(function, post, arguments):
    """The obligation of scope 2: ``post`` holds of ``function`` at ``arguments``."""
    ranges = tuple((index, value, value) for index, value in enumerate(arguments))
    return obligation(function, post=post, ranges=ranges, scope=2)


def program(profile, calls=(), objects=(), target=None, capabilities=()):
    """A snapshot store of a process that exits 1 iff every call of ``calls`` (``(function, [(type, value)])``)
    returns 1, under ``profile``."""
    target = target or X.x86_64_linux_exec_target()
    api = linux_aarch64_api() if target.cid == X.aarch64_linux_exec_target().cid else linux_api()
    graph = GraphBuilder()
    block = graph.block(api.process_effect)
    (process,) = block.params
    every = block.const(B1, 1)
    for function, arguments in calls:
        operands = tuple(block.const(kind, value) for kind, value in arguments)
        value = block.op1(Operation.CALL_DIRECT, operands, B1, entity=function)
        every = block.op1(Operation.BIT_AND, (every, value), B1)
    status = block.op1(Operation.INT_ZERO_EXTEND, (every,), B32)
    process = block.op1(Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_group)
    block.ret(status, process)
    entry = graph.function((api.process_effect,), (B32, api.process_effect))

    module = object_with_refs(Kind.MODULE, (entry,))
    app = package(b"app", (module,), build_entries=((b"image", entry),), capabilities=capabilities)
    policy = trust_policy()
    request = build_request(app, b"image", target, profile)
    record = snapshot(request, b"resolver-v1", policy, (app,))
    everything = {item.cid: item for item in (*objects, *graph.objects.values(), *api.types, *api.symbols, B1, B32,
                                              B64, entry, module, app, target, profile, policy, request, record)}
    return closure(record.cid, everything)


def frame(graph):
    """Bytes of an active call of ``graph`` (a ``GraphBuilder``) under the stated memory limit."""
    nodes = sum(len(block.nodes) for block in graph.blocks)
    values = sum(len(block.parameter_types) + sum(len(node.result_types) for node in block.nodes)
                 for block in graph.blocks)
    return 72 + 24 * len(graph.blocks) + 8 * nodes + 16 * values


def summing():
    """``sum(n) = 0 + 1 + ... + (n - 1)`` by a loop: ``6n + 5`` steps."""
    graph = GraphBuilder()
    entry = graph.block(B32)
    head, body, done = graph.block(B32, B32, B32), graph.block(B32, B32, B32), graph.block(B32)
    (n,) = entry.params
    zero = entry.const(B32, 0)
    entry.br(head, zero, zero, n)
    i, total, limit = head.params
    head.cbr(head.op1(Operation.INT_COMPARE, (i, limit), B1, attributes=(IntCompare.ULT,)), body, (i, total, limit),
             done, (total,))
    i, total, limit = body.params
    added = body.op1(Operation.ADD_WRAP, (total, i), B32)
    body.br(head, body.op1(Operation.ADD_WRAP, (i, body.const(B32, 1)), B32), added, limit)
    done.ret(done.params[0])
    return graph.function((B32,), (B32,)), graph


def equals(expected, width=B32):
    """``post(x, r) = (r == expected)``."""
    def body(block, _argument, result):
        return block.op1(Operation.INT_COMPARE, (result, block.const(width, expected)), B1, attributes=(IntCompare.EQ,))
    return built((B32, width), B1, body)


WORD = 0xFFFFFFFF
FACTOR = 0x9E3779B1


def compared(count, body):
    """``f(x0 .. x_count-1, want) = (value == want)``, where ``body(graph, entry, x)`` returns ``(block, value)``.
    Returns ``(function, objects, parameter types)``."""
    graph = GraphBuilder()
    entry = graph.block(*(B32,) * (count + 1))
    block, value = body(graph, entry, entry.params[:count])
    block.ret(block.op1(Operation.INT_COMPARE, (value, entry.params[count]), B1, attributes=(IntCompare.EQ,)))
    parameters = (B32,) * (count + 1)
    function = graph.function(parameters, (B1,))
    return function, list(graph.objects.values()), parameters


def math(block, op, a, b):
    return block.op1(op, (a, b), B32)


def wide_parameters():
    """300 parameters, read by the numbers 127, 128, 129, 255, 256 and 299."""
    def mix(values, combine_xor, subtract):
        value = combine_xor(subtract(values[127], values[128]), values[129])
        for index in (255, 256, 299):
            value = subtract(value, values[index])
        return value
    arguments = tuple((1000003 * i + 7) & WORD for i in range(300))
    function = compared(300, lambda graph, entry, x: (entry, mix(
        x, lambda a, b: math(entry, Operation.BIT_XOR, a, b), lambda a, b: math(entry, Operation.SUB_WRAP, a, b))))
    return function, arguments, mix(arguments, lambda a, b: a ^ b, lambda a, b: (a - b) & WORD)


def many_constants():
    """400 distinct constants: entity references and node numbers past 127."""
    constants = [(i * 1000003 + 130) & WORD for i in range(400)]

    def body(graph, entry, x):
        made = [x[0]]
        for constant in constants:
            made.append(math(entry, Operation.ADD_WRAP, made[-1], entry.const(B32, constant)))
        value = made[-1]
        for i in (63, 64, 65, 200):
            value = math(entry, Operation.BIT_XOR, math(entry, Operation.MUL_WRAP, value, made[-1]), made[i])
        return entry, value
    sums = [9]
    for constant in constants:
        sums.append((sums[-1] + constant) & WORD)
    want = sums[-1]
    for i in (63, 64, 65, 200):
        want = ((want * sums[-1]) & WORD) ^ sums[i]
    return compared(1, body), (9,), want


def chain_of_adds(length):
    """One block of about ``length`` nodes, ``v[i] = v[i-1] + x`` or ``v[i-1] * v[i-1] + x``, read by node numbers on
    both sides of 127 and of 16383."""
    picks = [i for i in (63, 64, 65, 128, 8191, 8192, 8193, length - 1) if i < length]

    def body(graph, entry, x):
        made = [x[0]]
        for i in range(length):
            square = math(entry, Operation.MUL_WRAP, made[-1], made[-1])         # nodes 2i
            made.append(math(entry, Operation.ADD_WRAP, square, x[0]))           # nodes 2i + 1
        value = made[1]
        for i in picks:
            value = math(entry, Operation.SUB_WRAP, math(entry, Operation.MUL_WRAP, value, x[0]), made[i + 1])
        return entry, value
    values = [11]
    for i in range(length):
        values.append((values[-1] * values[-1] + 11) & WORD)
    want = values[1]
    for i in picks:
        want = (want * 11 - values[i + 1]) & WORD
    return compared(1, body), (11,), want


def many_blocks(start):
    """300 blocks: branch targets, block parameters and values of other blocks by numbers past 127; block 128 branches
    to block 200 when its value is even."""
    def body(graph, entry, x):
        five = entry.const(B32, 5)
        blocks = [entry] + [graph.block(B32) for _ in range(299)]
        entry.br(blocks[1], x[0])
        kept = {}
        for number in range(1, 300):
            block = blocks[number]
            (v,) = block.params
            made = math(block, Operation.ADD_WRAP, math(block, Operation.MUL_WRAP, v, five), x[0])
            kept[number] = made
            if number == 128:
                low = math(block, Operation.BIT_AND, made, block.const(B32, 1))
                block.cbr(block.op1(Operation.INT_COMPARE, (low, block.const(B32, 1)), B1,
                                    attributes=(IntCompare.EQ,)), blocks[129], (made,), blocks[200], (made,))
            elif number < 299:
                block.br(blocks[number + 1], made)
        last = blocks[299]
        value = math(last, Operation.SUB_WRAP, last.params[0], kept[127])
        return last, math(last, Operation.BIT_XOR, value, kept[128])
    value, kept, number = start, {}, 1
    while number < 299:
        value = (value * 5 + start) & WORD
        kept[number] = value
        number = 200 if number == 128 and not value & 1 else number + 1
    want = (value - kept[127]) & WORD                # block 299 reads its parameter
    return compared(1, body), (start,), want ^ kept[128], number


@unittest.skipIf("XAXC" not in os.environ and R.PINNED < R.FIRST_RELEASE,
                 "NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the evaluator")
class EvaluatorTests(unittest.TestCase):
    setUp = R.RestrictedProfileTests.setUp
    tearDown = R.RestrictedProfileTests.tearDown
    run_compiler = R.RestrictedProfileTests.run_compiler

    def build(self, data):
        return self.run_compiler("build", data, "artifact", "provenance")

    def run_image(self, image, qemu=False):
        path = self.work / "image"
        path.write_bytes(image)
        path.chmod(0o755)
        return subprocess.run([*([QEMU] if qemu else []), path], cwd=self.work, capture_output=True,
                              timeout=120).returncode

    def accepted(self, obligations, objects, limits=(STEPS, DEPTH, MEMORY), calls=(), target=None):
        steps, depth, memory = limits
        profile = contract(obligations, steps=steps, depth=depth, memory=memory)
        data = program(profile, calls, [*objects, *obligations], target)
        status, (artifact, written) = self.build(data)
        self.assertEqual(status, 0, artifact)
        self.assertIn(profile.cid, written)
        return artifact

    def refused(self, rule, obligations, objects, limits=(STEPS, DEPTH, MEMORY), entity=None):
        steps, depth, memory = limits
        data = program(contract(obligations, steps=steps, depth=depth, memory=memory), (), [*objects, *obligations])
        status, (record, written) = self.build(data)
        self.assertEqual(status, 1, (rule, record))
        self.assertIsNone(written)
        decoded = C.CapabilityTests.record(record)
        self.assertEqual(decoded.rule, rule, record)
        self.assertEqual(decoded.code, "XAX.META.BUDGET" if rule.startswith("META-") else "XAX.BUILD.OBLIGATION")
        self.assertEqual(decoded.entity, (entity or min(obligations, key=lambda item: item.cid)).cid.hex())

    # -- every operation ----------------------------------------------------------------------------------------------
    def cases(self, width, seed=554, lowers=lambda op, width, result: True):
        """``(obligations, calls, objects, traps)`` for every operation at ``width``; ``calls`` only of those that
        ``lowers`` accepts."""
        rnd = random.Random(seed * 100 + width)
        obligations, calls, objects, traps = [], [], {}, []
        for op, attribute, result in variants(width):
            (function, function_objects), parameters = applies(op, width, result, attribute)
            post, post_objects = identity_post(parameters)
            objects.update({item.cid: item for item in (*function_objects, *post_objects, function, post)})
            reasons = set()
            for a, b in pairs(width, rnd):
                operands = (a, b)[:len(parameters) - 1]
                try:
                    want = model(op, attribute, a, b, width, result)
                except Trap as trap:
                    if trap.reason not in reasons:
                        reasons.add(trap.reason)
                        traps.append((op, function, post, parameters, (*operands, 0)))
                    continue
                arguments = (*operands, want)
                obligations.append(evaluation(function, post, arguments))
                if lowers(op, width, result):
                    calls.append((function, list(zip(parameters, arguments))))
        return obligations, calls, list(objects.values()), traps

    def every_operation(self, width, target=None, qemu=False, execute=True):
        obligations, calls, objects, _ = self.cases(width, lowers=x86_lowers if target is None else
                                                    lambda op, width, result: True)
        unique = list({item.cid: item for item in obligations}.values())
        image = self.accepted(unique, objects, calls=calls if execute else (), target=target)
        if execute:
            self.assertEqual(self.run_image(image, qemu), 1, "run time differs from the evaluation")
        return len(unique)

    def test_every_operation(self):
        for width in WIDTHS:
            with self.subTest(width=width):
                self.assertGreater(self.every_operation(width, execute=LINUX and width in RUN_X86), 30)

    def test_every_operation_on_aarch64(self):
        if not QEMU:
            self.skipTest("NOT RUN: needs qemu-aarch64")
        for width in WIDTHS:
            with self.subTest(width=width):
                self.every_operation(width, X.aarch64_linux_exec_target(), qemu=True)

    def test_a_wrong_result_is_refuted(self):
        for width in WIDTHS:
            for op, attribute, result in ((3, None, width), (57, 7, 1), (83 if width < 2 else 84, None, width)):
                with self.subTest(width=width, op=op):
                    (function, objects), parameters = applies(op, width, result, attribute)
                    post, post_objects = identity_post(parameters)
                    right = model(op, attribute, 1, 1, width, result) if op != 84 or width > 1 else 0
                    wrong = evaluation(function, post, (1, 1, right ^ 1))
                    self.refused("OBLIGATION-REFUTED", [wrong], [*objects, *post_objects, function, post])

    def test_every_trap(self):
        seen = 0
        for width in WIDTHS:
            _, _, objects, traps = self.cases(width)
            for op, function, post, parameters, arguments in traps:
                with self.subTest(width=width, op=op, arguments=arguments):
                    self.refused("OBLIGATION-TRAP", [evaluation(function, post, arguments)], objects)
                    seen += 1
                    if LINUX and width in RUN_X86:
                        data = program(contract(), [(function, list(zip(parameters, arguments)))], objects)
                        status, (image, _) = self.build(data)
                        self.assertEqual(status, 0, image)
                        self.assertLess(self.run_image(image), 0, "the same arguments trap at run time")
        self.assertGreater(seen, 60)

    # -- control flow and calls ---------------------------------------------------------------------------------------
    def test_loops_and_calls(self):
        function, graph = summing()
        post, post_objects = equals(4950)
        self.accepted([evaluation(function, post, (100,))], [*graph.objects.values(), *post_objects, function, post])
        wrong, wrong_objects = equals(4951)
        self.refused("OBLIGATION-REFUTED", [evaluation(function, wrong, (100,))],
                     [*graph.objects.values(), *wrong_objects, function, wrong])

    def test_multiple_results_and_parallel_edges(self):
        """``swap`` returns its arguments reversed; a loop passes its two parameters to each other ``n`` times."""
        graph = GraphBuilder()
        entry = graph.block(B32, B32)
        a, b = entry.params
        entry.ret(b, a)
        swap = graph.function((B32, B32), (B32, B32))
        caller = GraphBuilder()
        start = caller.block(B32)
        head, body, done = caller.block(B32, B32, B32), caller.block(B32, B32, B32), caller.block(B32, B32)
        (n,) = start.params
        start.br(head, n, start.const(B32, 10), start.const(B32, 20))
        i, x, y = head.params
        head.cbr(head.op1(Operation.INT_COMPARE, (i, head.const(B32, 0)), B1, attributes=(IntCompare.NE,)), body,
                 (i, x, y), done, (x, y))
        i, x, y = body.params
        first, second = body.op(Operation.CALL_DIRECT, (x, y), (B32, B32), entity=swap)
        body.br(head, body.op1(Operation.SUB_WRAP, (i, body.const(B32, 1)), B32), first, second)
        x, y = done.params
        done.ret(done.op1(Operation.SUB_WRAP, (x, y), B32))
        function = caller.function((B32,), (B32,))
        objects = [*graph.objects.values(), *caller.objects.values(), swap, function]
        for turns, expected in ((2, (10 - 20) % 2**32), (3, 10)):
            post, post_objects = equals(expected)
            self.accepted([evaluation(function, post, (turns,))], [*objects, *post_objects, post])

    def test_no_obligation_adds_a_byte(self):
        function, graph = summing()
        post, post_objects = equals(10)
        objects = [*graph.objects.values(), *post_objects, function, post]
        plain = self.build(program(contract()))[1][0]
        self.assertEqual(self.accepted([evaluation(function, post, (5,))], objects), plain)

    # -- numbers past one LEB byte -------------------------------------------------------------------------------------
    def test_graph_numbers_past_one_byte(self):
        """The graph decoder's stream holds one value per word (ADR-120), so block, node, parameter, result and
        reference numbers and counts of 128 and more mean what they mean at run time."""
        odd, even = many_blocks(1), many_blocks(2)
        self.assertNotEqual(odd[2], even[2])
        cases = [("300 parameters", *wide_parameters()), ("400 constants", *many_constants()), ("300 nodes", *chain_of_adds(150)),
                 ("17000 nodes", *chain_of_adds(8500)), ("300 blocks", *odd[:3]), ("300 blocks, a jump", *even[:3])]
        # compared with exact arithmetic alone: the wide case (the native compiler declines to call a function of more
        # than 61 parameters) and the 17000 nodes (the native back end needs minutes for them)
        for name, (function, objects, parameters), arguments, want in cases:
            with self.subTest(name):
                post, post_objects = identity_post(parameters)
                everything = [*objects, *post_objects, function, post]
                native = LINUX and len(parameters) <= 61 and name != "17000 nodes"
                call = (function, list(zip(parameters, (*arguments, want))))
                image = self.accepted([evaluation(function, post, (*arguments, want))], everything,
                                      calls=[call] if native else ())
                if native:
                    self.assertEqual(self.run_image(image), 1, "run time differs from the evaluation")
                self.refused("OBLIGATION-REFUTED", [evaluation(function, post, (*arguments, want ^ 1))], everything)

    def test_edges_and_returns_past_one_byte(self):
        """130 values on an edge, 130 block parameters and 130 results, read by the numbers 127, 128 and 129."""
        graph = GraphBuilder()
        entry = graph.block(B32)
        passed = graph.block(*(B32,) * 130)
        (x,) = entry.params
        entry.br(passed, *[math(entry, Operation.ADD_WRAP, x, entry.const(B32, 1000 * i)) for i in range(130)])
        passed.ret(*reversed(passed.params))
        function = graph.function((B32,), (B32,) * 130)
        results = [(5 + 1000 * i) & WORD for i in reversed(range(130))]
        want = ((results[129] - results[128]) & WORD) ^ results[127] ^ results[0]

        def post(expected):
            def body(block, _argument, *values):
                value = math(block, Operation.BIT_XOR, math(block, Operation.SUB_WRAP, values[129], values[128]),
                             values[127])
                value = math(block, Operation.BIT_XOR, value, values[0])
                return block.op1(Operation.INT_COMPARE, (value, block.const(B32, expected)), B1,
                                 attributes=(IntCompare.EQ,))
            return built((B32,) * 131, B1, body)
        for expected, rule in ((want, None), (want ^ 1, "OBLIGATION-REFUTED")):
            after, after_objects = post(expected)
            objects = [*graph.objects.values(), *after_objects, function, after]
            named = [evaluation(function, after, (5,))]
            if rule is None:
                self.accepted(named, objects)
            else:
                self.refused(rule, named, objects)

    def test_a_trap_after_a_long_graph(self):
        """A trap terminator whose block, payload offset and payload length are past 127, on a path taken or not."""
        graph = GraphBuilder()
        entry = graph.block(B32)
        (x,) = entry.params
        blocks = [graph.block(B32) for _ in range(160)]
        entry.br(blocks[0], x)
        for block, following in zip(blocks, blocks[1:]):
            block.br(following, math(block, Operation.ADD_WRAP, block.params[0], block.const(B32, 1)))
        returns, traps = graph.block(), graph.block()
        returns.ret(x)
        traps.trap(b"p" * 300)
        last = blocks[-1]
        last.cbr(last.op1(Operation.INT_COMPARE, (x, last.const(B32, 7)), B1, attributes=(IntCompare.EQ,)),
                 traps, (), returns, ())
        function = graph.function((B32,), (B32,))
        post, post_objects = equals(8)
        objects = [*graph.objects.values(), *post_objects, function, post]
        self.accepted([evaluation(function, post, (8,))], objects)
        self.refused("OBLIGATION-TRAP", [evaluation(function, post, (7,))], objects)

    # -- limits -------------------------------------------------------------------------------------------------------
    def test_step_limit(self):
        function, graph = summing()
        objects, obligations = [*graph.objects.values(), function], []
        for n in (3, 4):
            post, post_objects = equals(n * (n - 1) // 2)
            objects += [*post_objects, post]
            obligations.append(evaluation(function, post, (n,)))
        # the subject is 6n + 5 steps and the postcondition 3 (its block and two nodes); the steps are the build's
        total = (6 * 3 + 8) + (6 * 4 + 8)
        ordered = sorted(obligations, key=lambda item: item.cid)
        self.accepted(obligations, objects, limits=(total, 1, MEMORY))
        self.accepted(obligations, objects, limits=(total + 1, 1, MEMORY))
        self.accepted(obligations[:1], objects, limits=(27, 1, MEMORY))
        self.refused("META-STEP-BUDGET", obligations, objects, limits=(total - 1, 1, MEMORY), entity=ordered[1])
        self.accepted(obligations[:1], objects, limits=(26, 1, MEMORY))
        self.refused("META-STEP-BUDGET", obligations[:1], objects, limits=(25, 1, MEMORY))

    def test_a_loop_that_never_ends_exhausts_the_steps(self):
        graph = GraphBuilder()
        entry, head = graph.block(B32), graph.block(B32)
        entry.br(head, entry.params[0])
        head.br(head, head.params[0])
        function = graph.function((B32,), (B32,))
        post, post_objects = equals(0)
        self.refused("META-STEP-BUDGET", [evaluation(function, post, (0,))],
                     [*graph.objects.values(), *post_objects, function, post], limits=(100000, DEPTH, MEMORY))

    def chain(self):
        """Three calls deep: ``c(x) = b(x)``, ``b(x) = a(x)``, ``a(x) = x + 1``."""
        graphs, objects, callee = [], [], None
        for _ in range(3):
            graph = GraphBuilder()
            block = graph.block(B32)
            (x,) = block.params
            if callee is None:
                block.ret(block.op1(Operation.ADD_WRAP, (x, block.const(B32, 1)), B32))
            else:
                block.ret(block.op1(Operation.CALL_DIRECT, (x,), B32, entity=callee))
            callee = graph.function((B32,), (B32,))
            graphs.append(graph)
            objects += [*graph.objects.values(), callee]
        return callee, graphs, objects

    def test_depth_limit(self):
        function, _, objects = self.chain()
        post, post_objects = equals(8)
        named = [evaluation(function, post, (7,))]
        objects += [*post_objects, post]
        self.accepted(named, objects, limits=(STEPS, 3, MEMORY))
        self.accepted(named, objects, limits=(STEPS, 4, MEMORY))
        self.refused("META-CALL-DEPTH", named, objects, limits=(STEPS, 2, MEMORY))
        # 3 (a: block, two nodes) + 2 + 2 + 3 (the postcondition)
        self.accepted(named, objects, limits=(10, 3, MEMORY))
        self.refused("META-STEP-BUDGET", named, objects, limits=(9, 3, MEMORY))

    def test_memory_limit(self):
        function, graphs, objects = self.chain()
        post, post_objects = equals(8)
        named = [evaluation(function, post, (7,))]
        objects += [*post_objects, post]
        peak = sum(frame(graph) for graph in graphs)
        self.assertEqual(frame(graphs[0]), 72 + 24 + 16 + 48)  # one block, two nodes, three values
        self.accepted(named, objects, limits=(STEPS, 3, peak))
        self.accepted(named, objects, limits=(STEPS, 3, peak + 1))
        self.refused("META-MEMORY-BUDGET", named, objects, limits=(STEPS, 3, peak - 1))
        function, graph = summing()
        post, post_objects = equals(10)
        named = [evaluation(function, post, (5,))]
        objects = [*graph.objects.values(), *post_objects, function, post]
        self.assertEqual(frame(graph), 416)
        self.accepted(named, objects, limits=(STEPS, 1, 416))  # a loop takes no more memory per turn
        self.accepted(named, objects, limits=(STEPS, 1, 417))
        self.refused("META-MEMORY-BUDGET", named, objects, limits=(STEPS, 1, 415))

    def test_a_profile_with_grants_states_the_same_limits(self):
        """The grants of a contract profile come before its limits."""
        function, graph = summing()
        post, post_objects = equals(10)
        named = [evaluation(function, post, (5,))]
        objects = [*graph.objects.values(), *post_objects, function, post, *named]
        wanted = (BuildCapability(BuildCapabilityKind.WRITE_ARTIFACT, b"x" * 200),)
        granted = grants((b"app", int(BuildCapabilityKind.WRITE_ARTIFACT), b"x" * 200))
        for steps, status in ((38, 0), (37, 1)):             # 6 * 5 + 5 steps of the subject and 3 of the postcondition
            profile = contract(named, steps=steps, depth=1, memory=416, grants=granted)
            got, (record, _) = self.build(program(profile, (), objects, capabilities=wanted))
            self.assertEqual(got, status, record)
        self.assertEqual(C.CapabilityTests.record(record).rule, "META-STEP-BUDGET", record)

    def test_an_argument_past_64_bits(self):
        function, objects = built((B64,), B64, lambda b, x: x)
        post, post_objects = built((B64, B64), B1, lambda b, x, r: b.const(B1, 1))
        objects = [B64, *objects, *post_objects, function, post]
        self.accepted([evaluation(function, post, (2**64 - 1,))], objects)
        named = [obligation(function, post=post, ranges=((0, 2**64, 2**64),), scope=2)]
        status, (record, written) = self.build(program(contract(named), (), [*objects, *named]))
        self.assertEqual(status, 1, record)
        self.assertIsNone(written)

    # -- refusals -----------------------------------------------------------------------------------------------------
    def test_a_contract_is_not_proved_yet(self):
        function, graph = summing()
        post, post_objects = equals(10)
        objects = [*graph.objects.values(), *post_objects, function, post]
        self.refused("OBLIGATION-UNPROVEN", [obligation(function, post=post, ranges=((0, 5, 5),))], objects)

    def test_an_evaluation_covers_only_the_stated_arguments(self):
        """``f(x) = x / (x - 7)`` is proved at 8 and says nothing of another argument: a second obligation at 7 and a
        contract on the one point 8 each refuse the build that holds the proved one."""
        function, objects = built((B32,), B32, lambda b, x: b.op1(Operation.UDIV, (
            x, b.op1(Operation.SUB_WRAP, (x, b.const(B32, 7)), B32)), B32))
        post, post_objects = equals(8)
        objects = [*objects, *post_objects, function, post]
        proved = evaluation(function, post, (8,))
        self.accepted([proved], objects)
        traps = evaluation(function, post, (7,))
        self.refused("OBLIGATION-TRAP", [proved, traps], objects, entity=traps)
        contracted = obligation(function, post=post, ranges=((0, 8, 8),))
        self.refused("OBLIGATION-UNPROVEN", [proved, contracted], objects, entity=contracted)

    def test_trap_terminator_and_trapping_postcondition(self):
        post, post_objects = equals(0)
        for payload in (b"", b"x", b"xy", b"\0" + b"x" * 199):
            with self.subTest(payload=len(payload)):
                graph = GraphBuilder()
                graph.block(B32).trap(payload)
                traps = graph.function((B32,), (B32,))
                self.refused("OBLIGATION-TRAP", [evaluation(traps, post, (1,))],
                             [*graph.objects.values(), *post_objects, traps, post])
        function, graph = summing()
        divides, divide_objects = built((B32, B32), B1, lambda b, x, r: b.op1(Operation.INT_COMPARE, (
            b.op1(Operation.UDIV, (r, b.const(B32, 0)), B32), x), B1, attributes=(IntCompare.EQ,)))
        self.refused("OBLIGATION-TRAP", [evaluation(function, divides, (2,))],
                     [*graph.objects.values(), *divide_objects, function, divides])

    def test_unsupported_operation_also_on_a_path_not_taken(self):
        pair = tuple_type((B32, B32))
        graph = GraphBuilder()
        entry = graph.block(B32)
        other, plain = graph.block(B32), graph.block(B32)
        (x,) = entry.params
        entry.cbr(entry.op1(Operation.INT_COMPARE, (x, entry.const(B32, 0)), B1, attributes=(IntCompare.EQ,)),
                  other, (x,), plain, (x,))
        made = other.op1(Operation.AGGREGATE_MAKE, (other.params[0], other.params[0]), pair)
        other.ret(other.op1(Operation.AGGREGATE_GET, (made,), B32, attributes=(0,)))
        plain.ret(plain.params[0])
        function = graph.function((B32,), (B32,))
        post, post_objects = equals(1)
        self.refused("OBLIGATION-OPERATION", [evaluation(function, post, (1,))],
                     [*graph.objects.values(), pair, *post_objects, function, post])

    def test_memory_operation(self):
        pointer = X.pointer_type(B32, Permission.READ_WRITE, 4)
        graph = GraphBuilder()
        block = graph.block(B32)
        (x,) = block.params
        base, owner, memory = block.op(Operation.STACK_ALLOC, (), (pointer, X.stack_owner_type(),
                                                                   X.memory_effect_type()), attributes=(4, 4))
        memory = block.op1(Operation.STORE_BITS_LE, (base, x, memory), X.memory_effect_type(), attributes=(4, 4))
        value, memory = block.op(Operation.LOAD_BITS_LE, (base, memory), (B32, X.memory_effect_type()),
                                 attributes=(4, 4))
        block.op(Operation.STACK_END, (owner, memory), ())
        block.ret(value)
        function = graph.function((B32,), (B32,))
        post, post_objects = equals(1)
        self.refused("OBLIGATION-MEMORY", [evaluation(function, post, (1,))],
                     [*graph.objects.values(), *post_objects, function, post])

    def test_recursion(self):
        group, objects = factorial_group()
        member = group_member_function(group, 0)
        post, post_objects = equals(120)
        self.refused("OBLIGATION-RECURSION", [evaluation(member, post, (5,))],
                     [*objects, *post_objects, member, post])
        caller, caller_objects = built((B32,), B32, lambda b, x: b.op1(Operation.CALL_DIRECT, (x,), B32, entity=member))
        self.refused("OBLIGATION-RECURSION", [evaluation(caller, post, (5,))],
                     [*objects, *caller_objects, *post_objects, caller, member, post])

    def test_signatures(self):
        same, same_objects = built((B32,), B32, lambda b, x: x)
        good, good_objects = equals(1)
        wide, wide_objects = built((B32, B32), B32, lambda b, x, r: r)
        short, short_objects = built((B32,), B1, lambda b, x: b.const(B1, 1))
        mistyped, mistyped_objects = built((B32, B64), B1, lambda b, x, r: b.const(B1, 1))
        narrow, narrow_objects = built((bits_type(8),), bits_type(8), lambda b, x: x)
        narrow_post, narrow_post_objects = built((bits_type(8), bits_type(8)), B1, lambda b, x, r: b.const(B1, 1))
        objects = [B64, bits_type(8), *same_objects, *good_objects, *wide_objects, *short_objects, *mistyped_objects,
                   *narrow_objects, *narrow_post_objects, same, good, wide, short, mistyped, narrow, narrow_post]
        self.accepted([evaluation(same, good, (1,))], objects)
        self.accepted([evaluation(narrow, narrow_post, (255,))], objects)
        for name, named in {
            "a postcondition of another result": evaluation(same, wide, (1,)),
            "a postcondition of another arity": evaluation(same, short, (1,)),
            "a postcondition of another type": evaluation(same, mistyped, (1,)),
            "an argument too many": evaluation(same, good, (1, 1)),
            "an argument too few": obligation(same, post=good, scope=2),
            "an argument past its width": evaluation(narrow, narrow_post, (256,)),
        }.items():
            with self.subTest(name):
                self.refused("OBLIGATION-SIGNATURE", [named], objects)

    def test_an_ill_typed_function_is_refused_by_verification(self):
        """Functions that only an obligation names are verified like the program's own; the evaluator trusts that."""
        narrow = bits_type(8)
        function, objects = built((B32,), B32, lambda b, x: b.op1(Operation.ADD_WRAP, (x, b.const(narrow, 1)), B32))
        post, post_objects = equals(1)
        named = [evaluation(function, post, (0,))]           # would hold if the types were ignored
        data = program(contract(named), (), [narrow, *objects, *post_objects, function, post, *named])
        status, (record, written) = self.build(data)
        self.assertEqual(status, 1, record)
        self.assertIsNone(written)
        self.assertNotIn(b"OBLIGATION", record)

        graph = GraphBuilder()                               # would trap if it were run before it is verified
        block = graph.block(B32)
        block.op1(Operation.ADD_WRAP, (block.params[0], block.const(narrow, 1)), B32)
        block.trap()
        traps = graph.function((B32,), (B32,))
        named = [evaluation(traps, post, (0,))]
        data = program(contract(named), (), [narrow, *graph.objects.values(), *post_objects, traps, post, *named])
        status, (record, written) = self.build(data)
        self.assertEqual(status, 1, record)
        self.assertNotIn(b"OBLIGATION", record)

    def test_the_first_failure_is_reported(self):
        same, same_objects = built((B32,), B32, lambda b, x: x)
        posts = [equals(value) for value in (1, 2, 3)]
        objects = [same, *same_objects, *(item for post, more in posts for item in (post, *more))]
        named = [evaluation(same, post, (1,)) for post, _ in posts]
        failing = min(named[1:], key=lambda item: item.cid)
        self.refused("OBLIGATION-REFUTED", named, objects, entity=failing)


if __name__ == "__main__":
    unittest.main()
