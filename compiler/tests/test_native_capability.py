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
    ArtifactKind, BuildCapability, BuildCapabilityKind, CapabilityGrant, build_profile, build_request, package,
    resolve_packages, snapshot_store, trust_policy,
)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_selfhost_seed import SEED_PATH

FIRST_RELEASE = 62
ROOT = Path(__file__).resolve().parents[1]

ALL, FILESYSTEM, NETWORK, PROCESS, IO = 0x7000, 0x7001, 0x7002, 0x7003, 0x7008
CAP_FLAGS = ResourceFlags.AFFINE | ResourceFlags.PARTITIONABLE
B32 = bits_type(32)
FX = effect_type(EffectDomain.FILESYSTEM, 7)


def cap(kind=FILESYSTEM, state=7, moves=(), flags=CAP_FLAGS, instance=0):
    return resource_type(kind, state, flags=flags, instance=instance, transitions=moves)


WIDE = cap(state=7, moves=(1,))
READ = cap(state=1)
ANY = cap(ALL, 1)
EXIT_CAP = cap(PROCESS, 1)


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
    # a C declaration that names no effect domain needs `all`
    foreign(program, (ANY, B32), (ANY, B32))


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


# Ways to make a capability of another class, or to reach the rules' graph test through a second signature.
NET = cap(NETWORK, 1)
PLAIN = resource_type(5, 1, flags=CAP_FLAGS, transitions=(7,))


def shared_graph(program):
    """A graph with an indirect call and no parameter for `all`, named again by a signature that claims one."""
    pointer = X.function_pointer_type()
    signature = X.call_contract((B32,), (B32,), may_return=True, may_trap=False)
    program.objects.extend((pointer, X.opaque_type(X.OpaqueKind.FUNCTION), signature, B32, ANY))
    graph = GraphBuilder()
    graph.track(pointer, B32)
    block = graph.block(pointer, B32)
    block.ret(block.op1(Operation.CALL_INDIRECT, block.params, B32, entity=signature))
    made = graph.function((pointer, B32), (B32,))
    program.objects.extend(graph.objects.values())
    body = next(item for item in graph.objects.values() if item.kind == Kind.GRAPH_FRAGMENT)
    program.entries.extend((made, X.function(body, (pointer, B32, ANY), (B32, ANY))))


def into_memory(program):
    """A capability stored in a stack slot, which would make a copy that no signature shows."""
    memory, owner = X.effect_type(EffectDomain.MEMORY, 0), X.stack_owner_type()
    pointer = X.pointer_type(B32, X.Permission.READ | X.Permission.WRITE, 4)
    graph = GraphBuilder()
    graph.track(READ, B32)
    block = graph.block(READ)
    where, token, state = block.op(Operation.STACK_ALLOC, (), (pointer, owner, memory), attributes=(4, 4))
    state = block.op1(Operation.STORE_BITS_LE, (where, block.params[0], state), memory, attributes=(4, 4))
    block.op(Operation.STACK_END, (token, state), ())
    block.ret(*block.params)
    program.entries.append(graph.function((READ,), (READ,)))
    program.objects.extend((*graph.objects.values(), READ, B32, pointer, memory, owner))


BASE_REFUSED_B = {
    "transition-to-another-class": resource_op(Operation.RESOURCE_TRANSITION, (WIDE,), (cap(ALL, 1),)),
    "transfer-to-another-class": resource_op(Operation.RESOURCE_TRANSFER, (READ,), (NET,)),
    "transfer-from-a-plain-resource": resource_op(Operation.RESOURCE_TRANSFER, (PLAIN,), (READ,)),
    "split-to-another-class": resource_op(Operation.RESOURCE_SPLIT, (READ,), (READ, NET)),
    "split-from-a-plain-resource": resource_op(Operation.RESOURCE_SPLIT, (PLAIN,), (PLAIN, READ)),
    "join-into-another-class": resource_op(Operation.RESOURCE_JOIN, (READ, READ), (NET,)),
    "join-of-plain-resources": resource_op(Operation.RESOURCE_JOIN, (PLAIN, PLAIN), (READ,)),
    "stored-in-memory": into_memory,
    "forged-by-a-constant": lambda program: forged(Operation.CONSTANT, (), X.constant(B32, 1))(program),
    "graph-shared-with-all": shared_graph,
    "graph-of-a-member-claiming-all": lambda program: indirect_group(program, (), (ANY,)),
}
BASE_REFUSED.update(BASE_REFUSED_B)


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


