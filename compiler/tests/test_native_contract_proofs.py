"""ADR-554 amendment 2 (row 36 of issue #358): ``build`` proves a contract (BuildForm 8, scope 1) or rejects.

The proof is an evaluation of every input that meets the ranges and the precondition; the subject may then be named only
by direct calls, and by those only when the contract holds for all inputs of its types.  Each refusal has its rule, and
a failing input is reported by its place in the enumeration (the last parameter turns fastest).

The forms are the native compiler's; the tests skip with a pinned seed of a release before 0062 (``XAXC``).
"""

from __future__ import annotations

import os
import subprocess
import unittest

import xax_compiler as X
from xax_build import ArtifactKind, build_request, package, snapshot, trust_policy
from xax_compiler import (IntCompare, Kind, Operation, Permission, bits_type, group_member_function, object_with_refs,
                          uleb)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api

import test_native_restricted as R
import test_xax_selfhost_capability as C
from test_native_contracts import closure, contract, obligation
from test_native_evaluator import MEMORY, DEPTH, STEPS, built, summing
from test_native_restricted import LINUX
from test_xax_recursion import _graph, _group_call, factorial_group

B1, B8, B32, B64 = bits_type(1), bits_type(8), bits_type(32), bits_type(64)


def app(profile, body=None, objects=(), members=(), entries=()):
    """A snapshot store of a process that exits with ``body(block)`` (``bits<1>``; 1 without ``body``) under
    ``profile``.  ``members``: more functions of the module; ``entries``: more build entries of the package."""
    target, api = X.x86_64_linux_exec_target(), linux_api()
    graph = GraphBuilder()
    block = graph.block(api.process_effect)
    (process,) = block.params
    value, block = (block.const(B1, 1), block) if body is None else body(graph, block)
    status = block.op1(Operation.INT_ZERO_EXTEND, (value,), B32)
    state = process if block is graph.blocks[0] else block.params[0]
    state = block.op1(Operation.CALL_FOREIGN, (status, state), api.process_effect, entity=api.exit_group)
    block.ret(status, state)
    entry = graph.function((api.process_effect,), (B32, api.process_effect))
    module = object_with_refs(Kind.MODULE, (entry, *members))
    built_app = package(b"app", (module,), build_entries=((b"image", entry), *entries))
    policy = trust_policy()
    request = build_request(built_app, b"image", target, profile)
    record = snapshot(request, b"resolver-v1", policy, (built_app,))
    everything = {item.cid: item for item in (*objects, *graph.objects.values(), *api.types, *api.symbols, B1, B8, B32,
                                              B64, *members, entry, module, built_app, target, profile, policy,
                                              request, record)}
    return closure(record.cid, everything)


def library(profile, target, kind, entry, declarations, members, objects):
    """A snapshot store of a library whose module holds ``entry``, ``declarations`` and ``members``.  What a declaration
    names by the bytes of its identity need not be a member: something else, here an obligation, then refers to it."""
    module = object_with_refs(Kind.MODULE, (entry, *members, *declarations))
    built_app = package(b"app", (module,), build_entries=((b"image", entry),))
    policy = trust_policy()
    request = build_request(built_app, b"image", target, profile, requested_artifacts=(kind,))
    record = snapshot(request, b"resolver-v1", policy, (built_app,))
    everything = {item.cid: item for item in (*objects, *declarations, B1, B8, B32, B64, entry, module, built_app,
                                              target, profile, policy, request, record)}
    return closure(record.cid, everything)


def calls(*wanted):
    """A body that is 1 iff ``function(*arguments) == result`` for every ``(function, arguments, result, type)``."""
    def body(graph, block):
        every = block.const(B1, 1)
        for function, arguments, result, kind in wanted:
            operands = tuple(block.const(k, v) for k, v in arguments)
            value = block.op1(Operation.CALL_DIRECT, operands, kind, entity=function)
            same = block.op1(Operation.INT_COMPARE, (value, block.const(kind, result)), B1, attributes=(IntCompare.EQ,))
            every = block.op1(Operation.BIT_AND, (every, same), B1)
        return every, block
    return body


def equal(block, a, b):
    return block.op1(Operation.INT_COMPARE, (a, b), B1, attributes=(IntCompare.EQ,))


def differs(block, a, b):
    return block.op1(Operation.INT_COMPARE, (a, b), B1, attributes=(IntCompare.NE,))


def adder():
    """``add(a, b) = a + b`` on bytes, and ``post(a, b, r) = (r - a == b)``."""
    add = built((B8, B8), B8, lambda b, x, y: b.op1(Operation.ADD_WRAP, (x, y), B8))
    post = built((B8, B8, B8), B1, lambda b, x, y, r: equal(b, b.op1(Operation.SUB_WRAP, (r, x), B8), y))
    return add, post


