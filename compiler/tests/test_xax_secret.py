"""ADR-531 (issue #351): ``secret<bits<N>>`` values in the native verifier.

Each rule has an accepted store and rejected stores; a rejected one is checked for its rule name.  The compiler under
test is ``$XAXC``, else this host's pinned seed.  A seed of a release before 0062 does not have the rules, so without
``XAXC`` the tests are not run until such a seed is pinned.
"""

from __future__ import annotations

import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import xax_native
from xax_compiler import (
    Block, FloatFormat, Kind, Node, Operation, RecursionMember, SemanticObject, Terminator, ValueRef, bits_type, call_contract,
    call_interface_pointer_type, call_interface_type, constant, float_type, foreign_function_symbol, function,
    graph_fragment, memory_effect_type, object_with_refs, pointer_type, recursion_group, stack_owner_type, sum_type,
    tuple_type, uleb, write_store, x86_64_linux_exec_target,
)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_native import bootstrap_dir
from xax_selfhost_diagnostics import decode_record

FIRST_RELEASE = 62
P, R = ValueRef.parameter, ValueRef.node_result
OBJECTS: dict[bytes, SemanticObject] = {}


def keep(obj: SemanticObject) -> SemanticObject:
    OBJECTS[obj.cid] = obj
    return obj


def secret(element: SemanticObject, body: bytes | None = None) -> SemanticObject:
    """``secret<element>``: form 12, then the width bytes of the ``bits`` element; its one reference is the element."""
    return keep(SemanticObject.create(Kind.TYPE, uleb(12) + element.body[1:] if body is None else body, (element.cid,)))


B1, B8, B32, B64, B128 = (keep(bits_type(n)) for n in (1, 8, 32, 64, 128))
S1, S8, S32, S64, S128 = (secret(item) for item in (B1, B8, B32, B64, B128))
PTR = keep(pointer_type(B32, alignment=4))
OWNER, MEM = keep(stack_owner_type()), keep(memory_effect_type())
ZERO64 = keep(constant(B64, 0))


def one(parameters, nodes, returns=(), result_types=()):
    """A function of one block: ``(function, graph)``."""
    graph = keep(graph_fragment([Block(tuple(parameters), tuple(nodes), Terminator.return_(tuple(returns)))]))
    return keep(function(graph, tuple(parameters), tuple(result_types)))


def blocks(parameters, items, result_types=()):
    graph = keep(graph_fragment(items))
    return keep(function(graph, tuple(parameters), tuple(result_types)))


def node(operation, operands, results, **rest):
    return Node(operation, tuple(operands), tuple(results), **rest)


def store(*functions) -> bytes:
    reached: dict[bytes, SemanticObject] = {}

    def add(obj):
        if obj.cid not in reached:
            reached[obj.cid] = obj
            for cid in obj.references:
                add(OBJECTS[cid])

    for item in functions:
        add(item)
    module = object_with_refs(Kind.MODULE, functions)
    root = object_with_refs(Kind.PROGRAM_ROOT, [module])
    return write_store(root.cid, [*reached.values(), module, root])


def declassify(value, type_):
    """The same-width zero extension to a public type: the only way out."""
    return node(Operation.INT_ZERO_EXTEND, (value,), (type_,))


def conceal(value, type_):
    return node(Operation.INT_ZERO_EXTEND, (value,), (type_,))


def binary(operation, a, b, type_):
    return node(operation, (a, b), (type_,))


def compare(a, b, type_, kind=1):
    return node(Operation.INT_COMPARE, (a, b), (type_,), attributes=(kind,))