def exit_call(process):
    """``exit_group`` as a declaration that takes a process capability."""
    api = linux_api()
    return X.foreign_function_symbol(b"linux", b"231", (B32, EXIT_CAP, process), (EXIT_CAP, process),
                                     abi=X.LINUX_X86_64_SYSCALL_ABI)


GRANTS = ("filesystem", "process")


def request(lossy, grants=GRANTS, target=None, resolved=True) -> bytes:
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
    graph.track(READ, WIDE, EXIT_CAP, process, fs, B32)
    block = graph.block(process, fs, WIDE, EXIT_CAP)
    first, effect, whole, ends = block.params
    keep, part, effect = block.op(Operation.RESOURCE_SPLIT, (whole, effect), (WIDE, WIDE, fs))
    part, effect = block.op(Operation.RESOURCE_TRANSITION, (part, effect), (READ, fs))
    results = block.op(Operation.CALL_DIRECT, (part, effect), (fs,) if lossy else (READ, fs), entity=lent)
    effect = results[0] if lossy else block.op1(Operation.RESOURCE_DISCARD, results, fs)
    status = block.const(B32, 0)
    leave = exit_call(process)
    ends, first = block.op(Operation.CALL_FOREIGN, (status, ends, first), (EXIT_CAP, process), entity=leave)
    block.ret(status, first, effect, keep, ends)
    entry = graph.function((process, fs, WIDE, EXIT_CAP), (B32, process, fs, WIDE, EXIT_CAP))
    program.objects.extend((*graph.objects.values(), READ, WIDE, EXIT_CAP, B32))
    target = target or X.x86_64_linux_exec_target()
    module = object_with_refs(Kind.MODULE, (entry, carrier()))
    wanted = tuple(BuildCapability(BuildCapabilityKind.WRITE_ARTIFACT, b"import:" + name.encode()) for name in grants)
    app = package(b"app", (module,), build_entries=((b"image", entry),), capabilities=wanted)
    profile = build_profile(grants=tuple(CapabilityGrant(b"app", item) for item in wanted))
    policy = trust_policy()
    requested = build_request(app, b"image", target, profile, requested_artifacts=(ArtifactKind.NATIVE_IMAGE,))
    everything = (*program.objects, entry, carrier(), module, app, target, profile, policy, requested)
    if not resolved:
        by_cid, reached, pending = {item.cid: item for item in everything}, {}, [requested.cid]
        while pending:
            cid = pending.pop()
            if cid not in reached:
                reached[cid] = by_cid[cid]
                pending.extend(by_cid[cid].references)
        return write_store(requested.cid, tuple(reached.values()))
    with mock.patch.object(xax_build, "verify_object", lambda *a, **k: None), \
            mock.patch.object(xax_build, "verify_store", lambda *a, **k: None):
        resolution = resolve_packages(requested, everything, policy, b"resolver-v1", signatures=(), signature_verifier=None,
                                      external_inputs=None)
        return snapshot_store(resolution, everything).data


# -- batch B: what a system call, a foreign declaration, an indirect call, unsafe code and a build need ---------------------
def system(number, *caps, template=None, operands=2, abi=None):
    """A function that takes ``caps`` and calls Linux system call ``number`` with them (and ``operands`` machine
    operands); ``template`` is the register template of the declaration."""

    def build(program):
        name = str(number).encode() if template is None else ("%s:%s" % (number, template)).encode()
        inputs = (*(B32,) * operands, *caps, FX)
        outputs = (*caps, FX)
        declaration = X.foreign_function_symbol(b"linux", name, inputs, outputs, abi=abi or X.LINUX_X86_64_SYSCALL_ABI)
        program.objects.extend((*inputs, *outputs))

        def body(block, values):
            return block.op(Operation.CALL_FOREIGN, values, outputs, entity=declaration)

        program.function(inputs, outputs, body)

    return build


def files(state):
    return cap(FILESYSTEM, state)


def net(state):
    return cap(NETWORK, state)


def openat(flags, state):
    return system(257, files(state), template="$0,$1,%s,0" % flags, operands=2 if flags != "$2" else 3)


