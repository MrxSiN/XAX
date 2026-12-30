"""ADR-550 (issue #457): ``xaxc verify`` of a program that carries ``xax-capabilities-v1``.

The rule is the native compiler's: the reference builds each store and accepts all of them, since to it a capability is
an ordinary affine resource.  ``XAXC`` names the compiler under test, else the pinned Linux seed; a seed of a release
before 0062 does not have the rules, so without ``XAXC`` the tests are not run until such a seed is pinned.
"""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import xax_build
import xax_compiler as X
from xax_compiler import (
    EffectDomain, Kind, Operation, ResourceFlags, SemanticObject, StoreReader, bits_type, effect_type, object_with_refs,
    resource_type, uleb, write_store,
)
from xax_build import (
    ArtifactKind, build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy,
)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_selfhost_seed import SEED_PATH

FIRST_RELEASE = 62
ROOT = Path(__file__).resolve().parents[1]

ALL, FILESYSTEM, NETWORK = 0x7000, 0x7001, 0x7002
CAP_FLAGS = ResourceFlags.AFFINE | ResourceFlags.PARTITIONABLE
B32 = bits_type(32)
FX = effect_type(EffectDomain.FILESYSTEM, 7)


def cap(kind=FILESYSTEM, state=7, moves=(), flags=CAP_FLAGS, instance=0):
    return resource_type(kind, state, flags=flags, instance=instance, transitions=moves)


WIDE = cap(state=7, moves=(1,))
READ = cap(state=1)


def carrier(identity=b"xax-capabilities-v1"):
    return SemanticObject.create(Kind.TARGET, uleb(len(identity)) + identity)


class Program:
    """The objects of one store; ``function`` adds a function to the module."""

    def __init__(self):
        self.objects, self.entries, self.members = [], [], []

    def function(self, parameters, returns, body, entry=True):
        graph = GraphBuilder()
        graph.track(*parameters, *returns)
        block = graph.block(*parameters)
        block.ret(*body(block, block.params))
        made = graph.function(tuple(parameters), tuple(returns))
        self.objects.extend(graph.objects.values())
        (self.entries if entry else self.objects).append(made)
        return made

    def data(self, mode=b"xax-capabilities-v1", check=True, carriers=()):
        """The canonical program store; ``mode`` is the carrier's identity, or None for no carrier.  ``carriers`` are
        further TARGET identities, such as export carriers."""
        target = X.x86_64_linux_exec_target()
        extra = [carrier(identity) for identity in (*carriers, *(() if mode is None else (mode,)))]
        module = object_with_refs(Kind.MODULE, (*self.entries, target, *self.members, *extra))
        root = object_with_refs(Kind.PROGRAM_ROOT, (module,))
        available = {item.cid: item for item in (*self.objects, *self.entries, *self.members, *extra, target, module, root)}
        reachable, pending = {}, [root.cid]
        while pending:
            cid = pending.pop()
            if cid not in reachable:
                reachable[cid] = available[cid]
                pending.extend(reachable[cid].references)
        data = write_store(root.cid, tuple(reachable.values()))
        if check:
            X.verify_store(StoreReader(data))
        return data


def kept(program, *types, **kwargs):
    """A function that returns the capabilities it takes."""
    return program.function(types, types, lambda block, values: values, **kwargs)


def foreign(program, inputs, outputs, symbol=b"grant"):
    declaration = X.foreign_function_symbol(b"libc.so.6", symbol, inputs, outputs, abi=X.SYSV_X86_64_C_ABI)
    program.objects.extend((*inputs, *outputs))

    def body(block, values):
        return block.op(Operation.CALL_FOREIGN, values, outputs, entity=declaration) if outputs else ()

    return program.function(inputs, outputs, body)


def foreign_split(program, capability, inputs, outputs):
    """A call of a foreign declaration that takes ``capability`` first; the caller keeps a copy, so only the
    declaration can be at fault."""
    declaration = X.foreign_function_symbol(b"libc.so.6", b"grant", (capability, *inputs), outputs, abi=X.SYSV_X86_64_C_ABI)
    program.objects.extend((capability, FX, *inputs, *outputs))

    def body(block, values):
        kept_copy, passed, effect = block.op(Operation.RESOURCE_SPLIT, (values[0], values[-1]), (capability, capability, FX))
        results = block.op(Operation.CALL_FOREIGN, (passed, *values[1:-1]), outputs, entity=declaration)
        return (kept_copy, *results, effect)

    program.function((capability, *inputs, FX), (capability, *outputs, FX), body)