def accepted_cases():
    x, y = P(0, 0), P(0, 1)
    ops = (Operation.ADD_WRAP, Operation.SUB_WRAP, Operation.BIT_XOR, Operation.BIT_AND, Operation.BIT_OR)
    yield "arithmetic", [one((S32, S32), [binary(op, x, y, S32) for op in ops] + [
        node(Operation.ROTATE_RIGHT, (x,), (S32,), attributes=(31,)), node(Operation.INT_TRUNCATE, (x,), (S8,)),
        node(Operation.INT_ZERO_EXTEND, (x,), (S64,)), compare(x, y, S1, 3)])]
    for name, bits, hidden in (("1", B1, S1), ("64", B64, S64), ("128", B128, S128)):
        yield f"conceal and declassify bits{name}", [one((bits,), [conceal(P(0, 0), hidden), declassify(R(0, 0), bits)],
                                                        (R(0, 1),), (bits,))]
    yield "conceal while widening or narrowing", [one((B8, B64), [conceal(P(0, 0), S32), node(
        Operation.INT_TRUNCATE, (P(0, 1),), (S8,))])]
    yield "compare, then declassify the result", [one((S32, S32), [compare(x, y, S1), declassify(R(0, 0), B1)], (R(0, 1),), (B1,))]
    keep_secret = one((S32,), [binary(Operation.BIT_XOR, P(0, 0), P(0, 0), S32)])
    yield "secret argument of a call", [keep_secret, one((B32,), [
        conceal(P(0, 0), S32), node(Operation.CALL_DIRECT, (R(0, 0),), (), entity=keep_secret)])]
    yield "secret block parameters and a public branch", [blocks((B1, S32), [
        Block((B1, S32), (), Terminator.conditional_branch(P(0, 0), 1, (P(0, 1),), 1, (P(0, 1),))),
        Block((S32,), (binary(Operation.ADD_WRAP, P(1, 0), P(1, 0), S32), declassify(R(1, 0), B32)),
              Terminator.return_((R(1, 1),)))], (B32,))]
    yield "secret parameter left unused", [one((keep(pointer_type(S8)), keep(tuple_type((S8, B8)))), [])]


def stack(value_type, offset, value, pointer=PTR):
    """stack.alloc, checked.store of ``value`` at ``offset``, stack.end (parameters follow the caller's)."""
    return [node(Operation.STACK_ALLOC, (), (pointer, OWNER, MEM), attributes=(4, 4)),
            node(Operation.CHECKED_STORE_BITS_LE, (R(0, 0, 0), offset, value, R(0, 0, 2)), (MEM,), attributes=(4, 1)),
            node(Operation.STACK_END, (R(0, 0, 1), R(0, 1, 0)), ())]