def declared(*caps, library=b"libc.so.6", symbol=b"grant", abi=None, effects=()):
    """A function that takes ``caps`` and calls a declaration that takes and returns them."""

    def build(program):
        types = (*caps, *(effect_type(domain, 0) for domain in effects))
        declaration = X.foreign_function_symbol(library, symbol, types, types, abi=abi or X.SYSV_X86_64_C_ABI)
        program.objects.extend(types)

        def body(block, values):
            return block.op(Operation.CALL_FOREIGN, values, types, entity=declaration)

        program.function(types, types, body)

    return build


def raw_load(holder):
    """A declaration known by its identity states a result effect<unsafe>, and the function uses it for a raw load."""

    def build(program):
        unsafe, memory = effect_type(EffectDomain.UNSAFE, 1), X.memory_effect_type()
        owner, word = X.stack_owner_type(), X.bits_type(64)
        pointer = X.pointer_type(word, X.Permission.READ_WRITE, 8)
        caps = (EXIT_CAP, *((holder,) if holder else ()))
        declaration = X.foreign_function_symbol(b"linux", b"39", (EXIT_CAP,), (EXIT_CAP, unsafe),
                                                abi=X.LINUX_X86_64_SYSCALL_ABI)
        program.objects.extend((*caps, unsafe, memory, owner, word, pointer))

        def body(block, values):
            slot, held, frontier = block.op(Operation.STACK_ALLOC, (), (pointer, owner, memory), attributes=(8, 8))
            first, token = block.op(Operation.CALL_FOREIGN, values[:1], (EXIT_CAP, unsafe), entity=declaration)
            _, frontier, token = block.op(Operation.RAW_LOAD_BITS_LE, (slot, frontier, token), (word, memory, unsafe),
                                          attributes=(8, 8, 2))
            block.op(Operation.STACK_END, (held, frontier), ())
            return (first, *values[1:], token)

        program.function(caps, (*caps, unsafe), body)

    return build


def target_operation(holder):
    """A function with a target operation (a JNI table read) that takes ``holder``."""

    def build(program):
        import xax_jni
        table, memory = xax_jni.jni_native_table_pointer_type(), xax_jni.jni_memory_effect_type()
        result, target = X.function_pointer_type(), X.android_arm64_shared_target()
        extra = (holder,) if holder else ()
        parameters, returns = (table, memory, *extra), (result, memory, *extra)
        program.objects.extend((*xax_jni.jni_type_objects(), table, memory, result, target, *extra))

        def body(block, values):
            made = block.op(Operation.TARGET_OP, values[:2], (result, memory), entity=target,
                            attributes=(xax_jni.jni_native_operation("GetVersion"), X.AtomicScope.SYSTEM, 0, 0))
            return (*made, *values[2:])

        program.function(parameters, returns, body)

    return build


def indirect(holder, group=False):
    """A function that takes ``holder`` (or nothing) and calls through a function pointer."""

    def build(program):
        if group:
            return indirect_group(program, (holder,) if holder else (), (holder,) if holder else ())
        pointer = X.function_pointer_type()
        signature = X.call_contract((B32,), (B32,), may_return=True, may_trap=False)
        program.objects.extend((pointer, X.opaque_type(X.OpaqueKind.FUNCTION), signature, B32, *((holder,) if holder else ())))
        extra = (holder,) if holder else ()
        parameters, returns = (pointer, B32, *extra), (B32, *extra)
        graph = GraphBuilder()
        graph.track(*parameters, *returns)
        block = graph.block(*parameters)
        value = block.op1(Operation.CALL_INDIRECT, (block.params[0], block.params[1]), B32, entity=signature)
        block.ret(value, *block.params[2:])
        program.entries.append(graph.function(parameters, returns))
        program.objects.extend(graph.objects.values())

    return build