def contract(program, inputs, outputs):
    made = X.call_contract(inputs, outputs, may_return=True, may_trap=False)
    program.objects.extend((*inputs, *outputs))
    program.members.append(made)


# -- accepted --------------------------------------------------------------------------------------------------------------
def return_all(program):
    kept(program, WIDE, FX)


def narrow_and_lend(program):
    lent = kept(program, READ, FX, entry=False)

    def body(block, values):
        whole, effect = values
        keep, part, effect = block.op(Operation.RESOURCE_SPLIT, (whole, effect), (WIDE, WIDE, FX))
        part, effect = block.op(Operation.RESOURCE_TRANSITION, (part, effect), (READ, FX))
        part, effect = block.op(Operation.CALL_DIRECT, (part, effect), (READ, FX), entity=lent)
        effect = block.op1(Operation.RESOURCE_DISCARD, (part, effect), FX)
        return keep, effect

    program.function((WIDE, FX), (WIDE, FX), body)


def split_and_join(program):
    def body(block, values):
        whole, effect = values
        left, right, effect = block.op(Operation.RESOURCE_SPLIT, (whole, effect), (WIDE, WIDE, FX))
        left, effect = block.op(Operation.RESOURCE_TRANSFER, (left, effect), (WIDE, FX))
        return block.op(Operation.RESOURCE_JOIN, (left, right, effect), (WIDE, FX))

    program.function((WIDE, FX), (WIDE, FX), body)


def foreign_returns(program):
    foreign(program, (READ, B32), (READ, B32))


def contract_returns(program):
    kept(program, B32)
    contract(program, (READ, B32), (B32, READ))


def two_kinds(program):
    kept(program, cap(ALL, 1), cap(NETWORK, 3), READ, FX)


def outside_range(program):
    # 0x6fff and 0x7010 are not capability kinds, so these are ordinary resources
    for kind in (0x6FFF, 0x7010):
        other = resource_type(kind, 1, flags=ResourceFlags.RELEASABLE)
        program.function((other, FX), (FX,), lambda block, values: (block.op1(Operation.RESOURCE_RELEASE, values, FX),))


ACCEPTED = (return_all, narrow_and_lend, split_and_join, foreign_returns, contract_returns, two_kinds, outside_range)


# -- rejected --------------------------------------------------------------------------------------------------------------
def with_type(made):
    def build(program):
        kept(program, made)

    return build


def drop(program):
    program.function((READ, FX), (FX,), lambda block, v: (block.op1(Operation.RESOURCE_DISCARD, v, FX),))


def drop_one_of_two(program):
    def body(block, values):
        first, second, effect = values
        return first, block.op1(Operation.RESOURCE_DISCARD, (second, effect), FX)

    program.function((READ, READ, FX), (READ, FX), body)


def return_narrower(program):
    program.function((WIDE, FX), (READ, FX), lambda block, v: block.op(Operation.RESOURCE_TRANSITION, v, (READ, FX)))


def drop_in_group_member(program):
    graph = GraphBuilder()
    graph.track(READ, FX)
    block = graph.block(READ, FX)
    block.nodes.append(X.Node(Operation.CALL_GROUP_MEMBER, block.params, (FX,), member=0))
    block.ret(X.ValueRef.node_result(0, 0, 0))
    graph.function((READ, FX), (FX,))
    body = next(item for item in graph.objects.values() if item.kind == Kind.GRAPH_FRAGMENT)
    group = X.recursion_group([X.RecursionMember(body, (READ, FX), (FX,))])
    program.entries.append(X.group_member_function(group, 0))
    program.objects.extend((*graph.objects.values(), group))


def contract_creates(program):
    kept(program, B32)
    contract(program, (B32,), (B32, READ))


def contract_takes(program):
    kept(program, B32)
    contract(program, (B32, READ), (B32,))


def foreign_creates(program):
    foreign(program, (B32,), (B32, WIDE))


def foreign_widens(program):
    foreign_split(program, READ, (), (WIDE,))


def foreign_keeps(program):
    foreign_split(program, READ, (B32,), (B32,))