def rejected_cases():
    """``(name, rule, functions)``."""
    x, y = P(0, 0), P(0, 1)
    branch = lambda condition: blocks((S1,), [  # noqa: E731
        Block((S1,), (), Terminator.conditional_branch(condition, 1, (), 2, ())),
        Block((), (), Terminator.return_(())), Block((), (), Terminator.return_(()))])
    yield "branch on a secret parameter", "SECRET-BRANCH", [branch(P(0, 0))]
    yield "branch on a secret comparison", "SECRET-BRANCH", [blocks((S32,), [
        Block((S32,), (compare(x, x, S1),), Terminator.conditional_branch(R(0, 0), 1, (), 2, ())),
        Block((), (), Terminator.return_(())), Block((), (), Terminator.return_(()))])]
    yield "secret result", "SECRET-RESULT", [one((S32,), [], (x,), (S32,))]
    yield "composite secret result", "SECRET-RESULT", [one((keep(tuple_type((S8, B8))),), [], (x,), (keep(tuple_type((S8, B8))),))]
    for name, operation in (("udiv", Operation.UDIV), ("urem", Operation.UREM), ("mul", Operation.MUL_WRAP)):
        yield name, "SECRET-OP", [one((S32, S32), [binary(operation, x, y, S32)])]
    yield "aggregate of secrets", "SECRET-OP", [one((S8, B8), [node(Operation.AGGREGATE_MAKE, (x, y), (keep(tuple_type((S8, B8))),))])]
    yield "element of a secret aggregate", "SECRET-OP", [one((keep(tuple_type((S8, B8))),), [
        node(Operation.AGGREGATE_GET, (x,), (B8,), attributes=(1,))])]
    yield "tag of a secret sum", "SECRET-OP", [one((keep(sum_type((S8, B8))),), [node(Operation.SUM_TAG, (x,), (B8,))])]
    yield "pointer to a secret", "SECRET-MEMORY", [one((B64, B32), stack(B32, x, y, keep(pointer_type(S32, alignment=4))))]
    yield "secret into a public operation's float", "SECRET-OP", [one((S32,), [
        node(Operation.UINT_TO_FLOAT, (x,), (keep(float_type(FloatFormat.BINARY32)),))])]
    callee = one((S32,), [])
    interface = keep(call_interface_type((S32,), ()))
    code = keep(call_interface_pointer_type((S32,), ()))
    contract = keep(call_contract((S32,), (), may_return=True, may_trap=False))
    yield "indirect call", "SECRET-CALL", [callee, one((S32,), [
        node(Operation.FUNCTION_ADDRESS, (), (code,), entity=callee),
        node(Operation.CALL_INDIRECT, (R(0, 0), x), (), entity=contract)])]
    foreign = keep(foreign_function_symbol(b"libc.so.6", b"sink", (S32,), (), abi=b"sysv-x86_64-c"))
    yield "foreign call", "SECRET-CALL", [one((S32,), [node(Operation.CALL_FOREIGN, (x,), (), entity=foreign)])]
    yield "secret offset", "SECRET-MEMORY", [one((S64, B32), stack(B32, x, y))]
    yield "secret stored", "SECRET-MEMORY", [one((S32,), [node(Operation.CONSTANT, (), (B64,), entity=ZERO64), *_shift(
        stack(B32, R(0, 0), x))])]
    yield "comparison with a public result", "SECRET-FLOW", [one((S32, S32), [compare(x, y, B1)])]
    yield "widening to a public type", "SECRET-FLOW", [one((S8,), [node(Operation.INT_ZERO_EXTEND, (x,), (B32,))])]
    yield "declassify a composite", "SECRET-OP", [one((keep(tuple_type((S8, B8))),), [
        node(Operation.AGGREGATE_GET, (x,), (S8,), attributes=(0,))])]
    yield "truncation to a public type", "SECRET-FLOW", [one((S32,), [node(Operation.INT_TRUNCATE, (x,), (B8,))])]
    yield "declassify and widen", "SECRET-FLOW", [one((S8,), [declassify(x, B32)])]
    # exact types keep secret and public apart where a value only moves
    yield "secret plus public", "GRAPH-OP-TYPE", [one((S32, B32), [binary(Operation.ADD_WRAP, x, y, S32)])]
    yield "secret sum typed public", "SECRET-FLOW", [one((S32, S32), [binary(Operation.ADD_WRAP, x, y, B32)])]
    public = one((B32,), [])
    yield "secret into a public parameter", "GRAPH-CALL-CONTRACT", [public, one((S32,), [
        node(Operation.CALL_DIRECT, (x,), (), entity=public)])]
    yield "secret into a public block parameter", "GRAPH-BLOCK-PARAMETERS", [blocks((S32,), [
        Block((S32,), (), Terminator.branch(1, (x,))), Block((B32,), (), Terminator.return_(()))])]
    yield "secret of a secret", "TYPE-FORM-SUPPORTED", [one((secret(S8),), [])]
    yield "secret of a pointer", "TYPE-FORM-SUPPORTED", [one((secret(PTR),), [])]
    yield "secret with trailing bytes", "TYPE-FORM-SUPPORTED", [one((secret(B8, uleb(12) + uleb(8) + uleb(0)),), [])]
    yield "secret of another width", "TYPE-FORM-SUPPORTED", [one((secret(B8, uleb(12) + uleb(16)),), [])]


def graph_under_interface(graph_parameters, nodes, declared):
    """A function object whose parameter list disagrees with its graph's."""
    graph = keep(graph_fragment([Block(tuple(graph_parameters), tuple(nodes), Terminator.return_(()))]))
    return keep(function(graph, tuple(declared), ()))


def placement_cases():
    """The rules hold in every function of a store, not only in the first or only one: ``(name, rule, functions)``."""
    leak = one((S32, S32), [binary(Operation.UDIV, P(0, 0), P(0, 1), S32)])
    fine = one((B64,), [])
    other = one((B8,), [])
    for name, functions in (("after other functions", [fine, other, leak]), ("before other functions", [leak, fine, other])):
        yield name, "SECRET-OP", functions
    yield "in a callee", "SECRET-OP", [leak, one((B32,), [
        conceal(P(0, 0), S32), node(Operation.CALL_DIRECT, (R(0, 0), R(0, 0)), (), entity=leak)])]