def indirect_group(program, extra, claimed):
    """A recursive group member that takes ``claimed``, over a graph written for ``extra``, with an indirect call.  A
    group call passes no code pointer, so the member takes the address itself."""
    pointer = X.call_interface_pointer_type((B32,), (B32,))
    signature = X.call_contract((B32,), (B32,), may_return=True, may_trap=False)
    program.objects.extend((pointer, X.call_interface_type((B32,), (B32,)), signature, B32, *extra, *claimed))
    number = kept(program, B32, entry=False)
    graph = GraphBuilder()
    graph.track(B32, pointer, *extra)
    block = graph.block(B32, *extra)
    where = block.op1(Operation.FUNCTION_ADDRESS, (), pointer, entity=number)
    value = block.op1(Operation.CALL_INDIRECT, (where, block.params[0]), B32, entity=signature)
    block.nodes.append(X.Node(Operation.CALL_GROUP_MEMBER, (value, *block.params[1:]), (B32, *extra), member=0))
    block.ret(*(X.ValueRef.node_result(0, 2, k) for k in range(1 + len(extra))))
    graph.function((B32, *extra), (B32, *extra))
    program.objects.extend(graph.objects.values())
    body = next(item for item in graph.objects.values() if item.kind == Kind.GRAPH_FRAGMENT)
    members = X.recursion_group([X.RecursionMember(body, (B32, *claimed), (B32, *claimed))])
    program.objects.append(members)
    program.entries.append(X.group_member_function(members, 0))


UNSAFE = effect_type(EffectDomain.UNSAFE, 0)


def unsafe(*caps):
    return lambda program: kept(program, *caps, UNSAFE)