def address(program):
    lent = kept(program, READ, FX, entry=False)
    element = X.call_interface_type((READ, FX), (READ, FX))
    pointer = X.call_interface_pointer_type((READ, FX), (READ, FX))
    program.objects.extend((element, pointer))
    program.function((), (pointer,), lambda block, v: (block.op1(Operation.FUNCTION_ADDRESS, (), pointer, entity=lent),))


def from_aggregate(program):
    """No type holds a capability inside it, so none can come out of an aggregate or a sum."""
    pair = X.tuple_type((READ, B32))
    program.objects.extend((READ, B32))
    program.function((pair,), (READ,), lambda block, v: (block.op1(Operation.AGGREGATE_GET, v, READ, attributes=(0,)),))


def from_sum(program):
    either = X.sum_type((B32, READ))
    program.objects.extend((READ, B32))
    program.function((either,), (READ,), lambda block, v: (block.op1(Operation.SUM_GET, v, READ, attributes=(1,)),))


def foreign_returns_two(program):
    foreign_split(program, READ, (), (READ, READ))


HIGH = (1 << 32) + 1   # a state the reader's 32-bit value would shorten to 1

RETURNED = b"a function returns every capability it takes"
MATCHED = b"a call contract or foreign declaration returns exactly the capabilities it takes"
CANONICAL = b"a capability type is affine and partitionable"
NARROWED = b"a capability transition keeps only rights of its source state"
REJECTED = {
    "type-linear": (with_type(cap(flags=ResourceFlags.PARTITIONABLE)), b"CAP-SOURCE", CANONICAL),
    "type-not-partitionable": (with_type(cap(flags=ResourceFlags.AFFINE)), b"CAP-SOURCE", CANONICAL),
    "type-releasable": (with_type(cap(flags=CAP_FLAGS | ResourceFlags.RELEASABLE)), b"CAP-SOURCE", CANONICAL),
    "type-acquirable": (with_type(cap(flags=CAP_FLAGS | ResourceFlags.ACQUIRABLE)), b"CAP-SOURCE", CANONICAL),
    "type-instance": (with_type(cap(instance=1)), b"CAP-SOURCE", CANONICAL),
    "type-unnamed-first": (with_type(cap(0x7009)), b"CAP-SOURCE", CANONICAL),
    "type-unnamed-last": (with_type(cap(0x700F)), b"CAP-SOURCE", CANONICAL),
    "type-state-beyond-a-byte": (with_type(cap(state=HIGH)), b"CAP-SOURCE", CANONICAL),
    "widen": (with_type(cap(state=1, moves=(7,))), b"CAP-NARROW", NARROWED),
    "move-to-a-shortened-state": (with_type(cap(state=1, moves=(HIGH + 1,))), b"CAP-NARROW", NARROWED),
    "move-sideways": (with_type(cap(state=3, moves=(1, 5))), b"CAP-NARROW", NARROWED),
    "drop": (drop, b"CAP-RETURN", RETURNED),
    "drop-one-of-two": (drop_one_of_two, b"CAP-RETURN", RETURNED),
    "return-narrower": (return_narrower, b"CAP-RETURN", RETURNED),
    "drop-in-group-member": (drop_in_group_member, b"CAP-RETURN", RETURNED),
    "contract-creates": (contract_creates, b"CAP-RETURN", MATCHED),
    "contract-takes": (contract_takes, b"CAP-RETURN", MATCHED),
    "foreign-creates": (foreign_creates, b"CAP-RETURN", MATCHED),
    "foreign-widens": (foreign_widens, b"CAP-RETURN", MATCHED),
    "foreign-keeps": (foreign_keeps, b"CAP-RETURN", MATCHED),
    "foreign-returns-two": (foreign_returns_two, b"CAP-RETURN", MATCHED),
    "address-of-a-taker": (address, b"CAP-SOURCE", b"no address is taken of a function that takes a capability"),
}

CARRIED = b"no carrier hands a function that takes a capability to foreign code"


def carriers_of(function):
    """TARGET identities that name ``function`` by its CID, as the export and class carriers do."""
    return (b"android-export-v1\x00pkg.Cls\x00run\x00" + function.cid,
            b"windows-pe-export-v1\x00run\x00" + function.cid,
            b"jvm-export-v1\x00pkg/Cls\x00run\x00" + function.cid,
            b"a-later-carrier\x00" + function.cid + b"\x00behind")