def recursive_pair(operation, secret_argument=False):
    """A two-member recursion group.  The first member applies ``operation`` to a concealed copy of its parameter; its
    group call passes the parameter, or with ``secret_argument`` the copy to a member that takes a secret."""
    def member(parameters, nodes):
        return RecursionMember(keep(graph_fragment([Block(parameters, tuple(nodes), Terminator.return_(()))])), parameters, ())

    second_type = S32 if secret_argument else B32

    def pair(first_callee, second_callee):
        first = member((B32,), [conceal(P(0, 0), S32), binary(operation, R(0, 0), R(0, 0), S32),
                                node(Operation.CALL_GROUP_MEMBER, (R(0, 0) if secret_argument else P(0, 0),), (), member=first_callee)])
        argument = [declassify(P(0, 0), B32)] if secret_argument else []
        second = member((second_type,), [*argument, node(Operation.CALL_GROUP_MEMBER, (R(0, 0) if secret_argument else P(0, 0),), (),
                                                        member=second_callee)])
        return first, second

    # The member order is part of the group's form, and the reference writer that computes it does not know the type:
    # build both orders.  The compiler rejects the other one for its order.
    first, second = pair(0, 1)
    return [keep(recursion_group(list(members))) for members in (pair(1, 0), (second, first))]


def process_store(secret: bool, leak: bool = False) -> bytes:
    """A process that computes on two constants, secret or public, and exits with 61.  With ``leak`` the status is the
    secret low byte widened without declassification."""
    word, byte, bit = (S32, S8, S1) if secret else (B32, B8, B1)
    api, graph = linux_api(), GraphBuilder()
    block = graph.block(api.process_effect, api.filesystem_effect)
    process, filesystem = block.params
    a, b, limit = (block.const(B32, value) for value in (0x1234, 0x00FF, 0x00FF))
    if secret:
        a, b, limit = (block.op1(Operation.INT_ZERO_EXTEND, (value,), S32) for value in (a, b, limit))
    mixed = block.op1(Operation.BIT_XOR, (a, b), word)
    added = block.op1(Operation.ADD_WRAP, (mixed, b), word)
    turned = block.op1(Operation.ROTATE_RIGHT, (added,), word, attributes=(4,))
    low = block.op1(Operation.INT_TRUNCATE, (turned,), byte)
    wide = block.op1(Operation.INT_ZERO_EXTEND, (low,), word)
    below = block.op1(Operation.INT_COMPARE, (wide, limit), bit, attributes=(3,))
    if secret:
        wide = block.op1(Operation.INT_ZERO_EXTEND, (wide,), B32)
        below = block.op1(Operation.INT_ZERO_EXTEND, (below,), B1)
    status = block.op1(Operation.ADD_WRAP, (wide, block.op1(Operation.INT_ZERO_EXTEND, (below,), B32)), B32)
    if leak:
        status = block.op1(Operation.INT_ZERO_EXTEND, (low,), B32)
    process = block.op1(Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_group)
    block.ret(status, process, filesystem)
    entry = graph.function((api.process_effect, api.filesystem_effect), (B32, api.process_effect, api.filesystem_effect))
    target = x86_64_linux_exec_target()
    OBJECTS.update(graph.objects)
    for item in (*api.types, api.exit_group, entry, target):
        keep(item)
    return store(entry, target)


def _shift(nodes):
    """The same nodes one place later in their block (their node references move with them)."""
    def moved(value):
        return R(value.block, value.index + 1, value.result) if value.tag == R(0, 0).tag else value

    return [Node(item.operation, tuple(moved(v) for v in item.operands), item.result_types, entity=item.entity,
                 attributes=item.attributes) for item in nodes]