AARCH64 = X.LINUX_AARCH64_SYSCALL_ABI
IMPORTED = {
    "write-with-io": system(1, cap(IO, 1)),
    "exit-with-process": system(231, EXIT_CAP),
    "openat-with-all-filesystem-rights": system(257, files(7)),
    "openat-read-only": openat("0", 1),
    "openat-read-only-close-on-exec": openat(str(0x80000 | 0x20000), 1),
    "openat-write-with-all-rights": openat("1", 7),
    "openat-read-only-aarch64": system(56, files(1), template="$0,$1,0,0", abi=AARCH64),
    "socket-with-connect": system(41, net(1)),
    "socket-with-listen": system(41, net(2)),
    "connect": system(42, net(1)),
    "bind": system(49, net(2)),
    "listen": system(50, net(2)),
    "accept4": system(288, net(2)),
    "connect-aarch64": system(203, net(1), abi=AARCH64),
    "unlisted-number-with-all": system(101, ANY),
    "any-number-with-all": system(257, ANY),
    "c-library-with-all": declared(ANY),
    "c-library-with-effects-and-all": declared(ANY, effects=(EffectDomain.FILESYSTEM,)),
    "unlisted-mprotect-with-all": system(10, ANY),
    "non-literal-number-with-all": system("$0", ANY),
    "startup-with-process": declared(EXIT_CAP, library=b"linux", symbol=b"argc", abi=X.LINUX_X86_64_STARTUP_ABI),
    "host-process": declared(EXIT_CAP, library=b"host.process", symbol=b"argument_count", abi=X.XAX_HOST_ABI),
    "kernel32-exit-process": declared(EXIT_CAP, library=b"kernel32.dll", symbol=b"ExitProcess", abi=b"win64-c"),
    "munmap-with-memory-map": system(11, cap(0x7004, 1)),
    "anonymous-mapping-with-memory-map": system(9, cap(0x7004, 1), template="0,$0,3,34,18446744073709551615,0",
                                                operands=1),
    "two-rights-from-two-values": system(257, files(1), files(6)),
}
HOST_MEMORY = {
    "%s-%s" % (library.decode(), symbol.decode()): (library, symbol)
    for library in (b"host.file", b"host.process") for symbol in (b"commit", b"reserve", b"free")
}
CLASSED = {
    "host-commit-with-memory-map": declared(cap(0x7004, 1), library=b"host", symbol=b"commit", abi=X.XAX_HOST_ABI),
    "host-file-commit-with-both": declared(files(7), cap(0x7004, 1), library=b"host.file", symbol=b"commit",
                                           abi=X.XAX_HOST_ABI),                                      # the classes that the cases above do not name, each with its bit
    "clock-gettime-with-time": system(228, cap(0x7005, 1)),
    "getrandom-with-random": system(318, cap(0x7006, 1)),
    "host-file-with-filesystem": declared(files(7), library=b"host.file", symbol=b"open", abi=X.XAX_HOST_ABI),
    "kernel32-std-handle-with-io": declared(cap(IO, 1), library=b"kernel32.dll", symbol=b"GetStdHandle", abi=b"win64-c"),
    "kernel32-heap-with-memory-map": declared(cap(0x7004, 1), library=b"kernel32.dll", symbol=b"GetProcessHeap",
                                              abi=b"win64-c"),
}
MISCLASSED = {
    **{name + "-without-memory-map": declared(files(7) if library == b"host.file" else EXIT_CAP, library=library,
                                              symbol=symbol, abi=X.XAX_HOST_ABI)
       for name, (library, symbol) in HOST_MEMORY.items()},
    "clock-gettime-with-random": system(228, cap(0x7006, 1)),
    "getrandom-with-time": system(318, cap(0x7005, 1)),
    "clock-gettime-with-device": system(228, cap(0x7007, 1)),
    "host-file-read-only": declared(files(1), library=b"host.file", symbol=b"open", abi=X.XAX_HOST_ABI),
    "host-file-with-process": declared(EXIT_CAP, library=b"host.file", symbol=b"open", abi=X.XAX_HOST_ABI),
    "kernel32-std-handle-with-process": declared(EXIT_CAP, library=b"kernel32.dll", symbol=b"GetStdHandle",
                                                 abi=b"win64-c"),
    "syscall-number-beyond-64-bits-with-a-class": system(18446744073709551617, files(7)),
    "syscall-number-beyond-32-bits-with-io": system((1 << 32) + 1, cap(IO, 1)),
}
UNIMPORTED = {
    "write-without-a-capability": system(1),
    "write-with-the-filesystem": system(1, files(7)),
    "openat-with-the-network": system(257, net(3)),
    "openat-write-with-read": openat("1", 1),
    "openat-read-write-with-read": openat("2", 1),
    "openat-create-with-read": openat("64", 1),
    "openat-truncate-with-read": openat("512", 1),
    "openat-flags-not-literal-with-read": openat("$2", 1),
    "openat-flags-beyond-32-bits-with-read": openat(str(1 << 32), 1),
    "openat-without-template-with-read": system(257, files(1)),
    "openat2-with-read": system(437, files(1), template="$0,$1,0,0"),
    "open-with-read": system(2, files(1), template="$0,0,0"),
    "openat-read-with-only-write": openat("0", 2),
    "listen-with-connect": system(50, net(1)),
    "connect-with-listen": system(42, net(2)),
    "sendto-with-connect": system(44, net(1)),
    "socket-with-neither-network-right": system(41, net(4)),
    "unlisted-number-with-a-class": system(101, files(7), net(3), EXIT_CAP, cap(IO, 1)),
    "c-library-with-a-class": declared(files(7)),
    "c-library-with-effects-and-its-class": declared(files(7), effects=(EffectDomain.FILESYSTEM,)),
    "unknown-symbol-with-classes": declared(files(7), cap(IO, 1), symbol=b"frobnicate", effects=(EffectDomain.IO,)),
    "unknown-library-with-classes": declared(EXIT_CAP, library=b"unheard-of.so.1", symbol=b"exit",
                                             effects=(EffectDomain.FILESYSTEM,)),
    "unknown-host-library": declared(EXIT_CAP, library=b"host.unheard", symbol=b"thing", abi=X.XAX_HOST_ABI),
    "kernel32-name-with-the-c-abi": declared(EXIT_CAP, library=b"kernel32.dll", symbol=b"ExitProcess"),
    "other-kernel32-import": declared(files(7), library=b"kernel32.dll", symbol=b"CreateFileW", abi=b"win64-c",
                                      effects=(EffectDomain.FILESYSTEM,)),
    "ioctl-with-classes": system(16, files(7), cap(IO, 1), net(3)),
    "mprotect-with-memory-map": system(10, cap(0x7004, 1)),
    "io-uring-with-classes": system(425, files(7), cap(IO, 1), net(3)),
    "clone-with-process": system(56, EXIT_CAP),
    "execve-with-process": system(59, EXIT_CAP),
    "other-mapping-with-memory-map": system(9, cap(0x7004, 1), template="0,$0,7,34,18446744073709551615,0",
                                            operands=1),
    "non-literal-number-with-classes": system("$0", files(7), cap(IO, 1), EXIT_CAP),
    "all-without-its-right": system(231, cap(ALL, 2)),
}
CALLED = {
    "target-operation-with-all": target_operation(ANY),
    "raw-load-with-all": raw_load(ANY),
    "indirect-with-all": indirect(ANY),
    "indirect-with-all-in-a-group": indirect(ANY, group=True),
    "unsafe-with-all": unsafe(ANY),
}
UNCALLED = {
    "target-operation-without": (target_operation(None), b"CAP-IMPORT"),
    "raw-load-of-a-declared-unsafe-effect": (raw_load(None), b"CAP-UNSAFE"),
    "target-operation-with-a-class": (target_operation(cap(0x7007, 1)), b"CAP-IMPORT"),
    "indirect-without": (indirect(None), b"CAP-INDIRECT"),
    "indirect-with-a-class": (indirect(files(7)), b"CAP-INDIRECT"),
    "indirect-with-all-without-its-right": (indirect(cap(ALL, 2)), b"CAP-INDIRECT"),
    "indirect-without-in-a-group": (indirect(None, group=True), b"CAP-INDIRECT"),
    "unsafe-without": (unsafe(), b"CAP-UNSAFE"),
    "unsafe-with-a-class": (unsafe(files(7)), b"CAP-UNSAFE"),
}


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

    def check(self, cases, code, *parts):
        for name, build in cases.items():
            with self.subTest(name):
                program = Program()
                build(program)
                done, record = self.verify(program.data(check=False))
                self.assertEqual(done, code, record)
                for part in parts:
                    self.assertIn(part, record)

    def test_a_declaration_takes_what_it_needs(self):
        self.check(IMPORTED, 0)
        self.check(UNIMPORTED, 1, b"XAX.CAPABILITY", b"CAP-IMPORT")
        self.check(CLASSED, 0)
        self.check(MISCLASSED, 1, b"XAX.CAPABILITY", b"CAP-IMPORT")

    def test_indirect_calls_and_unsafe_code_take_all(self):
        self.check(CALLED, 0)
        for name, (build, rule) in UNCALLED.items():
            self.check({name: build}, 1, b"XAX.CAPABILITY", rule)
        for name, (build, _) in UNCALLED.items():
            with self.subTest(name, carrier=False):
                program = Program()
                build(program)
                code, record = self.verify(program.data(mode=None, check=False))
                self.assertEqual(code, 0, record)

    def command(self, command, data):
        """Exit status of ``verify``, ``resolve`` or ``build`` and what it wrote; a built program is run."""
        with tempfile.TemporaryDirectory() as directory:
            source, out, record = (Path(directory, n) for n in ("request.xax", "out", "request.rec"))
            source.write_bytes(data)
            arguments = [self.compiler, command, source, out, *((record,) if command == "build" else ())]
            done = subprocess.run(arguments, capture_output=True)
            found = b"".join(p.read_bytes() for p in (out, record) if p.exists())
            if command == "build" and done.returncode == 0:
                out.chmod(0o755)
                self.assertEqual(subprocess.run([out], timeout=60).returncode, 0)
            return done.returncode, found

    def test_the_build_profile_grants_each_class(self):
        for grants in (GRANTS, ("all",), ("process", "filesystem", "network", "files")):
            with self.subTest(grants=grants):
                self.assertEqual(self.command("verify", request(False, grants, resolved=False))[0], 0)
                self.assertEqual(self.command("resolve", request(False, grants, resolved=False))[0], 0)
                code, record = self.command("build", request(False, grants))
                self.assertEqual(code, 0, record)
        for grants in ((), ("process",), ("filesystem",), ("files", "process"), ("filesystem2", "process")):
            for command, resolved in (("verify", False), ("resolve", False), ("build", True)):
                with self.subTest(grants=grants, command=command):
                    code, record = self.command(command, request(False, grants, resolved=resolved))
                    self.assertEqual(code, 1, record)
                    self.assertIn(b"CAP-GRANT", record)

    def test_verify_of_a_program_store_has_no_grants_and_build_needs_them(self):
        """``verify`` decides grants only for a store that holds a build request; a program store builds nothing."""
        program = Program()
        kept(program, EXIT_CAP)
        data = program.data()
        self.assertEqual(self.command("verify", data)[0], 0)
        for command in ("resolve", "build"):
            with self.subTest(command):
                self.assertNotEqual(self.command(command, data)[0], 0)

    def test_a_target_outside_the_rules_is_refused(self):
        for command in ("verify", "resolve"):
            with self.subTest(command):
                code, record = self.command(command, request(False, target=X.x86_64_windows_general_target(), resolved=False))
                self.assertEqual(code, 1, record)
                self.assertIn(b"CAP-TARGET", record)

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