def resource_op(operation, parameters, results):
    """``results`` of one resource operation on the first ``parameters``; the reference refuses every one of these."""

    def build(program):
        program.objects.extend((*parameters, *results, FX))
        program.function((*parameters, FX), (*results, FX), lambda block, v: block.op(operation, v, (*results, FX)))

    return build


def acquire(program):
    program.objects.extend((READ, FX))
    program.function((FX,), (READ, FX), lambda block, v: block.op(Operation.RESOURCE_ACQUIRE, v, (READ, FX)))


def forged(operation, parameters, entity=None, **options):
    """A node of ``operation`` whose stated result is a capability that nothing gave it."""

    def build(program):
        program.objects.extend((*parameters, READ, B32, *((entity,) if entity is not None else ())))
        named = {} if entity is None else {"entity": entity}
        program.function(parameters, (READ,), lambda block, v: (block.op1(operation, v, READ, **named, **options),))

    return build


def forged_direct_call(program):
    program.objects.extend((READ, B32))
    number = kept(program, B32, entry=False)
    program.function((B32,), (READ,), lambda block, v: (block.op1(Operation.CALL_DIRECT, v, READ, entity=number),))


def forged_indirect_call(program):
    pointer = X.function_pointer_type()
    program.objects.append(X.opaque_type(X.OpaqueKind.FUNCTION))
    signature = X.call_contract((B32,), (B32,), may_return=True, may_trap=False)
    forged(Operation.CALL_INDIRECT, (pointer, B32), signature)(program)


def forged_branch(program):
    program.objects.extend((READ, B32))
    graph = GraphBuilder()
    graph.track(READ, B32)
    first, second = graph.block(B32), graph.block(READ)
    first.br(second, first.params[0])
    second.ret(*second.params)
    program.entries.append(graph.function((B32,), (READ,)))
    program.objects.extend(graph.objects.values())


def forged_load(program):
    memory, owner = X.effect_type(EffectDomain.MEMORY, 0), X.stack_owner_type()
    pointer = X.pointer_type(B32, X.Permission.READ | X.Permission.WRITE, 4)
    graph = GraphBuilder()
    graph.track(READ, B32)
    block = graph.block()
    where, token, state = block.op(Operation.STACK_ALLOC, (), (pointer, owner, memory), attributes=(4, 4))
    state = block.op1(Operation.STORE_BITS_LE, (where, block.const(B32, 0), state), memory, attributes=(4, 4))
    value, state = block.op(Operation.LOAD_BITS_LE, (where, state), (READ, memory), attributes=(4, 4))
    block.ret(value)
    program.entries.append(graph.function((), (READ,)))
    program.objects.extend((*graph.objects.values(), READ, B32, pointer, memory, owner))


NUMBER = X.foreign_function_symbol(b"libc.so.6", b"number", (B32,), (B32,), abi=X.SYSV_X86_64_C_ABI)

BASE_REFUSED = {
    "forged-by-a-foreign-call": forged(Operation.CALL_FOREIGN, (B32,), NUMBER),
    "forged-by-a-direct-call": forged_direct_call,
    "forged-by-an-indirect-call": forged_indirect_call,
    "forged-by-a-branch": forged_branch,
    "forged-by-a-load": forged_load,
    "forged-by-a-return": lambda program: (program.objects.extend((READ, B32)),
                                           program.function((B32,), (READ,), lambda block, v: v)),
    "transition-from-another-kind": resource_op(
        Operation.RESOURCE_TRANSITION, (resource_type(5, 1, flags=CAP_FLAGS, transitions=(7,)),), (WIDE,)),
    "transition-not-listed": resource_op(Operation.RESOURCE_TRANSITION, (READ,), (WIDE,)),
    "transfer-to-wider": resource_op(Operation.RESOURCE_TRANSFER, (READ,), (WIDE,)),
    "split-to-wider": resource_op(Operation.RESOURCE_SPLIT, (READ,), (READ, WIDE)),
    "join-of-two-rights": resource_op(Operation.RESOURCE_JOIN, (READ, WIDE), (WIDE,)),
    "join-of-two-grants": resource_op(Operation.RESOURCE_JOIN, (WIDE, WIDE), (WIDE,)),
    "acquire": acquire,
    "from-aggregate": from_aggregate,
    "from-sum": from_sum,
}