def objects_of(*made):
    return [item for function, more in made for item in (function, *more)]


@unittest.skipIf("XAXC" not in os.environ and R.PINNED < R.FIRST_RELEASE,
                 "NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the proofs")
class ContractProofTests(unittest.TestCase):
    setUp = R.RestrictedProfileTests.setUp
    tearDown = R.RestrictedProfileTests.tearDown
    run_compiler = R.RestrictedProfileTests.run_compiler

    def build(self, data):
        return self.run_compiler("build", data, "artifact", "provenance")

    def accepted(self, named, objects, steps=STEPS, **how):
        profile = contract(named, steps=steps, depth=DEPTH, memory=MEMORY)
        status, (artifact, written) = self.build(app(profile, objects=[*objects, *named], **how))
        self.assertEqual(status, 0, artifact)
        self.assertIn(profile.cid, written)
        return artifact

    def refused(self, rule, named, objects, steps=STEPS, entity=None, actual=None, **how):
        profile = contract(named, steps=steps, depth=DEPTH, memory=MEMORY)
        status, (record, written) = self.build(app(profile, objects=[*objects, *named], **how))
        self.assertEqual(status, 1, (rule, record))
        self.assertIsNone(written)
        decoded = C.CapabilityTests.record(record)
        self.assertEqual(decoded.rule, rule, record)
        self.assertEqual(decoded.code, "XAX.META.BUDGET" if rule.startswith("META-") else "XAX.BUILD.OBLIGATION")
        self.assertEqual(decoded.entity, (entity or min(named, key=lambda item: item.cid)).cid.hex())
        if actual is not None:
            self.assertEqual(decoded.actual, actual, decoded)

    def run_image(self, image):
        path = self.work / "image"
        path.write_bytes(image)
        path.chmod(0o755)
        return subprocess.run([path], cwd=self.work, capture_output=True, timeout=120).returncode

    # -- proofs ---------------------------------------------------------------------------------------------------------
    def test_every_pair_of_bytes(self):
        add, post = adder()
        objects = objects_of(add, post)
        named = [obligation(add[0], post=post[0])]
        body = calls((add[0], ((B8, 200), (B8, 100)), 44, B8))
        image = self.accepted(named, objects, body=body)
        plain = app(contract(), objects=objects, body=body)
        status, (without, _) = self.build(plain)
        self.assertEqual((status, without), (0, image))  # a proof adds no byte
        if LINUX:
            self.assertEqual(self.run_image(image), 1)

    def test_a_wrong_function_is_refuted_at_its_first_input(self):
        post = adder()[1]
        sub = built((B8, B8), B8, lambda b, x, y: b.op1(Operation.SUB_WRAP, (x, y), B8))
        # x - y - x == y first fails at (0, 1), the second input
        self.refused("OBLIGATION-REFUTED", [obligation(sub[0], post=post[0])], objects_of(sub, post), actual=1)

    def test_the_order_of_the_inputs(self):
        same = built((B8,), B8, lambda b, x: x)
        for bad, low, high, place in ((0, 0, 255, 0), (255, 0, 255, 255), (6, 5, 7, 1)):
            post = built((B8, B8), B1, lambda b, x, r: differs(b, r, b.const(B8, bad)))
            named = [obligation(same[0], post=post[0], ranges=((0, low, high),))]
            self.refused("OBLIGATION-REFUTED", named, objects_of(same, post), actual=place)
        pair = built((B8, B8), B8, lambda b, x, y: b.op1(Operation.ADD_WRAP, (
            b.op1(Operation.MUL_WRAP, (x, b.const(B8, 10)), B8), y), B8))
        post = built((B8, B8, B8), B1, lambda b, x, y, r: differs(b, r, b.const(B8, 24)))
        # (0..2, 3..5): (2, 4) is input 2*3 + 1
        named = [obligation(pair[0], post=post[0], ranges=((0, 0, 2), (1, 3, 5)))]
        self.refused("OBLIGATION-REFUTED", named, objects_of(pair, post), actual=7)

    def test_a_precondition_and_a_range_limit_the_inputs(self):
        divide = built((B8,), B8, lambda b, x: b.op1(Operation.UDIV, (b.const(B8, 100), x), B8))
        post = built((B8, B8), B1, lambda b, x, r: b.op1(Operation.INT_COMPARE, (r, b.const(B8, 101)), B1,
                                                          attributes=(IntCompare.ULT,)))
        nonzero = built((B8,), B1, lambda b, x: differs(b, x, b.const(B8, 0)))
        objects = objects_of(divide, post, nonzero)
        self.refused("OBLIGATION-TRAP", [obligation(divide[0], post=post[0])], objects, actual=0)
        self.accepted([obligation(divide[0], pre=nonzero[0], post=post[0])], objects)
        self.accepted([obligation(divide[0], post=post[0], ranges=((0, 1, 255),))], objects)
        self.accepted([obligation(divide[0], ranges=((0, 1, 255),))], objects)  # no postcondition: it returns
        self.refused("OBLIGATION-TRAP", [obligation(divide[0], ranges=((0, 0, 255),))], objects)

    def test_predicates_that_trap(self):
        same = built((B8,), B8, lambda b, x: x)
        pre = built((B8,), B1, lambda b, x: equal(b, b.op1(Operation.UDIV, (b.const(B8, 8), x), B8), b.const(B8, 1)))
        post = built((B8, B8), B1, lambda b, x, r: equal(b, b.op1(Operation.UREM, (x, r), B8), b.const(B8, 0)))
        always = built((B8, B8), B1, lambda b, x, r: b.const(B1, 1))
        objects = objects_of(same, pre, post, always)
        self.refused("OBLIGATION-TRAP", [obligation(same[0], pre=pre[0], post=always[0])], objects, actual=0)
        self.refused("OBLIGATION-TRAP", [obligation(same[0], post=post[0])], objects, actual=0)

    def test_a_precondition_that_nothing_meets(self):
        same = built((B8,), B8, lambda b, x: x)
        never = built((B8,), B1, lambda b, x: b.const(B1, 0))
        one = built((B8,), B1, lambda b, x: equal(b, x, b.const(B8, 255)))
        wrong = built((B8, B8), B1, lambda b, x, r: b.const(B1, 0))
        objects = objects_of(same, never, one, wrong)
        self.refused("OBLIGATION-EMPTY", [obligation(same[0], pre=never[0], post=wrong[0])], objects)
        self.refused("OBLIGATION-REFUTED", [obligation(same[0], pre=one[0], post=wrong[0])], objects, actual=255)

    def test_the_ends_of_a_range_do_not_wrap(self):
        same = built((B64,), B64, lambda b, x: x)
        top = 2 ** 64 - 1
        post = built((B64, B64), B1, lambda b, x, r: equal(b, x, r))
        notop = built((B64, B64), B1, lambda b, x, r: differs(b, r, b.const(B64, top)))
        objects = objects_of(same, post, notop)
        for low in (top - 2, top):
            self.accepted([obligation(same[0], post=post[0], ranges=((0, low, top),))], objects, steps=64)
        self.accepted([obligation(same[0], post=post[0], ranges=((0, 0, 0),))], objects, steps=3)
        self.refused("OBLIGATION-REFUTED", [obligation(same[0], post=notop[0], ranges=((0, top - 2, top),))], objects,
                     actual=2)

    def test_too_many_inputs(self):
        for kind in (B32, B64):
            same = built((kind,), kind, lambda b, x: x)
            post = built((kind, kind), B1, lambda b, x, r: equal(b, x, r))
            self.refused("META-STEP-BUDGET", [obligation(same[0], post=post[0])], objects_of(same, post), steps=10000)
        never = built((B64,), B1, lambda b, x: b.const(B1, 0))
        same = built((B64,), B64, lambda b, x: x)
        post = built((B64, B64), B1, lambda b, x, r: equal(b, x, r))
        self.refused("META-STEP-BUDGET", [obligation(same[0], pre=never[0], post=post[0])],
                     objects_of(same, post, never), steps=10000)

    def test_the_steps_of_a_proof(self):
        """A step for each block and node: the subject 1, the postcondition 2, over 256 inputs."""
        same = built((B8,), B8, lambda b, x: x)
        post = built((B8, B8), B1, lambda b, x, r: equal(b, x, r))
        named = [obligation(same[0], post=post[0])]
        self.accepted(named, objects_of(same, post), steps=768)
        self.refused("META-STEP-BUDGET", named, objects_of(same, post), steps=767, actual=767)
        both = [*named, obligation(same[0], post=post[0], ranges=((0, 0, 255),))]  # one limit for the whole build
        self.accepted(both, objects_of(same, post), steps=1536)
        self.refused("META-STEP-BUDGET", both, objects_of(same, post), steps=1535, entity=max(both, key=lambda i: i.cid))

    def test_no_parameter_and_a_loop(self):
        seven = built((), B32, lambda b: b.const(B32, 7))
        is_seven = built((B32,), B1, lambda b, r: equal(b, r, b.const(B32, 7)))
        self.accepted([obligation(seven[0], post=is_seven[0])], objects_of(seven, is_seven))
        function, graph = summing()
        # 2 r == n (n - 1)
        post = built((B32, B32), B1, lambda b, n, r: equal(b, b.op1(Operation.ADD_WRAP, (r, r), B32), b.op1(
            Operation.MUL_WRAP, (n, b.op1(Operation.SUB_WRAP, (n, b.const(B32, 1)), B32)), B32)))
        objects = [*graph.objects.values(), function, *objects_of(post)]
        self.accepted([obligation(function, post=post[0], ranges=((0, 0, 100),))], objects)
        endless = GraphBuilder()
        entry, head = endless.block(B8, B8), endless.block(B1)
        head.br(head, head.params[0])
        entry.br(head, entry.const(B1, 1))
        loops = endless.function((B8, B8), (B1,))
        same = built((B8,), B8, lambda b, x: x)
        self.refused("META-STEP-BUDGET", [obligation(same[0], post=loops)],
                     [*objects_of(same), *endless.objects.values(), loops], steps=100000)

    def test_two_obligations_on_one_function(self):
        same = built((B8,), B8, lambda b, x: x)
        post = built((B8, B8), B1, lambda b, x, r: equal(b, x, r))
        wrong = built((B8, B8), B1, lambda b, x, r: differs(b, r, b.const(B8, 3)))
        objects = objects_of(same, post, wrong)
        good = obligation(same[0], post=post[0])
        self.accepted([good, obligation(same[0], post=post[0], ranges=((0, 0, 3),))], objects)
        bad = obligation(same[0], post=wrong[0])
        self.refused("OBLIGATION-REFUTED", [good, bad], objects, entity=bad)

    def test_signatures(self):
        same = built((B8,), B8, lambda b, x: x)
        post = built((B8, B8), B1, lambda b, x, r: equal(b, x, r))
        pre = built((B8,), B1, lambda b, x: b.const(B1, 1))
        wide_pre = built((B32,), B1, lambda b, x: b.const(B1, 1))
        long_pre = built((B8, B8), B1, lambda b, x, r: b.const(B1, 1))
        byte_pre = built((B8,), B8, lambda b, x: b.const(B8, 1))
        wide_post = built((B8, B32), B1, lambda b, x, r: b.const(B1, 1))
        short_post = built((B8,), B1, lambda b, x: b.const(B1, 1))
        pointer = X.pointer_type(B32, Permission.READ_WRITE, 4)
        points = built((pointer,), pointer, lambda b, x: x)
        memory = X.memory_effect_type()
        effects = built((memory,), memory, lambda b, x: x)
        everything = (same, post, pre, wide_pre, long_pre, byte_pre, wide_post, short_post, points, effects)
        objects = [*objects_of(*everything), pointer, memory]
        self.accepted([obligation(same[0], pre=pre[0], post=post[0], ranges=((0, 0, 255),))], objects)
        for name, item in {
            "a range of no parameter": obligation(same[0], post=post[0], ranges=((1, 0, 0),)),
            "a range past the width": obligation(same[0], post=post[0], ranges=((0, 0, 256),)),
            "a precondition of another width": obligation(same[0], pre=wide_pre[0], post=post[0]),
            "a precondition of another arity": obligation(same[0], pre=long_pre[0], post=post[0]),
            "a precondition of a byte": obligation(same[0], pre=byte_pre[0], post=post[0]),
            "a postcondition of another width": obligation(same[0], post=wide_post[0]),
            "a postcondition of another arity": obligation(same[0], post=short_post[0]),
            "a subject of pointers": obligation(points[0], post=post[0]),
            "a subject with an effect": obligation(effects[0], post=post[0]),
        }.items():
            with self.subTest(name):
                self.refused("OBLIGATION-SIGNATURE", [item], objects)

    def test_the_most_parameters(self):
        """A subject or predicate takes and returns at most 4096 values together; a postcondition takes the subject's."""
        for count, rule in ((4094, None), (4095, "OBLIGATION-SIGNATURE")):
            first = built((B8,) * count, B8, lambda b, *x: x[0])
            post = built((B8,) * (count + 1), B1, lambda b, *x: equal(b, x[0], x[-1]))
            named = [obligation(first[0], post=post[0], ranges=tuple((i, 0, 0) for i in range(count)))]
            if rule is None:
                self.accepted(named, objects_of(first, post))
            else:
                self.refused(rule, named, objects_of(first, post))

    def test_what_the_evaluator_does_not_run(self):
        post = built((B32, B32), B1, lambda b, x, r: b.const(B1, 1))
        graph = GraphBuilder()
        block = graph.block(B32)
        base, owner, memory = block.op(Operation.STACK_ALLOC, (), (X.pointer_type(B32, Permission.READ_WRITE, 4),
                                       X.stack_owner_type(), X.memory_effect_type()), attributes=(4, 4))
        memory = block.op1(Operation.STORE_BITS_LE, (base, block.params[0], memory), X.memory_effect_type(),
                           attributes=(4, 4))
        block.op(Operation.STACK_END, (owner, memory), ())
        block.ret(block.params[0])
        stores = graph.function((B32,), (B32,))
        self.refused("OBLIGATION-MEMORY", [obligation(stores, post=post[0])],
                     [*graph.objects.values(), *objects_of(post), stores])
        group, group_objects = factorial_group()
        member = group_member_function(group, 0)
        post = built((B32, B32), B1, lambda b, x, r: b.const(B1, 1))
        self.refused("OBLIGATION-RECURSION", [obligation(member, post=post[0])],
                     [*group_objects, *objects_of(post), member])

    # -- adversarial: each claim below is wrong at few inputs -------------------------------------------------------------
    def test_wrap_around_is_not_assumed(self):
        add = built((B8, B8), B8, lambda b, x, y: b.op1(Operation.ADD_WRAP, (x, y), B8))
        post = built((B8, B8, B8), B1, lambda b, x, y, r: b.op1(Operation.INT_COMPARE, (r, x), B1,
                                                                attributes=(IntCompare.UGE,)))
        objects = objects_of(add, post)
        self.refused("OBLIGATION-REFUTED", [obligation(add[0], post=post[0])], objects, actual=511)  # 1 + 255
        wide = built((B64, B64), B64, lambda b, x, y: b.op1(Operation.ADD_WRAP, (x, y), B64))
        post = built((B64, B64, B64), B1, lambda b, x, y, r: b.op1(Operation.INT_COMPARE, (r, x), B1,
                                                                   attributes=(IntCompare.UGE,)))
        top = 2 ** 64 - 1
        named = [obligation(wide[0], post=post[0], ranges=((0, top - 1, top), (1, 0, 2)))]
        self.refused("OBLIGATION-REFUTED", named, objects_of(wide, post), actual=2)

    def test_signed_forms(self):
        """Operations 91 and 92 (signed quotient and remainder) over every pair of bytes with a nonzero divisor."""
        quotient, remainder = (built((B8, B8), B8, lambda b, x, y, op=op: b.op1(op, (x, y), B8)) for op in (91, 92))
        ranges = ((1, 1, 255),)
        # -128 / -1 traps: a = 128, b = 255, at 128 * 255 + 254
        self.refused("OBLIGATION-TRAP", [obligation(quotient[0], ranges=ranges)], objects_of(quotient),
                     actual=128 * 255 + 254)

        def zero_at_the_edge(b, x, y, r):  # x != -128 or y != -1 or r == 0
            return b.op1(Operation.BIT_OR, (b.op1(Operation.BIT_OR, (differs(b, x, b.const(B8, 128)),
                         differs(b, y, b.const(B8, 255))), B1), equal(b, r, b.const(B8, 0))), B1)
        post = built((B8, B8, B8), B1, zero_at_the_edge)
        self.accepted([obligation(remainder[0], post=post[0], ranges=ranges)], objects_of(remainder, post))
        # a remainder has the sign of the dividend, not of the divisor: "r <s 128" is false first at (128, 3)
        positive = built((B8, B8, B8), B1, lambda b, x, y, r: b.op1(Operation.INT_COMPARE, (r, b.const(B8, 128)), B1,
                                                                     attributes=(IntCompare.ULT,)))
        self.refused("OBLIGATION-REFUTED", [obligation(remainder[0], post=positive[0], ranges=ranges)],
                     objects_of(remainder, positive), actual=128 * 255 + 2)

    def test_one_bit(self):
        add = built((B1, B1), B1, lambda b, x, y: b.op1(80, (x, y), B1))  # checked signed add: -1 + -1 traps
        self.refused("OBLIGATION-TRAP", [obligation(add[0], ranges=((0, 0, 1),))], objects_of(add), actual=3)

    def test_widths_above_64(self):
        for wide in (bits_type(65), bits_type(128)):
            same = built((wide,), wide, lambda b, x: x)
            post = built((wide, wide), B1, lambda b, x, r: equal(b, x, r))
            self.refused("OBLIGATION-SIGNATURE", [obligation(same[0], post=post[0])],
                         [*objects_of(same, post), wide])
            # a wide value inside: trunc(zext(x)) == x
            inside = built((B8,), B8, lambda b, x, w=wide: b.op1(Operation.INT_TRUNCATE, (b.op1(
                Operation.INT_ZERO_EXTEND, (x,), w),), B8))
            post = built((B8, B8), B1, lambda b, x, r: equal(b, x, r))
            self.refused("OBLIGATION-OPERATION", [obligation(inside[0], post=post[0])],
                         [*objects_of(inside, post), wide])

    def test_a_trap_in_a_callee(self):
        helper = built((B8,), B8, lambda b, x: b.op1(Operation.UDIV, (b.const(B8, 1), b.op1(
            Operation.SUB_WRAP, (x, b.const(B8, 5)), B8)), B8))
        outer = built((B8,), B8, lambda b, x: b.op1(Operation.CALL_DIRECT, (x,), B8, entity=helper[0]))
        self.refused("OBLIGATION-TRAP", [obligation(outer[0], ranges=((0, 0, 255),))], objects_of(helper, outer),
                     actual=5)

    def test_two_results_reach_the_postcondition_in_order(self):
        graph = GraphBuilder()
        block = graph.block(B8)
        (x,) = block.params
        block.ret(x, block.op1(Operation.ADD_WRAP, (x, block.const(B8, 1)), B8))
        pair = graph.function((B8,), (B8, B8))
        after = built((B8, B8, B8), B1, lambda b, x, a, c: equal(b, b.op1(Operation.SUB_WRAP, (c, a), B8),
                                                                   b.const(B8, 1)))
        before = built((B8, B8, B8), B1, lambda b, x, a, c: equal(b, b.op1(Operation.SUB_WRAP, (a, c), B8),
                                                                    b.const(B8, 1)))
        objects = [*graph.objects.values(), pair, *objects_of(after, before)]
        self.accepted([obligation(pair, post=after[0])], objects)
        self.refused("OBLIGATION-REFUTED", [obligation(pair, post=before[0])], objects, actual=0)

    def test_a_callee_that_uses_memory(self):
        graph = GraphBuilder()
        block = graph.block(B8)
        base, owner, memory = block.op(Operation.STACK_ALLOC, (), (X.pointer_type(B8, Permission.READ_WRITE, 1),
                                       X.stack_owner_type(), X.memory_effect_type()), attributes=(1, 1))
        memory = block.op1(Operation.STORE_BITS_LE, (base, block.params[0], memory), X.memory_effect_type(),
                           attributes=(1, 1))
        block.op(Operation.STACK_END, (owner, memory), ())
        block.ret(block.params[0])
        helper = graph.function((B8,), (B8,))
        outer = built((B8,), B8, lambda b, x: b.op1(Operation.CALL_DIRECT, (x,), B8, entity=helper))
        self.refused("OBLIGATION-MEMORY", [obligation(outer[0], ranges=((0, 0, 255),))],
                     [*graph.objects.values(), helper, *objects_of(outer)])

    def test_depth_and_memory_of_a_proof(self):
        same = built((B8,), B8, lambda b, x: x)
        outer = built((B8,), B8, lambda b, x: b.op1(Operation.CALL_DIRECT, (x,), B8, entity=same[0]))
        named = [obligation(outer[0], ranges=((0, 0, 255),))]
        for rule, depth, memory in (("META-CALL-DEPTH", 1, MEMORY), ("META-MEMORY-BUDGET", DEPTH, 72)):
            profile = contract(named, steps=STEPS, depth=depth, memory=memory)
            status, (record, written) = self.build(app(profile, objects=[*objects_of(same, outer), *named]))
            self.assertEqual((status, written), (1, None), record)
            self.assertEqual(C.CapabilityTests.record(record).rule, rule)

    def test_every_object_is_read(self):
        """The function that takes the address has the first, then the last, graph identity of the whole store."""
        same, objects, _, every = self.limited()
        address = X.call_interface_pointer_type((B8,), (B8,))
        objects = [*objects, address, X.call_interface_type((B8,), (B8,)), B64]
        for pick in (min, max):
            for seed in range(20000):
                graph = GraphBuilder()
                block = graph.block(B8)
                block.const(B64, seed)
                block.op1(Operation.FUNCTION_ADDRESS, (), address, entity=same[0])
                block.ret(block.params[0])
                taker = graph.function((B8,), (B8,))
                made = [*graph.objects.values(), taker]
                own = next(item for item in made if item.kind == Kind.GRAPH_FRAGMENT)
                body = calls((taker, ((B8, 7),), 7, B8))
                named = [every[0]]
                data = app(contract(named, steps=STEPS, depth=DEPTH, memory=MEMORY),
                           objects=[*objects, *made, *named], body=body)
                if own.cid == pick(X.StoreReader(data).object_cids):
                    break
            else:
                self.fail("no identity found")
            self.refused("OBLIGATION-CALLER", named, [*objects, *made], body=body)

    # -- callers --------------------------------------------------------------------------------------------------------
    def limited(self):
        """``same`` on bytes, with contracts that hold for some inputs only, and for all."""
        same = built((B8,), B8, lambda b, x: x)
        post = built((B8, B8), B1, lambda b, x, r: equal(b, x, r))
        small = built((B8,), B1, lambda b, x: b.op1(Operation.INT_COMPARE, (x, b.const(B8, 9)), B1,
                                                     attributes=(IntCompare.ULT,)))
        some = (obligation(same[0], post=post[0], ranges=((0, 0, 9),)), obligation(same[0], pre=small[0], post=post[0]),
                obligation(same[0], post=post[0], ranges=((0, 1, 255),)),
                obligation(same[0], post=post[0], ranges=((0, 0, 254),)))
        every = (obligation(same[0], post=post[0]), obligation(same[0], post=post[0], ranges=((0, 0, 255),)))
        return same, objects_of(same, post, small), some, every

    def test_a_caller_of_a_function_proved_for_some_inputs(self):
        same, objects, some, every = self.limited()
        body = calls((same[0], ((B8, 3),), 3, B8))  # also an argument inside the range: the build does not look
        for item in some:
            self.accepted([item], objects)  # nothing calls it
            self.refused("OBLIGATION-CALLER", [item], objects, body=body)
        for item in every:
            self.accepted([item], objects, body=body)

    def test_a_caller_through_another_function(self):
        same, objects, some, every = self.limited()
        twice = built((B8,), B8, lambda b, x: b.op1(Operation.CALL_DIRECT, (x,), B8, entity=same[0]))
        body = calls((twice[0], ((B8, 3),), 3, B8))
        objects = [*objects, *objects_of(twice)]
        self.refused("OBLIGATION-CALLER", [some[0]], objects, body=body)
        self.accepted([every[0]], objects, body=body)

    def test_entries_and_module_members(self):
        same, objects, some, every = self.limited()
        for item in (some[0], every[0]):
            self.refused("OBLIGATION-CALLER", [item], objects, members=(same[0],))
        member = app(contract((every[0],)), objects=[*objects, every[0]], members=(same[0],))
        self.assertEqual(self.run_compiler("verify", member, "record")[0], 0)
        self.refused("OBLIGATION-CALLER", [every[0]], objects, entries=((b"other", same[0]),))

    def test_a_declaration_that_names_the_function_by_identity(self):
        """A DLL export, the DLL entry point, a shared-object export and a JVM export hold their function's identity in
        their bytes and no reference to it.  A build refuses a contract on a function that one of them names."""
        entry = built((B32,), B32, lambda b, x: x)
        double = built((B32,), B32, lambda b, x: b.op1(Operation.ADD_WRAP, (x, x), B32))
        other = built((B32,), B32, lambda b, x: b.op1(Operation.MUL_WRAP, (x, x), B32))
        main = built((B64, B32, B64), B32, lambda b, handle, reason, reserved: reason)
        objects = objects_of(entry, double, other, main)

        def jvm(name, item):
            return X.target(b"jvm-export-v1" + uleb(7) + b"pkg/Key" + uleb(len(name)) + name + item[0].cid)

        dll = X.x86_64_windows_pe_target()
        cases = (
            ("windows export", dll, ArtifactKind.WINDOWS_DLL, (X.windows_export_symbol(entry[0], b"e"),
             X.windows_export_symbol(double[0], b"key")), double, ((0, 0, 9),)),
            ("windows entry point", dll, ArtifactKind.WINDOWS_DLL, (X.windows_export_symbol(entry[0], b"e"),
             X.windows_dllmain_symbol(main[0])), main, ((0, 0, 0), (1, 0, 9), (2, 0, 0))),
            ("shared object", X.android_arm64_shared_general_target(), ArtifactKind.NATIVE_IMAGE,
             (X.android_export_symbol(double[0], b"key"),), double, ((0, 0, 9),)),
            ("jvm", X.jvm_classfile_target(), ArtifactKind.JVM_LIBRARY_JAR,
             (jvm(b"entry", entry), jvm(b"key", double)), double, ((0, 0, 9),)),
        )
        for name, target, kind, declarations, subject, ranges in cases:
            with self.subTest(name):
                named = obligation(subject[0], ranges=ranges)
                unrelated = obligation(other[0], ranges=((0, 0, 9),))
                # the declarations are good (the named function a member, with and without another contract), then the
                # function that has the contract is named by its declaration alone
                for item, members, status in ((None, (subject[0],), 0), (unrelated, (subject[0],), 0), (named, (), 1)):
                    items = [] if item is None else [item]
                    profile = contract(items, steps=STEPS, depth=DEPTH, memory=MEMORY)
                    got, (artifact, written) = self.build(library(profile, target, kind, entry[0], declarations,
                                                                  members, [*objects, *items]))
                    self.assertEqual(got, status, artifact)
                record = C.CapabilityTests.record(artifact)
                self.assertEqual((record.rule, record.entity, written), ("OBLIGATION-CALLER", named.cid.hex(), None))

    def test_an_address_of_the_function(self):
        same, objects, some, every = self.limited()
        address = X.call_interface_pointer_type((B8,), (B8,))
        objects = [*objects, address, X.call_interface_type((B8,), (B8,))]

        def body(graph, block):
            block.op1(Operation.FUNCTION_ADDRESS, (), address, entity=same[0])
            return block.const(B1, 1), block
        plain = app(contract(), objects=[*objects], body=body)
        status, (image, _) = self.build(plain)
        self.assertEqual(status, 0, image)
        for item in (some[0], every[0]):
            self.refused("OBLIGATION-CALLER", [item], objects, body=body)

    def test_every_record_of_a_caller_is_read(self):
        """A caller with blocks, a branch, a trap, attributes and stack memory, then the call or the address."""
        same, objects, _, every = self.limited()
        address = X.call_interface_pointer_type((B8,), (B8,))
        objects = [*objects, address, X.call_interface_type((B8,), (B8,))]

        def made(named):
            graph = GraphBuilder()
            entry, bad, good = graph.block(B8), graph.block(), graph.block(B8)
            (x,) = entry.params
            base, owner, memory = entry.op(Operation.STACK_ALLOC, (), (X.pointer_type(B8, Permission.READ_WRITE, 1),
                                           X.stack_owner_type(), X.memory_effect_type()), attributes=(1, 1))
            memory = entry.op1(Operation.STORE_BITS_LE, (base, x, memory), X.memory_effect_type(), attributes=(1, 1))
            value, memory = entry.op(Operation.LOAD_BITS_LE, (base, memory), (B8, X.memory_effect_type()),
                                     attributes=(1, 1))
            entry.op(Operation.STACK_END, (owner, memory), ())
            entry.cbr(differs(entry, value, entry.const(B8, 200)), good, (value,), bad, ())
            bad.trap(b"two hundred")
            if named:
                good.op1(Operation.FUNCTION_ADDRESS, (), address, entity=same[0])
            good.ret(good.op1(Operation.CALL_DIRECT, good.params, B8, entity=same[0]))
            function = graph.function((B8,), (B8,))
            return function, [*graph.objects.values()]

        for named in (False, True):
            caller = made(named)
            how = dict(body=calls((caller[0], ((B8, 7),), 7, B8)))
            if named:
                self.refused("OBLIGATION-CALLER", [every[0]], [*objects, *objects_of(caller)], **how)
            else:
                image = self.accepted([every[0]], [*objects, *objects_of(caller)], **how)
                if LINUX:
                    self.assertEqual(self.run_image(image), 1)

    def test_a_member_of_a_recursion_group_that_calls_the_function(self):
        same, objects, some, every = self.limited()
        address = X.call_interface_pointer_type((B8,), (B8,))
        objects = [*objects, address, X.call_interface_type((B8,), (B8,))]

        def made(named):  # f(n) = n == 0 ? same(0) : f(n - 1)
            graph = GraphBuilder()
            entry = graph.block(B8)
            base, again = graph.block(), graph.block(B8)
            (n,) = entry.params
            entry.cbr(equal(entry, n, entry.const(B8, 0)), base, (), again, (n,))
            zero = base.const(B8, 0)
            if named:
                base.op1(Operation.FUNCTION_ADDRESS, (), address, entity=same[0])
            base.ret(base.op1(Operation.CALL_DIRECT, (zero,), B8, entity=same[0]))
            (m,) = again.params
            less = again.op1(Operation.SUB_WRAP, (m, again.const(B8, 1)), B8)
            again.ret(*_group_call(again, 0, (less,), (B8,)))
            fragment = _graph(graph)
            group = X.recursion_group([X.RecursionMember(fragment, (B8,), (B8,))])
            member = group_member_function(group, 0)
            return member, [*graph.objects.values(), fragment, group, member]

        for named in (False, True):
            member, more = made(named)
            body = calls((member, ((B8, 3),), 0, B8))
            if named:
                self.refused("OBLIGATION-CALLER", [every[0]], [*objects, *more], body=body)
            else:
                self.refused("OBLIGATION-CALLER", [some[0]], [*objects, *more], body=body)
                image = self.accepted([every[0]], [*objects, *more], body=body)
                if LINUX:
                    self.assertEqual(self.run_image(image), 1)

    def test_a_predicate_that_calls_the_function(self):
        same = built((B8,), B8, lambda b, x: x)
        again = built((B8, B8), B1, lambda b, x, r: equal(b, b.op1(Operation.CALL_DIRECT, (r,), B8, entity=same[0]), r))
        objects = objects_of(same, again)
        self.accepted([obligation(same[0], post=again[0])], objects)
        self.refused("OBLIGATION-CALLER", [obligation(same[0], post=again[0], ranges=((0, 0, 9),))], objects)


if __name__ == "__main__":
    unittest.main()