def pinned_release() -> int:
    lines = (bootstrap_dir() / "RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


class SecretTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if xax_native.native_host() is not None:
            raise unittest.SkipTest(f"UNAVAILABLE: {xax_native.native_host()}")
        given = os.environ.get("XAXC")
        if not given and pinned_release() < FIRST_RELEASE:
            raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")
        seed = bootstrap_dir() / ("windows/xaxc-windows-x86_64.exe" if sys.platform == "win32" else "seed/xaxc-linux-x86_64")
        cls.xaxc = str(Path(given).resolve() if given else seed)
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.directory = Path(temporary.name)

    def verify(self, data: bytes):
        path, output = self.directory / "store.xax", self.directory / "record.bin"
        path.write_bytes(data)
        output.unlink(missing_ok=True)
        status = subprocess.run([self.xaxc, "verify", str(path), str(output)], capture_output=True, timeout=900).returncode
        if status != 1:
            return {0: "accepted", 2: "declined"}.get(status, f"exit {status}"), None
        produced = output.read_bytes()
        return "rejected", decode_record([int.from_bytes(produced[k:k + 8], "little") for k in range(0, len(produced), 8)])

    def test_accepted(self):
        for name, functions in accepted_cases():
            with self.subTest(name):
                kind, record = self.verify(store(*functions))
                self.assertEqual(kind, "accepted", record)

    def test_rejected(self):
        for name, rule, functions in rejected_cases():
            with self.subTest(name):
                kind, record = self.verify(store(*functions))
                self.assertEqual(kind, "rejected")
                self.assertEqual(record.rule, rule, record)

    def test_every_function_is_checked(self):
        for name, rule, functions in placement_cases():
            with self.subTest(name):
                kind, record = self.verify(store(*functions))
                self.assertEqual(kind, "rejected")
                self.assertEqual(record.rule, rule, record)

    def group_rules(self, *arguments):
        """The rule each member order of a group is rejected for; ``None`` for an accepted one."""
        results = [self.verify(store(group)) for group in recursive_pair(*arguments)]
        return [None if kind == "accepted" else record.rule for kind, record in results]

    def test_a_group_call_takes_no_secret(self):
        rules = self.group_rules(Operation.BIT_XOR, True)
        self.assertNotIn(None, rules)
        self.assertIn("SECRET-CALL", rules)

    def lower(self, data: bytes, name: str):
        target = x86_64_linux_exec_target()
        (self.directory / "process.xax").write_bytes(data)
        (self.directory / "target.xax").write_bytes(write_store(target.cid, [target]))
        image = self.directory / name
        command = [self.xaxc, "lower", self.directory / "process.xax", self.directory / "target.xax", image]
        return subprocess.run(command, capture_output=True, timeout=900).returncode, image

    def test_lower_checks_before_it_erases(self):
        status, image = self.lower(process_store(True, leak=True), "leak")
        self.assertEqual(status, 1)
        words = image.read_bytes()
        record = decode_record([int.from_bytes(words[k:k + 8], "little") for k in range(0, len(words), 8)])
        self.assertEqual(record.rule, "SECRET-FLOW", record)

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: needs a Linux x86-64 host")
    def test_executed(self):
        """Conceal, compute, declassify: the program built from secret values exits as the public one does."""
        for secret_values in (False, True):
            with self.subTest(secret=secret_values):
                status, image = self.lower(process_store(secret_values), f"image{int(secret_values)}")
                self.assertEqual(status, 0)
                image.chmod(0o755)
                self.assertEqual(subprocess.run([image], timeout=60).returncode, 61)

    def test_recursion_group_members_are_checked(self):
        self.assertIn(None, self.group_rules(Operation.BIT_XOR))
        rules = self.group_rules(Operation.UDIV)
        self.assertNotIn(None, rules)
        self.assertIn("SECRET-OP", rules)

    def test_signature_cannot_hide_a_secret_parameter(self):
        """A caller of the declared interface must not be able to hand a secret to a graph that treats it as public."""
        kind, _record = self.verify(store(graph_under_interface((B32,), [], (S32,))))
        self.assertNotEqual(kind, "accepted")
        kind, _record = self.verify(store(graph_under_interface((S32,), [], (B32,))))
        self.assertNotEqual(kind, "accepted")

    def test_public_forms_of_the_rejected_programs_are_accepted(self):
        """The secret, not some other fault, is what rejects the memory and foreign cases."""
        foreign = keep(foreign_function_symbol(b"libc.so.6", b"sink", (B32,), (), abi=b"sysv-x86_64-c"))
        for name, functions in (
            ("foreign call", [one((B32,), [node(Operation.CALL_FOREIGN, (P(0, 0),), (), entity=foreign)])]),
            ("stack store", [one((B64, B32), stack(B32, P(0, 0), P(0, 1)))]),
        ):
            with self.subTest(name):
                kind, record = self.verify(store(*functions))
                self.assertEqual(kind, "accepted", record)


if __name__ == "__main__":
    unittest.main()