def large(extra):
    """21 functions of 3000 constants and one of ``extra``: objects enough to reach the compiler's bound."""
    program = Program()
    program.objects.append(B32)
    number = 0
    for count in (*[3000] * 21, extra):
        graph = GraphBuilder()
        graph.track(B32)
        block = graph.block(B32)
        value = block.params[0]
        for _ in range(count):
            value = block.op1(Operation.ADD_WRAP, (value, block.const(B32, number)), B32)
            number += 1
        block.ret(value)
        program.entries.append(graph.function((B32,), (B32,)))
        program.objects.extend(graph.objects.values())
    return program


def request(lossy) -> bytes:
    """A build request for x86-64 Linux whose entry splits, narrows and lends its capability, returns it and exits
    with status 0; ``lossy``: the lent function drops it instead."""
    api = linux_api()
    process, fs = api.process_effect, api.filesystem_effect
    program = Program()
    program.objects.extend(api.types)
    if lossy:
        lent = program.function((READ, fs), (fs,), lambda block, v: (block.op1(Operation.RESOURCE_DISCARD, v, fs),), entry=False)
    else:
        lent = kept(program, READ, fs, entry=False)
    graph = GraphBuilder()
    graph.track(READ, WIDE, process, fs, B32)
    block = graph.block(process, fs, WIDE)
    first, effect, whole = block.params
    keep, part, effect = block.op(Operation.RESOURCE_SPLIT, (whole, effect), (WIDE, WIDE, fs))
    part, effect = block.op(Operation.RESOURCE_TRANSITION, (part, effect), (READ, fs))
    results = block.op(Operation.CALL_DIRECT, (part, effect), (fs,) if lossy else (READ, fs), entity=lent)
    effect = results[0] if lossy else block.op1(Operation.RESOURCE_DISCARD, results, fs)
    status = block.const(B32, 0)
    first = block.op1(Operation.CALL_FOREIGN, (status, first), process, entity=api.exit_group)
    block.ret(status, first, effect, keep)
    entry = graph.function((process, fs, WIDE), (B32, process, fs, WIDE))
    program.objects.extend((*graph.objects.values(), READ, WIDE, B32))
    target = X.x86_64_linux_exec_target()
    module = object_with_refs(Kind.MODULE, (entry, carrier()))
    app = package(b"app", (module,), build_entries=((b"image", entry),))
    profile, policy = build_profile(), trust_policy()
    requested = build_request(app, b"image", target, profile, requested_artifacts=(ArtifactKind.NATIVE_IMAGE,))
    everything = (*program.objects, entry, carrier(), module, app, target, profile, policy, requested)
    with mock.patch.object(xax_build, "verify_object", lambda *a, **k: None), \
            mock.patch.object(xax_build, "verify_store", lambda *a, **k: None):
        resolution = resolve_packages(requested, everything, policy, b"resolver-v1", signatures=(), signature_verifier=None,
                                      external_inputs=None)
        return snapshot_store(resolution, everything).data


def pinned_release() -> int:
    lines = (ROOT / "bootstrap/RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class CapabilityValueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        given = os.environ.get("XAXC")
        if not given and pinned_release() < FIRST_RELEASE:
            raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")
        cls.compiler = str(Path(given).resolve() if given else SEED_PATH)

    def verify(self, data):
        with tempfile.TemporaryDirectory() as directory:
            store, record = Path(directory, "p.xax"), Path(directory, "p.rec")
            store.write_bytes(data)
            done = subprocess.run([self.compiler, "verify", store, record], capture_output=True)
            return done.returncode, record.read_bytes() if record.exists() else b""

    def test_accepted(self):
        for build in ACCEPTED:
            with self.subTest(build.__name__):
                program = Program()
                build(program)
                code, record = self.verify(program.data())
                self.assertEqual(code, 0, record)

    def test_refused_with_the_rule(self):
        for name, (build, rule, expected) in REJECTED.items():
            with self.subTest(name):
                program = Program()
                build(program)
                code, record = self.verify(program.data())
                self.assertEqual(code, 1, record)
                for part in (b"XAX.CAPABILITY", rule, expected):
                    self.assertIn(part, record)

    def test_a_carrier_hands_out_no_function_that_takes_one(self):
        for taking in (True, False):
            program = Program()
            made = kept(program, *((READ, FX) if taking else (B32,)), entry=False)
            kept(program, B32)
            program.objects.extend((READ, FX, B32))
            for identity in carriers_of(made):
                with self.subTest(taking=taking, identity=identity[:14]):
                    program.entries = [*program.entries[:1], made]
                    code, record = self.verify(program.data(carriers=(identity,)))
                    self.assertEqual(code, 1 if taking else 0, record)
                    if taking:
                        self.assertIn(b"CAP-SOURCE", record)
                        self.assertIn(CARRIED, record)

    def test_the_record_names_the_object(self):
        program = Program()
        made = program.function((READ, FX), (FX,), lambda block, v: (block.op1(Operation.RESOURCE_DISCARD, v, FX),))
        program.objects.extend((READ, FX))
        code, record = self.verify(program.data())
        self.assertEqual(code, 1, record)
        words = b"".join(made.cid[offset:offset + 8][::-1] for offset in range(0, 32, 8))  # a record holds four words
        self.assertTrue(record.endswith(words), record)

    def test_an_accepted_program_runs_and_a_refused_one_does_not_build(self):
        for lossy in (False, True):
            with self.subTest(lossy=lossy):
                with tempfile.TemporaryDirectory() as directory:
                    source, record = Path(directory, "request.xax"), Path(directory, "request.rec")
                    source.write_bytes(request(lossy))
                    artifact, snapshot = Path(directory, "program"), Path(directory, "snapshot.xax")
                    resolved = subprocess.run([self.compiler, "resolve", source, snapshot], capture_output=True)
                    # this store is already a snapshot, which resolve declines, but only after it has checked the program
                    self.assertEqual(resolved.returncode, 1 if lossy else 2, resolved.stderr)
                    done = subprocess.run([self.compiler, "build", source, artifact, record], capture_output=True)
                    if lossy:
                        self.assertEqual(done.returncode, 1, done.stderr)
                        self.assertIn(b"CAP-RETURN", artifact.read_bytes() if artifact.exists() else record.read_bytes())
                        continue
                    self.assertEqual(done.returncode, 0, done.stderr)
                    artifact.chmod(0o755)
                    self.assertEqual(subprocess.run([artifact], timeout=60).returncode, 0)

    def test_the_resource_rules_refuse_every_other_way(self):
        for name, build in BASE_REFUSED.items():
            with self.subTest(name):
                program = Program()
                build(program)
                data = program.data(check=False)
                with self.assertRaises(X.XaxError):
                    X.verify_store(StoreReader(data))
                code, record = self.verify(data)
                self.assertEqual(code, 1, record)

    def test_a_store_without_a_function_is_declined_not_accepted(self):
        """The record is written at the gate of a function; with none to check, a finding declines the store."""
        for name, build, mode, code in (("clean", lambda p: contract(p, (B32, READ), (B32, READ)), b"xax-capabilities-v1", 0),
                                        ("contract-creates", lambda p: contract(p, (B32,), (B32, READ)),
                                         b"xax-capabilities-v1", 2),
                                        ("other-version", lambda p: None, b"xax-capabilities-v2", 2),
                                        ("off", lambda p: contract(p, (B32,), (B32, READ)), None, 0)):
            with self.subTest(name):
                program = Program()
                build(program)
                done, record = self.verify(program.data(mode=mode, check=False))
                self.assertEqual(done, code, record)

    def test_the_largest_store_is_read_to_its_end(self):
        """The compiler takes a store of 65536 objects and declines one of 65537; the rules cover all of the former."""
        for extra, lossy, code in ((2483, False, 0), (2483, True, None), (2484, False, 2)):
            with self.subTest(extra=extra, lossy=lossy):
                program = large(extra)
                (drop if lossy else return_all)(program)
                data = program.data(check=False)
                done, record = self.verify(data)
                if code is None:
                    self.assertEqual(done, 1, record)
                    self.assertIn(b"CAP-RETURN", record)
                else:
                    self.assertEqual(done, code, record)

    def test_without_the_carrier_nothing_changes(self):
        for name, (build, _, _) in REJECTED.items():
            with self.subTest(name):
                program = Program()
                build(program)
                code, record = self.verify(program.data(mode=None))
                self.assertEqual(code, 0, record)

    def test_any_other_carrier_version_is_refused(self):
        for identity in (b"xax-capabilities", b"xax-capabilities-v2", b"xax-capabilities-v1x", b"xax-capabilities-v10"):
            with self.subTest(identity):
                program = Program()
                return_all(program)
                code, record = self.verify(program.data(mode=identity))
                self.assertEqual(code, 1, record)
                self.assertIn(b"CAP-CARRIER", record)


if __name__ == "__main__":
    unittest.main()
