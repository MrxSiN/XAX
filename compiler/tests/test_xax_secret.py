"""ADR-531 and ADR-546 (issue #351): ``secret<bits<N>>`` values, secret memory and secret results in the native verifier.

Each rule has an accepted store and rejected stores; a rejected one is checked for its rule name.  The compiler under
test is ``$XAXC``, else this host's pinned seed.  A seed of a release before 0062 does not have the rules, so without
``XAXC`` the tests are not run until such a seed is pinned.
"""

from __future__ import annotations

import base64
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import xax_native
from xax_build import ArtifactKind, build_profile, build_request, package, trust_policy
from benchmarks.linux_qsort import ELEMENTS_READ, VIEW, sort_program
from xax_compiler import (
    AtomicOrder, AtomicScope, Block, EffectDomain, FloatFormat, Kind, Node, Operation, Permission, RecursionMember, SemanticObject, StoreReader,
    Terminator, ValueRef, ForeignAllocatorContract, ForeignDeallocatorContract, bits_type, call_contract, call_interface_pointer_type, call_interface_type, constant, effect_type,
    float_type, foreign_function_symbol, function, graph_fragment, heap_view_type, memory_effect_type, object_with_refs, pointer_type,
    recursion_group, stack_owner_type, sum_type, tuple_type, uleb, write_store, x86_64_linux_exec_target,
    aarch64_linux_exec_target, android_arm64_shared_general_target, android_export_symbol, jvm_classfile_target, target as target_object,
    wasm32_browser_target, windows_dllmain_symbol, windows_export_symbol, x86_64_windows_pe_target,
)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_linux_aarch64 import aarch64_runner, linux_aarch64_api
from xax_native import bootstrap_dir
from xax_platform import posix_android_api, win32_kernel32_api
from xax_selfhost_diagnostics import decode_record
from xax_structured import Proc

FIRST_RELEASE = 62
P, R = ValueRef.parameter, ValueRef.node_result
INTEGER_OPERATIONS = range(79, 93)          # checked, saturating, signed division and remainder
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
ZERO8 = keep(constant(B8, 0))


def one(parameters, nodes, returns=(), result_types=()):
    """A function of one block: ``(function, graph)``."""
    graph = keep(graph_fragment([Block(tuple(parameters), tuple(nodes), Terminator.return_(tuple(returns)))]))
    return keep(function(graph, tuple(parameters), tuple(result_types)))


def blocks(parameters, items, result_types=()):
    graph = keep(graph_fragment(items))
    return keep(function(graph, tuple(parameters), tuple(result_types)))


def node(operation, operands, results, **rest):
    return Node(operation, tuple(operands), tuple(results), **rest)


def store(*functions, carriers=()) -> bytes:
    reached: dict[bytes, SemanticObject] = {}

    def add(obj):
        if obj.cid not in reached:
            reached[obj.cid] = obj
            for cid in obj.references:
                add(OBJECTS[cid])

    for item in (*functions, *carriers):
        add(item)
    module = object_with_refs(Kind.MODULE, (*functions, *carriers))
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
    yield "composite secret result", "SECRET-RESULT", [one((keep(tuple_type((S8, B8))),), [], (x,), (keep(tuple_type((S8, B8))),))]
    for name, operation in (("udiv", Operation.UDIV), ("urem", Operation.UREM), ("mul", Operation.MUL_WRAP)):
        yield name, "SECRET-OP", [one((S32, S32), [binary(operation, x, y, S32)])]
    # ADR-498: the checked and signed forms trap on their operands, so a secret one would be secret-dependent control
    for number in INTEGER_OPERATIONS:
        yield f"integer operation {number}", "SECRET-OP", [one((S32, S32), [node(number, (x, y), (S32,))])]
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


def secret_pointer(element, alignment=1, **rest):
    return keep(pointer_type(element, alignment=alignment, **rest))


def local(element, stored, size, loaded=None):
    """A stack block of ``size`` bytes over ``element``: store the parameter (of type ``parameter``, concealed to ``stored``),
    load it back as ``loaded`` and end the block.  The result is declassified where ``loaded`` is secret."""
    loaded = loaded or stored
    parameter = keep(bits_type(int.from_bytes(stored.body[1:2], "little")))
    pointer = secret_pointer(element, 8)
    hide = stored != parameter
    value = R(0, 2) if hide else P(0, 0)
    start = [node(Operation.STACK_ALLOC, (), (pointer, OWNER, MEM), attributes=(size, 8)),
             node(Operation.CONSTANT, (), (B64,), entity=ZERO64),
             conceal(P(0, 0), stored) if hide else node(Operation.CONSTANT, (), (B64,), entity=ZERO64)]
    store_at = node(Operation.STORE_BITS_LE, (R(0, 0, 0), value, R(0, 0, 2)), (MEM,), attributes=(size, 1))
    load_at = node(Operation.LOAD_BITS_LE, (R(0, 0, 0), R(0, 3)), (loaded, MEM), attributes=(size, 1))
    end = node(Operation.STACK_END, (R(0, 0, 1), R(0, 4, 1)), ())
    return one((parameter,), [*start, store_at, load_at, end])


def derived(element, result_element, operation, **rest):
    """``address.offset`` or ``pointer.cast`` of a secret pointer, then a store and a load through the result."""
    pointer = secret_pointer(element, 8)
    result = secret_pointer(result_element, 1)
    hide = result_element != B8
    return one((B8,), [node(Operation.STACK_ALLOC, (), (pointer, OWNER, MEM), attributes=(16, 8)),
                       node(operation, (R(0, 0, 0),), (result,), **rest),
                       conceal(P(0, 0), result_element) if hide else node(Operation.CONSTANT, (), (B64,), entity=ZERO64),
                       node(Operation.STORE_BITS_LE, (R(0, 1), R(0, 2) if hide else P(0, 0), R(0, 0, 2)), (MEM,), attributes=(1, 1)),
                       node(Operation.LOAD_BITS_LE, (R(0, 1), R(0, 3)), (result_element, MEM), attributes=(1, 1)),
                       node(Operation.STACK_END, (R(0, 0, 1), R(0, 4, 1)), ())])


def waived_load():
    """A stack block read by a raw load that waives initialization."""
    unsafe = keep(effect_type(EffectDomain.UNSAFE))
    return one((unsafe,), [node(Operation.STACK_ALLOC, (), (PTR, OWNER, MEM), attributes=(4, 4)),
                           node(Operation.RAW_LOAD_BITS_LE, (R(0, 0, 0), R(0, 0, 2), P(0, 0)), (B32, MEM, unsafe), attributes=(4, 4, 2)),
                           node(Operation.STACK_END, (R(0, 0, 1), R(0, 1, 1)), ())], (R(0, 1, 0), R(0, 1, 2)), (B32, unsafe))


def heap(element, use=None, release=None, allocator=None, initialized=True):
    """An ``mmap`` region (or one of ``allocator``) seen as ``element``, released whole by ``release(pointer, view type, memory type)`` (else
    ``munmap``); ``use(proc, api, raw, view, memory)`` returns the memory."""
    api = linux_api()
    memory_type, view_type = api.memory_effect, heap_view_type(16, initialized=initialized)
    pointer = pointer_type(element, Permission.READ_WRITE, 1, space=2)
    proc = Proc((("m", memory_type),))
    raw, owner, memory = proc.op(Operation.CALL_FOREIGN, (proc.const(16, B64), proc["m"]), (api.bytes_rw, api.heap_owner, memory_type),
                                 entity=allocator or api.mmap_anonymous)
    view, token, memory = proc.op(Operation.HEAP_VIEW, (raw, owner, memory), (pointer, view_type, memory_type), attributes=(16, 1))
    if use:
        memory = use(proc, api, raw, view, memory)
    release = release(pointer, view_type, memory_type) if release else api.munmap_view(pointer, 16)
    _status, memory = proc.op(Operation.CALL_FOREIGN, (view, token, memory), (B64, memory_type), entity=release)
    proc.ret(memory)
    built = proc.function((memory_type,))
    for item in (*api.types, allocator or api.mmap_anonymous, release, view_type, pointer, *proc.graph.objects.values()):
        keep(item)
    return built


def sink(pointer_cid_type):
    """A foreign function that takes a pointer and is not the release of a view."""
    api = linux_api()
    symbol = keep(foreign_function_symbol(b"libc.so.6", b"sink", (pointer_cid_type, api.memory_effect), (api.memory_effect,),
                                          abi=b"sysv-x86_64-c"))
    keep(pointer_cid_type)
    return symbol


def raw_reuse(proc, api, raw, view, memory):
    return proc.op1(Operation.CALL_FOREIGN, (raw, memory), api.memory_effect, entity=sink(api.bytes_rw))


def view_to_foreign(element):
    def use(proc, api, raw, view, memory):
        return proc.op1(Operation.CALL_FOREIGN, (view, memory), api.memory_effect,
                        entity=sink(pointer_type(element, Permission.READ_WRITE, 1, space=2)))
    return use


def release_without_contract(pointer, view_type, memory_type):
    """A foreign function with the signature of a release that does not declare one."""
    return keep(foreign_function_symbol(b"libc.so.6", b"drop", (pointer, view_type, memory_type), (B64, memory_type),
                                        abi=b"sysv-x86_64-c"))


def stack_pointer_to_foreign(contract, released=0):
    """A secret stack pointer reaches a foreign call that takes the token of a public view.  With ``contract`` the call
    releases that view, through another operand."""
    api = linux_api()
    memory_type, view_type = api.memory_effect, heap_view_type(16)
    public, hidden = pointer_type(B8, Permission.READ_WRITE, 1, space=2), secret_pointer(S8, 8)
    proc = Proc((("m", memory_type),))
    raw, owner, memory = proc.op(Operation.CALL_FOREIGN, (proc.const(16, B64), proc["m"]), (api.bytes_rw, api.heap_owner, memory_type),
                                 entity=api.mmap_anonymous)
    view, token, memory = proc.op(Operation.HEAP_VIEW, (raw, owner, memory), (public, view_type, memory_type), attributes=(16, 1))
    key, key_owner, key_memory = proc.op(Operation.STACK_ALLOC, (), (hidden, OWNER, MEM), attributes=(16, 8))
    operands = (view, token, key, memory) if contract else (key, token, memory)
    types = (public, view_type, hidden, memory_type) if contract else (hidden, view_type, memory_type)
    symbol = keep(foreign_function_symbol(b"libc.so.6", b"sink", types, (memory_type,), abi=b"sysv-x86_64-c",
                                          deallocator=ForeignDeallocatorContract(released, 1) if contract else None))
    memory = proc.op1(Operation.CALL_FOREIGN, operands, memory_type, entity=symbol)
    proc.op(Operation.STACK_END, (key_owner, key_memory), ())
    proc.ret(memory)
    built = proc.function((memory_type,))
    for item in (*api.types, api.mmap_anonymous, view_type, public, *proc.graph.objects.values()):
        keep(item)
    return built


def two_views():
    """A secret view and a public one of the same size; the release of the secret pointer takes the public view's token."""
    api = linux_api()
    memory_type, view_type = api.memory_effect, heap_view_type(16)
    public = pointer_type(B8, Permission.READ_WRITE, 1, space=2)
    hidden = keep(pointer_type(S8, Permission.READ_WRITE, 1, space=2))
    proc = Proc((("m", memory_type),))
    memory, views = proc["m"], []
    for element in (hidden, public):
        raw, owner, memory = proc.op(Operation.CALL_FOREIGN, (proc.const(16, B64), memory),
                                     (api.bytes_rw, api.heap_owner, memory_type), entity=api.mmap_anonymous)
        view, token, memory = proc.op(Operation.HEAP_VIEW, (raw, owner, memory), (element, view_type, memory_type),
                                      attributes=(16, 1))
        views.append((view, token))
    (secret_view, secret_token), (public_view, public_token) = views
    symbol = keep(foreign_function_symbol(b"libc.so.6", b"sink", (hidden, view_type, memory_type), (memory_type,),
                                          abi=b"sysv-x86_64-c", deallocator=ForeignDeallocatorContract(0, 1)))
    memory = proc.op1(Operation.CALL_FOREIGN, (secret_view, public_token, memory), memory_type, entity=symbol)
    release = api.munmap_view(public, 16)
    _status, memory = proc.op(Operation.CALL_FOREIGN, (public_view, secret_token, memory), (B64, memory_type), entity=release)
    proc.ret(memory)
    built = proc.function((memory_type,))
    for item in (*api.types, api.mmap_anonymous, release, view_type, public, *proc.graph.objects.values()):
        keep(item)
    return built


def wide(word, size):
    """A use of a heap view: the checked forms store a word of type ``word`` in ``size`` bytes and load it back."""
    def use(proc, api, raw, view, memory):
        value = proc.op1(Operation.INT_ZERO_EXTEND, (proc.const(1, B8),), word)
        memory = proc.op1(Operation.CHECKED_STORE_BITS_LE, (view, proc.const(0, B64), value, memory), api.memory_effect,
                          attributes=(size, 1))
        _loaded, memory = proc.op(Operation.CHECKED_LOAD_BITS_LE, (view, proc.const(0, B64), memory), (word, api.memory_effect),
                                  attributes=(size, 1))
        keep(word)
        return memory
    return use


def memory_accepted():
    identity = one((S32,), [], (P(0, 0),), (S32,))
    reader = one((secret_pointer(S32, 4),), [])
    yield "secret stack word", [local(S32, S32, 4)]
    yield "secret word over secret bytes", [heap(S8, wide(S64, 8))]
    yield "secret bytes", [local(S8, S8, 1)]
    yield "offset of a secret pointer", [derived(S8, S8, Operation.ADDRESS_OFFSET, attributes=(4,))]
    yield "cast of a secret pointer", [derived(S8, S8, Operation.POINTER_CAST)]
    yield "secret pointer to a callee", [one((), [
        node(Operation.STACK_ALLOC, (), (secret_pointer(S32, 4), OWNER, MEM), attributes=(4, 4)),
        node(Operation.CALL_DIRECT, (R(0, 0, 0),), (), entity=reader), node(Operation.STACK_END, (R(0, 0, 1), R(0, 0, 2)), ())])]
    yield "secret result of a module function", [identity, one((B32,), [
        conceal(P(0, 0), S32), node(Operation.CALL_DIRECT, (R(0, 0),), (S32,), entity=identity),
        declassify(R(0, 1), B32)], (R(0, 2),), (B32,))]
    yield "secret pointer parameter of a module function", [reader]
    yield "secret heap view", [heap(S8)]
    yield "public heap view in a store with secrets", [heap(B8, raw_reuse), one((S32,), [])]
    yield "waived load in a store without secrets", [waived_load()]
    yield "growable secret bytes", [heap(S8, growable(S64, S64)), one((S32,), [])]


def growable(stored, loaded):
    """A use of a heap view: store a word through the growable forms and load it back."""
    def use(proc, api, raw, view, memory):
        value = proc.op1(Operation.INT_ZERO_EXTEND, (proc.const(1, B8),), stored)
        memory = proc.op1(Operation.GROWABLE_STORE_BITS_LE, (view, proc.const(0, B64), proc.const(16, B64), value, memory),
                          api.memory_effect, attributes=(8, 1))
        _loaded, memory = proc.op(Operation.GROWABLE_LOAD_BITS_LE, (view, proc.const(0, B64), proc.const(16, B64), memory),
                                  (loaded, api.memory_effect), attributes=(8, 1))
        keep(stored)
        keep(loaded)
        return memory
    return use


def memory_rejected():
    """``(name, rule, functions)``."""
    returns = one((S32,), [], (P(0, 0),), (S32,))
    takes = one((secret_pointer(S32, 4),), [])
    keep(call_interface_type((S32,), (S32,)))
    keep(call_interface_type((secret_pointer(S32, 4),), ()))
    returns_code = keep(call_interface_pointer_type((S32,), (S32,)))
    takes_code = keep(call_interface_pointer_type((secret_pointer(S32, 4),), ()))
    yield "public load of secret memory", "SECRET-MEMORY", [local(S32, S32, 4, B32)]
    yield "secret load of public memory", None, [local(B32, B32, 4, S32)]
    yield "public store to secret memory", "SECRET-MEMORY", [local(S32, B32, 4, S32)]
    yield "secret store to public memory", "SECRET-MEMORY", [local(B32, S32, 4, B32)]
    yield "public word over secret bytes", "SECRET-MEMORY", [heap(S8, wide(B64, 8))]
    yield "secret word over public bytes", "SECRET-MEMORY", [heap(B8, wide(S64, 8)), one((S32,), [])]
    yield "offset to a public element", "SECRET-MEMORY", [derived(S8, B8, Operation.ADDRESS_OFFSET, attributes=(4,))]
    yield "cast to a public element", "SECRET-MEMORY", [derived(S8, B8, Operation.POINTER_CAST)]
    yield "address of secret storage", "SECRET-MEMORY", [one((), [
        node(Operation.STACK_ALLOC, (), (secret_pointer(S32, 4), OWNER, MEM), attributes=(4, 4)),
        node(Operation.POINTER_ADDRESS, (R(0, 0, 0),), (B64,)), node(Operation.STACK_END, (R(0, 0, 1), R(0, 0, 2)), ())])]
    yield "waived load", "SECRET-MEMORY", [waived_load(), one((S32,), [])]
    yield "allocator pointer used again", "SECRET-MEMORY", [heap(S8, raw_reuse)]
    yield "secret view to foreign code", "SECRET-CALL", [heap(S8, view_to_foreign(S8))]
    yield "address of a function with a secret result", "SECRET-CALL", [returns, one((), [
        node(Operation.FUNCTION_ADDRESS, (), (returns_code,), entity=returns)])]
    yield "address of a function with a secret parameter", "SECRET-CALL", [takes, one((), [
        node(Operation.FUNCTION_ADDRESS, (), (takes_code,), entity=takes)])]
    yield "release without a declared release", "SECRET-CALL", [heap(S8, release=release_without_contract)]
    yield "secret stack pointer beside another view's token", "SECRET-CALL", [stack_pointer_to_foreign(False)]
    yield "secret pointer that the release does not release", "SECRET-CALL", [stack_pointer_to_foreign(True)]
    yield "secret stack pointer released with a view's token", None, [stack_pointer_to_foreign(True, released=2)]
    yield "secret view released with another view's token", None, [two_views()]
    yield "release that also allocates", "SECRET-CALL", [reallocated()]
    yield "growable public word over secret bytes", "SECRET-MEMORY", [heap(S8, growable(B64, B64))]
    yield "public pointer cast to a secret one", "SECRET-MEMORY", [derived(B8, S8, Operation.POINTER_CAST)]
    takes_public = one((secret_pointer(B8),), [])
    yield "secret pointer into a public parameter", None, [takes_public, one((), [
        node(Operation.STACK_ALLOC, (), (secret_pointer(S8, 8), OWNER, MEM), attributes=(4, 8)),
        node(Operation.CALL_DIRECT, (R(0, 0, 0),), (), entity=takes_public), node(Operation.STACK_END, (R(0, 0, 1), R(0, 0, 2)), ())])]
    block = node(Operation.STACK_ALLOC, (), (secret_pointer(S32, 4), OWNER, MEM), attributes=(4, 4))
    end = node(Operation.STACK_END, (R(0, 0, 1), R(0, 0, 2)), ())
    yield "secret pointer declassified", "SECRET-OP", [one((), [block, node(Operation.INT_ZERO_EXTEND, (R(0, 0, 0),), (B64,)), end])]
    yield "secret pointer in an aggregate", "SECRET-OP", [one((B8,), [block, node(
        Operation.AGGREGATE_MAKE, (R(0, 0, 0), P(0, 0)), (keep(tuple_type((secret_pointer(S32, 4), B8))),)), end])]
    yield "atomic load of secret memory", "SECRET-MEMORY", [one((), [block, node(
        Operation.ATOMIC_LOAD, (R(0, 0, 0), R(0, 0, 2)), (S32, MEM),
        attributes=(int(AtomicOrder.SEQ_CST), int(AtomicScope.SYSTEM), 4)), node(Operation.STACK_END, (R(0, 0, 1), R(0, 1, 1)), ())])]
    yield "stack block of secret pointers", "SECRET-MEMORY", [one((), [
        node(Operation.STACK_ALLOC, (), (secret_pointer(secret_pointer(S32, 4), 8), OWNER, MEM), attributes=(8, 8)),
        node(Operation.STACK_END, (R(0, 0, 1), R(0, 0, 2)), ())])]


def public_release(pointer, view_type, memory_type):
    """A release that declares a public pointer for the secret one it would be given."""
    public = keep(pointer_type(B8, Permission.READ_WRITE, 1, space=2))
    return keep(foreign_function_symbol(b"libc.so.6", b"give_back", (public, view_type, memory_type), (B64, memory_type),
                                        abi=b"sysv-x86_64-c", deallocator=ForeignDeallocatorContract(0, 1)))


def renamed():
    """``(name, functions)``: a secret under a public type, so that it would leave with no declassification and no listed
    release.  The rules for graphs and calls, older than secrets, reject each."""
    def flow(items, results=(B32,)):
        graph = keep(graph_fragment(items))
        return keep(function(graph, (B32,), results))

    identity = one((S32,), [], (P(0, 0),), (S32,))
    takes = one((B32,), [])
    hidden = conceal(P(0, 0), S32)
    yield "release declared with a public pointer", [heap(S8, release=public_release)]
    yield "edge to a public block parameter", [flow([Block((B32,), (hidden,), Terminator.branch(1, (R(0, 0),))),
                                                     Block((B32,), (), Terminator.return_((P(1, 0),)))])]
    yield "argument to a public parameter", [takes, one((B32,), [hidden, node(Operation.CALL_DIRECT, (R(0, 0),), (), entity=takes)])]
    yield "returned as public", [one((B32,), [hidden], (R(0, 0),), (B32,))]
    yield "result of a callee declared public", [identity, one((B32,), [
        hidden, node(Operation.CALL_DIRECT, (R(0, 0),), (B32,), entity=identity)], (R(0, 1),), (B32,))]
    for name, result, declared in (("group call declares a public result", S32, B32), ("member returns it as public", B32, B32)):
        def member(callee):
            nodes = (hidden, node(Operation.CALL_GROUP_MEMBER, (P(0, 0),), (declared,), member=callee))
            graph = keep(graph_fragment([Block((B32,), nodes, Terminator.return_((R(0, 0),)))]))
            return RecursionMember(graph, (B32,), (result,))

        for order in ((1, 0), (0, 1)):
            yield f"{name} {order}", [keep(recursion_group([member(callee) for callee in order]))]


def plain_allocator(zeroed):
    """An allocation of the given size in bytes that declares whether it zeroes."""
    api = linux_api()
    memory_type = api.memory_effect
    return keep(foreign_function_symbol(
        b"libc.so.6", b"take_zeroed" if zeroed else b"take", (B64, memory_type), (api.bytes_rw, api.heap_owner, memory_type),
        abi=b"sysv-x86_64-c", allocator=ForeignAllocatorContract((0,), 0, 1, 16, zeroed)))


def declared_release(pointer, view_type, memory_type):
    """A release of the view it is given, for views that ``munmap_view`` does not take."""
    return keep(foreign_function_symbol(b"libc.so.6", b"give_back", (pointer, view_type, memory_type), (B64, memory_type),
                                        abi=b"sysv-x86_64-c", deallocator=ForeignDeallocatorContract(0, 1)))


def handed_out():
    """``(name, written, functions)``: a public stack block of eight or sixteen bytes reaches foreign code, or another way
    out of sight, in a program without any secret function of its own.  ``written`` says that every byte was written, from
    the start, by the block that allocates it before the pointer went anywhere else."""
    word = keep(pointer_type(B64, alignment=8))
    taker = keep(foreign_function_symbol(b"libc.so.6", b"sink", (word, MEM), (MEM,), abi=b"sysv-x86_64-c"))
    looker = keep(foreign_function_symbol(b"libc.so.6", b"sink", (word,), (), abi=b"sysv-x86_64-c"))
    pair, either = keep(tuple_type((word, B8))), keep(sum_type((word, B8)))
    alloc = lambda size=8: node(Operation.STACK_ALLOC, (), (word, OWNER, MEM), attributes=(size, 8))
    put = lambda pointer, memory: node(Operation.STORE_BITS_LE, (pointer, ZERO, memory), (MEM,), attributes=(8, 8))
    give = lambda pointer, memory: node(Operation.CALL_FOREIGN, (pointer, memory), (MEM,), entity=taker)
    end = lambda owner, memory: node(Operation.STACK_END, (owner, memory), ())
    ZERO = R(0, 0)
    zero = node(Operation.CONSTANT, (), (B64,), entity=ZERO64)
    ptr, owner, memory = R(0, 1, 0), R(0, 1, 1), R(0, 1, 2)
    start = [zero, alloc()]
    written = [*start, put(ptr, memory)]
    memory2 = R(0, 2)

    def straight(name, ok, nodes):
        return name, ok, [one((), nodes)]

    yield straight("unwritten block with its memory", False, [*start, give(ptr, memory), end(owner, R(0, 2))])
    yield straight("unwritten block, pointer only", False, [*start, node(Operation.CALL_FOREIGN, (ptr,), (), entity=looker), end(owner, memory)])
    yield straight("written block", True, [*written, give(ptr, memory2), end(owner, R(0, 3))])
    for name, ok, head, last in (("unwritten", False, start, memory), ("written", True, written, memory2)):
        at = len(head)
        yield straight(f"{name} block through a tuple", ok, [
            *head, node(Operation.CONSTANT, (), (B8,), entity=ZERO8), node(Operation.AGGREGATE_MAKE, (ptr, R(0, at)), (pair,)),
            node(Operation.AGGREGATE_GET, (R(0, at + 1),), (word,), attributes=(0,)), give(R(0, at + 2), last), end(owner, R(0, at + 3))])
        yield straight(f"{name} block through a sum", ok, [
            *head, node(Operation.SUM_MAKE, (ptr,), (either,), attributes=(0,)), node(Operation.SUM_GET, (R(0, at),), (word,), attributes=(0,)),
            give(R(0, at + 1), last), end(owner, R(0, at + 2))])
        yield f"{name} block through a block parameter", ok, [blocks((), [
            Block((), tuple(head), Terminator.branch(1, (ptr, owner, last))),
            Block((word, OWNER, MEM), (give(P(1, 0), P(1, 2)), end(P(1, 1), R(1, 0))), Terminator.return_(()))])]
        yield f"{name} block used by a later block", ok, [blocks((), [
            Block((), tuple(head), Terminator.branch(1, (owner, last))),
            Block((OWNER, MEM), (give(ptr, P(1, 1)), end(P(1, 0), R(1, 0))), Terminator.return_(()))])]
        inner = one((word,), [node(Operation.CALL_FOREIGN, (P(0, 0),), (), entity=looker)])
        yield f"{name} block to a callee", ok, [inner, one((), [
            *head, node(Operation.CALL_DIRECT, (ptr,), (), entity=inner), end(owner, last)])]
    half = lambda offset: node(Operation.ADDRESS_OFFSET, (ptr,), (word,), attributes=(offset,))
    yield straight("block written in two halves", True, [
        zero, alloc(16), put(ptr, memory), half(8), put(R(0, 3), R(0, 2)), give(ptr, R(0, 4)), end(owner, R(0, 5))])
    yield straight("half written block", False, [zero, alloc(16), put(ptr, memory), give(ptr, memory2), end(owner, R(0, 3))])
    yield straight("block written past a gap", False, [
        zero, alloc(16), half(8), put(R(0, 2), memory), give(ptr, R(0, 3)), end(owner, R(0, 4))])
    yield straight("block never written", False, [*start, end(owner, memory)])
    checked = lambda memory: node(Operation.CHECKED_STORE_BITS_LE, (ptr, ZERO, ZERO, memory), (MEM,), attributes=(8, 1))
    yield straight("block written only by a checked store", False, [*start, checked(memory), give(ptr, memory2), end(owner, R(0, 3))])
    yield straight("block written only by a checked store, never passed on", False, [*start, checked(memory), end(owner, memory2)])
    yield straight("checked store before the plain write", False, [
        *start, checked(memory), put(ptr, memory2), give(ptr, R(0, 3)), end(owner, R(0, 4))])
    yield straight("checked store after the plain write", True, [
        *written, checked(memory2), give(ptr, R(0, 3)), end(owner, R(0, 4))])
    yield "block written only in a later block", False, [blocks((), [
        Block((), tuple(start), Terminator.branch(1, (owner, memory))),
        Block((OWNER, MEM), (put(ptr, P(1, 1)), give(ptr, R(1, 0)), end(P(1, 0), R(1, 1))), Terminator.return_(()))])]


def group_with_a_block(written):
    """Both member orders of a recursion group whose first member passes a stack block to foreign code."""
    word = keep(pointer_type(B64, alignment=8))
    looker = keep(foreign_function_symbol(b"libc.so.6", b"sink", (word,), (), abi=b"sysv-x86_64-c"))

    def pair(first_callee, second_callee):
        nodes = [node(Operation.CONSTANT, (), (B64,), entity=ZERO64),
                 node(Operation.STACK_ALLOC, (), (word, OWNER, MEM), attributes=(8, 8))]
        memory = R(0, 1, 2)
        if written:
            nodes.append(node(Operation.STORE_BITS_LE, (R(0, 1, 0), R(0, 0), memory), (MEM,), attributes=(8, 8)))
            memory = R(0, 2)
        nodes += [node(Operation.CALL_FOREIGN, (R(0, 1, 0),), (), entity=looker),
                  node(Operation.STACK_END, (R(0, 1, 1), memory), ()),
                  node(Operation.CALL_GROUP_MEMBER, (P(0, 0),), (), member=first_callee)]
        back = [node(Operation.CALL_GROUP_MEMBER, (P(0, 0),), (), member=second_callee)]
        return [RecursionMember(keep(graph_fragment([Block((B32,), tuple(items), Terminator.return_(()))])), (B32,), ())
                for items in (nodes, back)]

    first, second = pair(0, 1)
    return [keep(recursion_group(list(members))) for members in (pair(1, 0), (second, first))]


def lend_entry_with_a_block(written):
    """The ``qsort_r`` program of the lend entries; its comparator passes a stack block to foreign code."""
    memory_type = linux_api().memory_effect
    word = keep(pointer_type(B64, alignment=8))
    looker = keep(foreign_function_symbol(b"libc.so.6", b"sink", (word,), (), abi=b"sysv-x86_64-c"))
    graph = GraphBuilder()
    block = graph.block(B64, B64, ELEMENTS_READ, VIEW, memory_type)
    _a, _b, view, token, memory = block.params
    key, owner, key_memory = block.op(Operation.STACK_ALLOC, (), (word, OWNER, MEM), attributes=(8, 8))
    if written:
        key_memory = block.op1(Operation.STORE_BITS_LE, (key, block.const(B64, 0), key_memory), MEM, attributes=(8, 8))
    block.op(Operation.CALL_FOREIGN, (key,), (), entity=looker)
    block.op(Operation.STACK_END, (owner, key_memory), ())
    block.ret(block.const(B32, 0), view, token, memory)
    triple = (ELEMENTS_READ, VIEW, memory_type)
    comparator = graph.function((B64, B64, *triple), (B32, *triple))
    objects = (B32, B64, OWNER, word, looker, *graph.objects.values())
    reader, entry, _target = sort_program(comparator=(comparator, objects))
    for item in (*objects, comparator):
        keep(item)

    def reach(cid):
        item = OBJECTS.get(cid) or keep(reader.get(cid))
        for reference in item.references:
            reach(reference)

    reach(entry.cid)
    return [comparator, entry]


def platform_allocations():
    """``(name, zeroed, functions)``: one call of an allocator of the platform tables, and its release."""
    win, posix = win32_kernel32_api(), posix_android_api()
    heap_alloc, heap_free, virtual_alloc = (
        next(item for item in win.symbols if name in item.body) for name in (b"HeapAlloc", b"HeapFree", b"VirtualAlloc"))
    for item in (*win.types, *win.symbols, *posix.types, *posix.symbols):
        keep(item)
    results = (win.heap_ptr_rw, win.heap_resource, MEM)

    def windows(allocate, arguments):
        return [one((B64, B32, MEM), [
            node(Operation.CALL_FOREIGN, (*arguments, P(0, 2)), results, entity=allocate),
            node(Operation.CALL_FOREIGN, (P(0, 0), P(0, 1), R(0, 0, 0), R(0, 0, 1), R(0, 0, 2)), (B32, MEM), entity=heap_free)],
            (R(0, 1, 1),), (MEM,))]

    yield "HeapAlloc", False, windows(heap_alloc, (P(0, 0), P(0, 1), P(0, 0)))
    yield "VirtualAlloc", True, windows(virtual_alloc, (P(0, 0), P(0, 0), P(0, 1), P(0, 1)))
    yield "malloc", False, [one((B64, MEM), [
        node(Operation.CALL_FOREIGN, (P(0, 0), P(0, 1)), (posix.byte_ptr_rw, posix.heap_resource, MEM), entity=posix.malloc),
        node(Operation.CALL_FOREIGN, (R(0, 0, 0), R(0, 0, 1), R(0, 0, 2)), (MEM,), entity=posix.free)], (R(0, 1),), (MEM,))]


def reallocated():
    """A declared release that also declares an allocation."""
    api = linux_api()
    memory_type, view_type = api.memory_effect, heap_view_type(16)
    hidden, public = keep(pointer_type(S8, Permission.READ_WRITE, 1, space=2)), pointer_type(B8, Permission.READ_WRITE, 1, space=2)
    proc = Proc((("m", memory_type),))
    raw, owner, memory = proc.op(Operation.CALL_FOREIGN, (proc.const(16, B64), proc["m"]), (api.bytes_rw, api.heap_owner, memory_type),
                                 entity=api.mmap_anonymous)
    view, token, memory = proc.op(Operation.HEAP_VIEW, (raw, owner, memory), (hidden, view_type, memory_type), attributes=(16, 1))
    symbol = keep(foreign_function_symbol(
        b"libc.so.6", b"move", (hidden, view_type, B64, memory_type), (api.bytes_rw, api.heap_owner, memory_type),
        abi=b"sysv-x86_64-c", allocator=ForeignAllocatorContract((2,), 0, 1, 16, True),
        deallocator=ForeignDeallocatorContract(0, 1)))
    raw, owner, memory = proc.op(Operation.CALL_FOREIGN, (view, token, proc.const(16, B64), memory),
                                 (api.bytes_rw, api.heap_owner, memory_type), entity=symbol)
    view, token, memory = proc.op(Operation.HEAP_VIEW, (raw, owner, memory), (public, view_type, memory_type), attributes=(16, 1))
    _status, memory = proc.op(Operation.CALL_FOREIGN, (view, token, memory), (B64, memory_type), entity=api.munmap_view(public, 16))
    proc.ret(memory)
    built = proc.function((memory_type,))
    for item in (*api.types, api.mmap_anonymous, api.munmap_view(public, 16), view_type, public, *proc.graph.objects.values()):
        keep(item)
    return built


def secret_entry_request():
    """A build request whose entry returns a secret, the entry being no member of the module.  Unresolved: the reference
    resolver does not know secret types."""
    api, graph = linux_api(), GraphBuilder()
    graph.track(*api.types, *api.symbols, B32, S32)
    block = graph.block(api.process_effect)
    (process,) = block.params
    status = block.op1(Operation.INT_ZERO_EXTEND, (block.const(B32, 1),), S32)
    block.ret(status, process)
    entry = graph.function((api.process_effect,), (S32, api.process_effect))
    return requested(entry, x86_64_linux_exec_target(), members=(one((B8,), []),),
                     objects=(*graph.objects.values(), *api.types, *api.symbols, B32, S32, entry))


def closed(request, *objects) -> bytes:
    """The store of an unresolved build request: every object that ``request`` reaches."""
    available = {**OBJECTS, **{item.cid: item for item in (*objects, request)}}
    everything, pending = {}, [request.cid]
    while pending:
        cid = pending.pop()
        if cid not in everything:
            everything[cid] = available[cid]
            pending.extend(available[cid].references)
    return write_store(request.cid, tuple(everything.values()))


def requested(entry, target, artifact=ArtifactKind.NATIVE_IMAGE, members=(), carriers=(), objects=()) -> bytes:
    """A build request for ``entry``; its module holds ``members`` and ``carriers`` (else ``entry``)."""
    module = object_with_refs(Kind.MODULE, (*(members or (entry,)), *carriers))
    app = package(b"app", (module,), build_entries=((b"image", entry),))
    profile, policy = build_profile(), trust_policy()
    request = build_request(app, b"image", target, profile, requested_artifacts=(artifact,))
    return closed(request, *objects, *carriers, module, app, target, profile, policy)


def export_request(container: str, hidden: str) -> bytes:
    """A build request of a library with one public entry and one exported function.  ``hidden``: which part of the
    exported function's signature is secret ("result", "parameter" or "").  Unresolved, like ``secret_entry_request``."""
    entry = one((B32,), [], (P(0, 0),), (B32,))
    if hidden == "result":
        exported = one((B32,), [conceal(P(0, 0), S32)], (R(0, 0),), (S32,))
    elif hidden == "parameter":
        exported = one((S32,), [declassify(P(0, 0), B32)], (R(0, 0),), (B32,))
    else:
        exported = one((B32,), [binary(Operation.ADD_WRAP, P(0, 0), P(0, 0), B32)], (R(0, 0),), (B32,))
    if container == "windows":
        carriers = (windows_export_symbol(exported, b"key"),)
        target, artifact = x86_64_windows_pe_target(), ArtifactKind.WINDOWS_DLL
    elif container == "android":
        carriers = (android_export_symbol(exported, b"key"),)
        target, artifact = android_arm64_shared_general_target(), ArtifactKind.NATIVE_IMAGE
    else:
        carriers = tuple(target_object(b"jvm-export-v1" + uleb(7) + b"pkg/Key" + uleb(len(name)) + name + item.cid)
                         for name, item in ((b"entry", entry), (b"key", exported)))
        target, artifact = jvm_classfile_target(), ArtifactKind.JVM_LIBRARY_JAR
    return requested(entry, target, artifact, (entry, exported), carriers)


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


def process_api(arch):
    """``(platform table, target)`` of a Linux process."""
    if arch == "aarch64":
        return linux_aarch64_api(), aarch64_linux_exec_target()
    return linux_api(), x86_64_linux_exec_target()


def process_store(secret: bool, leak: bool = False, arch: str = "x86_64", request: bool = False) -> bytes:
    """``process_entry`` as a store for ``lower``, or as an unresolved build request."""
    entry, target = process_entry(secret, leak, arch)
    return requested(entry, target) if request else store(entry, target)


def process_entry(secret: bool, leak: bool = False, arch: str = "x86_64"):
    """A process that computes on two constants, secret or public, and exits with 61.  With ``leak`` the status is the
    secret low byte widened without declassification."""
    word, byte, bit = (S32, S8, S1) if secret else (B32, B8, B1)
    (api, target), graph = process_api(arch), GraphBuilder()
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
    OBJECTS.update(graph.objects)
    for item in (*api.types, api.exit_group, entry, target):
        keep(item)
    return entry, target


def memory_process(hidden: bool, arch: str = "x86_64", request: bool = False) -> bytes:
    """A process that keeps words in secret (or public) bytes, on the stack and on the heap, gets one back through a callee's
    result, and exits with 5 + 56."""
    byte, wide, word = (S8, S64, S32) if hidden else (B8, B64, B32)
    (api, target), graph = process_api(arch), GraphBuilder()
    stack_pointer = secret_pointer(byte, 8)
    heap_pointer = keep(pointer_type(byte, Permission.READ_WRITE, 1, space=2))
    view_type = heap_view_type(16)
    reader = one((stack_pointer, OWNER, MEM), [node(Operation.LOAD_BITS_LE, (P(0, 0), P(0, 2)), (byte, MEM), attributes=(1, 1))],
                 (R(0, 0, 0), P(0, 1), R(0, 0, 1)), (byte, OWNER, MEM))
    block = graph.block(api.process_effect, api.filesystem_effect, api.memory_effect)
    process, filesystem, memory = block.params
    local, owner, frame = block.op(Operation.STACK_ALLOC, (), (stack_pointer, OWNER, MEM), attributes=(8, 8))
    zero, first = block.const(B8, 0), block.const(B64, 0x1122334455667705)
    if hidden:
        zero, first = block.op1(Operation.INT_ZERO_EXTEND, (zero,), S8), block.op1(Operation.INT_ZERO_EXTEND, (first,), S64)
    # a plain store of byte 0 makes it readable by the callee; the checked word over the same bytes then holds 5 there
    frame = block.op1(Operation.STORE_BITS_LE, (local, zero, frame), MEM, attributes=(1, 1))
    frame = block.op1(Operation.CHECKED_STORE_BITS_LE, (local, block.const(B64, 0), first, frame), MEM, attributes=(8, 1))
    low, owner, frame = block.op(Operation.CALL_DIRECT, (local, owner, frame), (byte, OWNER, MEM), entity=reader)
    block.op(Operation.STACK_END, (owner, frame), ())
    raw, heap_owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 16), memory),
                                       (api.bytes_rw, api.heap_owner, api.memory_effect), entity=api.mmap_anonymous)
    view, token, memory = block.op(Operation.HEAP_VIEW, (raw, heap_owner, memory), (heap_pointer, view_type, api.memory_effect),
                                   attributes=(16, 1))
    second = block.const(B32, 56)
    if hidden:
        second = block.op1(Operation.INT_ZERO_EXTEND, (second,), S32)
    memory = block.op1(Operation.CHECKED_STORE_BITS_LE, (view, block.const(B64, 4), second, memory), api.memory_effect, attributes=(4, 1))
    high, memory = block.op(Operation.CHECKED_LOAD_BITS_LE, (view, block.const(B64, 4), memory), (word, api.memory_effect),
                            attributes=(4, 1))
    release = api.munmap_view(heap_pointer, 16)
    _status, memory = block.op(Operation.CALL_FOREIGN, (view, token, memory), (B64, api.memory_effect), entity=release)
    status = block.op1(Operation.ADD_WRAP, (block.op1(Operation.INT_ZERO_EXTEND, (low,), word), high), word)
    if hidden:
        status = block.op1(Operation.INT_ZERO_EXTEND, (status,), B32)
    process = block.op1(Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_group)
    block.ret(status, process, filesystem, memory)
    effects = (api.process_effect, api.filesystem_effect, api.memory_effect)
    entry = graph.function(effects, (B32, *effects))
    OBJECTS.update(graph.objects)
    for item in (*api.types, api.mmap_anonymous, release, api.exit_group, view_type, heap_pointer, stack_pointer, reader, entry, target):
        keep(item)
    return requested(entry, target) if request else store(entry, target)


def browser_command(word, expected=((0x1234 ^ 0x00ff) + 0x00ff)) -> bytes:
    """A build request for a command that traps unless ``(a xor b) + b`` computed in ``word`` is ``expected``."""
    hidden = word == S32
    nodes = [conceal(P(0, 0), S32), conceal(P(0, 1), S32)] if hidden else []
    a, b = (R(0, 0), R(0, 1)) if hidden else (P(0, 0), P(0, 1))
    at = len(nodes)
    nodes += [binary(Operation.BIT_XOR, a, b, word), binary(Operation.ADD_WRAP, R(0, at), b, word)]
    result = R(0, at + 1)
    if hidden:                               # through secret stack memory and back
        pointer = secret_pointer(S32, 4)
        slot = at + 2
        nodes += [node(Operation.STACK_ALLOC, (), (pointer, OWNER, MEM), attributes=(4, 4)),
                  node(Operation.STORE_BITS_LE, (R(0, slot, 0), result, R(0, slot, 2)), (MEM,), attributes=(4, 4)),
                  node(Operation.LOAD_BITS_LE, (R(0, slot, 0), R(0, slot + 1)), (S32, MEM), attributes=(4, 4)),
                  node(Operation.STACK_END, (R(0, slot, 1), R(0, slot + 2, 1)), ()),
                  declassify(R(0, slot + 2), B32)]
        result = R(0, slot + 4)
    compute = one((B32, B32), nodes, (result,), (B32,))
    graph = GraphBuilder()
    block, failed, done = graph.block(), graph.block(), graph.block()
    failed.trap()
    done.ret()
    got = block.op1(Operation.CALL_DIRECT, (block.const(B32, 0x1234), block.const(B32, 0x00ff)), B32, entity=compute)
    block.cbr(block.op1(Operation.INT_COMPARE, (got, block.const(B32, expected)), B1, attributes=(1,)), done, (), failed, ())
    entry = graph.function((), ())
    OBJECTS.update(graph.objects)
    keep(entry)
    return requested(entry, wasm32_browser_target(), objects=(*graph.objects.values(), B1, B32))


def secret_status_process() -> bytes:
    """A process entry that returns a secret word as its status."""
    api, graph = linux_api(), GraphBuilder()
    block = graph.block(api.process_effect, api.filesystem_effect)
    process, filesystem = block.params
    status = block.op1(Operation.INT_ZERO_EXTEND, (block.const(B32, 61),), S32)
    block.ret(status, process, filesystem)
    entry = graph.function((api.process_effect, api.filesystem_effect), (S32, api.process_effect, api.filesystem_effect))
    target = x86_64_linux_exec_target()
    OBJECTS.update(graph.objects)
    for item in (*api.types, entry, target):
        keep(item)
    return store(entry, target)


def _shift(nodes):
    """The same nodes one place later in their block (their node references move with them)."""
    def moved(value):
        return R(value.block, value.index + 1, value.result) if value.tag == R(0, 0).tag else value

    return [Node(item.operation, tuple(moved(v) for v in item.operands), item.result_types, entity=item.entity,
                 attributes=item.attributes) for item in nodes]


NO_DECLASSIFY = b"xax-no-declassify-v1"
# the accepted programs above that declassify
DECLASSIFYING = {"conceal and declassify bits1", "conceal and declassify bits64", "conceal and declassify bits128",
                 "compare, then declassify the result", "secret block parameters and a public branch",
                 "secret result of a module function"}


def profile(identity: bytes = NO_DECLASSIFY, *references: SemanticObject) -> SemanticObject:
    return keep(SemanticObject.create(Kind.TARGET, uleb(len(identity)) + identity, tuple(item.cid for item in references)))


def declassifying():
    """``(name, functions)``: one declassification, wherever it is."""
    out = one((B32,), [conceal(P(0, 0), S32), declassify(R(0, 0), B32)], (R(0, 1),), (B32,))
    fine = one((B32,), [conceal(P(0, 0), S32), binary(Operation.BIT_XOR, R(0, 0), R(0, 0), S32)])
    yield "alone", [out]
    yield "beside a function without one", [fine, out]
    yield "in a callee", [out, one((B32,), [node(Operation.CALL_DIRECT, (P(0, 0),), (B32,), entity=out)], (R(0, 0),), (B32,))]
    yield "a byte read from secret storage", [one((B8,), [
        node(Operation.STACK_ALLOC, (), (secret_pointer(S8, 8), OWNER, MEM), attributes=(1, 8)), conceal(P(0, 0), S8),
        node(Operation.STORE_BITS_LE, (R(0, 0, 0), R(0, 1), R(0, 0, 2)), (MEM,), attributes=(1, 1)),
        node(Operation.LOAD_BITS_LE, (R(0, 0, 0), R(0, 2)), (S8, MEM), attributes=(1, 1)), declassify(R(0, 3, 0), B8),
        node(Operation.STACK_END, (R(0, 0, 1), R(0, 3, 1)), ())], (R(0, 4),), (B8,))]
    unreached = keep(graph_fragment([Block((B32,), (), Terminator.return_(())),
                                     Block((S32,), (declassify(P(1, 0), B32),), Terminator.return_(()))]))
    yield "in a block nothing reaches", [keep(function(unreached, (B32,), ()))]
    yield "of a comparison", [one((S32,), [compare(P(0, 0), P(0, 0), S1), declassify(R(0, 0), B1)], (R(0, 1),), (B1,))]


def declassifying_pair():
    """Both member orders of a two-member group whose first member declassifies (one order is rejected for its order)."""
    def member(callee, out):
        nodes = [conceal(P(0, 0), S32), declassify(R(0, 0), B32)] if out else []
        nodes.append(node(Operation.CALL_GROUP_MEMBER, (P(0, 0),), (), member=callee))
        return RecursionMember(keep(graph_fragment([Block((B32,), tuple(nodes), Terminator.return_(()))])), (B32,), ())

    return [keep(recursion_group(list(members))) for members in
            ((member(1, True), member(0, False)), (member(1, False), member(0, True)))]


def silent_process():
    """``(entry, target)`` of a process that keeps a secret word in secret memory, never declassifies, and exits with 61."""
    (api, target), graph = process_api("x86_64"), GraphBuilder()
    pointer = secret_pointer(S32, 4)
    block = graph.block(api.process_effect, api.filesystem_effect)
    process, filesystem = block.params
    local_, owner, frame = block.op(Operation.STACK_ALLOC, (), (pointer, OWNER, MEM), attributes=(4, 4))
    hidden = block.op1(Operation.INT_ZERO_EXTEND, (block.const(B32, 0x1234),), S32)
    frame = block.op1(Operation.STORE_BITS_LE, (local_, block.op1(Operation.BIT_XOR, (hidden, hidden), S32), frame), MEM,
                      attributes=(4, 1))
    block.op(Operation.STACK_END, (owner, frame), ())
    status = block.const(B32, 61)
    process = block.op1(Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_group)
    block.ret(status, process, filesystem)
    entry = graph.function((api.process_effect, api.filesystem_effect), (B32, api.process_effect, api.filesystem_effect))
    OBJECTS.update(graph.objects)
    for item in (*api.types, api.exit_group, pointer, entry, target):
        keep(item)
    return entry, target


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

    def verify(self, data: bytes, command: str = "verify"):
        path, output = self.directory / "store.xax", self.directory / "record.bin"
        path.write_bytes(data)
        output.unlink(missing_ok=True)
        more = [str(self.directory / "provenance")] if command == "build" else []
        status = subprocess.run([self.xaxc, command, str(path), str(output), *more], capture_output=True, timeout=900).returncode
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

    def test_secret_memory_is_accepted(self):
        for name, functions in memory_accepted():
            with self.subTest(name):
                kind, record = self.verify(store(*functions))
                self.assertEqual(kind, "accepted", record)

    def test_secret_memory_is_guarded(self):
        for name, rule, functions in memory_rejected():
            with self.subTest(name):
                kind, record = self.verify(store(*functions))
                self.assertEqual(kind, "rejected")
                if rule is None:          # rejected by a rule that is older than secrets
                    self.assertFalse(record.rule.startswith("SECRET-"), record)
                else:
                    self.assertEqual(record.rule, rule, record)

    def test_a_secret_takes_no_public_type(self):
        for name, functions in renamed():
            with self.subTest(name):
                kind, record = self.verify(store(*functions))
                self.assertEqual(kind, "rejected")
                self.assertFalse(record.rule.startswith("SECRET-"), record)

    def test_storage_passed_to_foreign_code_is_written_first(self):
        unrelated = one((S32,), [])          # any secret type in the store turns the rule on
        for name, written, functions in handed_out():
            with self.subTest(name):
                kind, record = self.verify(store(*functions, unrelated))
                if written:
                    self.assertEqual(kind, "accepted", record)
                else:
                    self.assertEqual(kind, "rejected")
                    self.assertEqual(record.rule, "SECRET-UNWRITTEN", record)
                # without secrets the same program is what it was before
                self.assertEqual(self.verify(store(*functions))[0], "accepted")

    def test_a_program_with_secrets_allocates_zeroed_storage(self):
        for zeroed in (True, False):
            # storage of an allocator that does not zero is seen as a view that claims nothing about its bytes
            functions = [heap(B8, release=declared_release, allocator=plain_allocator(zeroed), initialized=zeroed)]
            with self.subTest(zeroed=zeroed):
                self.assertEqual(self.verify(store(*functions))[0], "accepted")
                kind, record = self.verify(store(*functions, one((S32,), [])))
                self.assertEqual((kind, None if record is None else record.rule),
                                 ("accepted", None) if zeroed else ("rejected", "SECRET-UNWRITTEN"), record)

    def outcome(self, *functions):
        kind, record = self.verify(store(*functions))
        return None if kind == "accepted" else record.rule

    def test_a_recursion_group_member_writes_its_block_first(self):
        unrelated = one((S32,), [])
        for written in (True, False):
            with self.subTest(written=written):
                # one member order is rejected for its order alone
                groups = group_with_a_block(written)
                rules = [self.outcome(group, unrelated) for group in groups]
                self.assertEqual(None in rules, written, rules)
                self.assertEqual("SECRET-UNWRITTEN" in rules, not written, rules)
                self.assertIn(None, [self.outcome(group) for group in groups])

    def test_a_lend_entry_writes_its_block_first(self):
        unrelated = one((S32,), [])
        for written in (True, False):
            with self.subTest(written=written):
                functions = lend_entry_with_a_block(written)
                self.assertEqual(self.outcome(*functions, unrelated), None if written else "SECRET-UNWRITTEN")
                self.assertIsNone(self.outcome(*functions))

    def test_the_platform_allocators_that_do_not_say_zeroed_are_refused(self):
        unrelated = one((S32,), [])
        for name, zeroed, functions in platform_allocations():
            with self.subTest(name):
                self.assertEqual(self.outcome(*functions, unrelated), None if zeroed else "SECRET-UNWRITTEN")
                self.assertIsNone(self.outcome(*functions))

    def test_a_build_entry_returns_no_secret(self):
        kind, record = self.verify(secret_entry_request(), "resolve")
        self.assertEqual(kind, "rejected")
        self.assertEqual(record.rule, "SECRET-SIGNATURE", record)

    def test_a_recursion_group_member_returns_no_secret(self):
        """Each member calls the other, so every member with a secret in its signature is reached by a group call."""
        def member(callee):
            nodes = [conceal(P(0, 0), S32), node(Operation.CALL_GROUP_MEMBER, (P(0, 0),), (S32,), member=callee)]
            graph = keep(graph_fragment([Block((B32,), tuple(nodes), Terminator.return_((R(0, 0),)))]))
            return RecursionMember(graph, (B32,), (S32,))

        results = [self.verify(store(keep(recursion_group([member(a), member(b)])))) for a, b in ((0, 1), (1, 0))]
        rules = [record.rule for kind, record in results if kind == "rejected"]
        self.assertEqual(len(rules), 2, results)
        self.assertIn("SECRET-CALL", rules)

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

    def lower(self, data: bytes, name: str, target=None):
        target = target or x86_64_linux_exec_target()
        (self.directory / "process.xax").write_bytes(data)
        (self.directory / "target.xax").write_bytes(write_store(target.cid, [target]))
        image = self.directory / name
        command = [self.xaxc, "lower", self.directory / "process.xax", self.directory / "target.xax", image]
        return subprocess.run(command, capture_output=True, timeout=900).returncode, image

    def built(self, data: bytes, name: str) -> Path:
        """``resolve`` and ``build`` an unresolved request: the artifact."""
        source, snapshot = self.directory / "request.xax", self.directory / "snapshot.xax"
        image = self.directory / name
        source.write_bytes(data)
        for arguments in (("resolve", source, snapshot), ("build", snapshot, image, self.directory / "provenance")):
            done = subprocess.run([self.xaxc, *arguments], capture_output=True, timeout=900)
            record = None
            if done.returncode == 1:
                words = arguments[2].read_bytes()
                record = decode_record([int.from_bytes(words[k:k + 8], "little") for k in range(0, len(words), 8)])
            self.assertEqual(done.returncode, 0, (arguments[0], record))
        image.chmod(0o755)
        return image

    def test_lower_checks_only_the_entry_it_chose(self):
        """``lower`` takes the module's first function.  A secret signature elsewhere in the module is no finding."""
        entry, target = process_entry(False)
        seen = set()
        for width in range(1, 40):
            hidden = secret(keep(bits_type(width)))
            other = one((hidden,), [], (P(0, 0),), (hidden,))
            first = object_with_refs(Kind.MODULE, (entry, other)).references[0] == entry.cid
            if first in seen:
                continue
            seen.add(first)
            status, _image = self.lower(store(entry, other, target), "chosen")
            self.assertEqual(status, 0 if first else 1, width)
        self.assertEqual(seen, {True, False})

    def test_an_export_takes_and_returns_no_secret(self):
        for container in ("windows", "android", "jvm"):
            for hidden in ("result", "parameter", ""):
                with self.subTest(container=container, secret=hidden):
                    kind, record = self.verify(export_request(container, hidden), "resolve")
                    if hidden:
                        self.assertEqual((kind, record and record.rule), ("rejected", "SECRET-SIGNATURE"), record)
                    else:
                        self.assertEqual(kind, "accepted", record)

    def test_a_secret_dllmain_is_refused(self):
        parameters, results = (B64, B32, B64), (S32,)
        main = one(parameters, [conceal(P(0, 1), S32)], (R(0, 0),), results)
        carrier = windows_dllmain_symbol(main)
        data = requested(main, x86_64_windows_pe_target(), ArtifactKind.WINDOWS_DLL, carriers=(carrier,))
        kind, record = self.verify(data, "resolve")
        self.assertEqual((kind, record and record.rule), ("rejected", "SECRET-SIGNATURE"), record)

    def test_integer_operations_on_secrets_reach_no_target(self):
        """A trapping operation on secrets is refused for every backend, before one sees it."""
        program = one((B32, B32), [conceal(P(0, 0), S32), conceal(P(0, 1), S32), node(79, (R(0, 0), R(0, 1)), (S32,))])
        for target in (x86_64_linux_exec_target(), wasm32_browser_target(), aarch64_linux_exec_target()):
            with self.subTest(target.cid.hex()[:8]):
                kind, record = self.verify(requested(program, target), "resolve")
                self.assertEqual((kind, record and record.rule), ("rejected", "SECRET-OP"), record)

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

    def test_lower_checks_the_entry_signature(self):
        status, image = self.lower(secret_status_process(), "status")
        self.assertEqual(status, 1)
        words = image.read_bytes()
        record = decode_record([int.from_bytes(words[k:k + 8], "little") for k in range(0, len(words), 8)])
        self.assertEqual(record.rule, "SECRET-SIGNATURE", record)

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: needs a Linux x86-64 host")
    def test_secret_memory_executes(self):
        """Secret stack and heap bytes and a secret result: the program exits as the public one does."""
        for hidden in (False, True):
            with self.subTest(secret=hidden):
                image = self.built(memory_process(hidden, request=True), f"memory{int(hidden)}")
                self.assertEqual(subprocess.run([image], timeout=60).returncode, 61)

    @unittest.skipUnless(sys.platform == "linux" and aarch64_runner(), "NOT RUN: needs qemu-aarch64 or an AArch64 host")
    def test_secret_programs_execute_on_aarch64(self):
        """The same programs for AArch64 Linux.  Under qemu this is emulation, not device evidence."""
        for name, program in (("values", process_store), ("memory", memory_process)):
            for hidden in (False, True):
                with self.subTest(name, secret=hidden):
                    image = self.built(program(hidden, arch="aarch64", request=True), f"{name}{int(hidden)}")
                    self.assertEqual(subprocess.run([*aarch64_runner(), image], timeout=60).returncode, 61)

    @unittest.skipUnless(shutil.which("node"), "NOT RUN: needs node")
    def test_secret_values_execute_on_webassembly(self):
        """A browser command that calls a function on public and on secret values (the secret one also keeps its result in
        secret stack memory) and traps unless the result is right.
        The browser profile is the one WebAssembly profile with the conversions that conceal and declassify."""
        modules = []
        for word in (B32, S32):
            image = self.built(browser_command(word), f"module{int(word == S32)}").read_bytes()
            if not image.startswith(b"\0asm"):           # the page carries its module in base64
                image = base64.b64decode(re.search(rb'atob\("([A-Za-z0-9+/=]+)"\)', image)[1])
            modules.append(image.hex())
        script = """for (const hex of JSON.parse(process.argv[1])) {
  const imports = new Proxy({}, {get: () => new Proxy({}, {get: () => () => 0})});
  new WebAssembly.Instance(new WebAssembly.Module(Buffer.from(hex, "hex")), imports).exports._start();
  console.log("ok");
}"""
        done = subprocess.run([shutil.which("node"), "-e", script, json.dumps(modules)], capture_output=True, text=True,
                              timeout=60)
        self.assertEqual((done.returncode, done.stdout.split()), (0, ["ok", "ok"]), done.stderr)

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

    def rule(self, data: bytes, command: str = "verify"):
        kind, record = self.verify(data, command)
        return None if kind == "accepted" else record.rule

    def test_the_profile_refuses_every_declassification_and_nothing_else(self):
        seen = set()
        for name, functions in (*accepted_cases(), *memory_accepted()):
            with self.subTest(name):
                seen.add(name)
                self.assertEqual(self.rule(store(*functions, carriers=(profile(),))),
                                 "SECRET-DECLASS" if name in DECLASSIFYING else None)
        self.assertLessEqual(DECLASSIFYING, seen)

    def test_the_profile_holds_in_every_function(self):
        for name, functions in declassifying():
            with self.subTest(name):
                self.assertIsNone(self.rule(store(*functions)))
                self.assertEqual(self.rule(store(*functions, carriers=(profile(),))), "SECRET-DECLASS")

    def test_the_profile_holds_in_recursion_group_members(self):
        groups = declassifying_pair()
        self.assertIn(None, [self.rule(store(group)) for group in groups])
        rules = [self.rule(store(group, carriers=(profile(),))) for group in groups]
        self.assertNotIn(None, rules)
        self.assertIn("SECRET-DECLASS", rules)

    def test_another_identity_of_the_profile_family_is_refused(self):
        secrets, public = one((S32,), []), one((B8,), [])
        others = [(profile(identity),) for identity in (b"xax-no-declassify", b"xax-no-declassify-v2",
                                                        b"xax-no-declassify-v10", b"xax-no-declassify-v1x",
                                                        b"xax-no-declassify-v1" + b"x" * 120,
                                                        b"xax-no-declassify-v1" + b"x" * 16380)]
        others += [(profile(NO_DECLASSIFY, B8),), (profile(), profile(b"xax-no-declassify-v2"))]
        for carriers in others:
            for function_ in (secrets, public):
                with self.subTest(carriers=[item.body for item in carriers], secret=function_ is secrets):
                    self.assertEqual(self.rule(store(function_, carriers=carriers)), "SECRET-CARRIER")
        for identity in (NO_DECLASSIFY, b"xax-no-declassif", b"xax-no-other-v1"):
            with self.subTest(accepted=identity):
                self.assertIsNone(self.rule(store(public, carriers=(profile(identity),))))
        out = next(iter(declassifying()))[1]
        self.assertIsNone(self.rule(store(*out, carriers=(profile(b"xax-no-declassif"),))))

    def test_resolve_and_lower_refuse_under_the_profile(self):
        for hidden in (False, True):
            entry, target = process_entry(hidden)
            with self.subTest(secret=hidden):
                self.assertEqual(self.rule(requested(entry, target, carriers=(profile(),)), "resolve"),
                                 "SECRET-DECLASS" if hidden else None)
                status, _image = self.lower(store(entry, target, carriers=(profile(),)), "profiled")
                self.assertEqual(status, 1 if hidden else 0)

    def test_a_program_that_only_conceals_is_built_under_the_profile(self):
        entry, target = silent_process()
        image = self.built(requested(entry, target, carriers=(profile(),)), "silent")
        self.assertEqual(subprocess.run([image], timeout=60).returncode, 61)
        kept = [item.cid for item in StoreReader((self.directory / "snapshot.xax").read_bytes()).objects()]
        self.assertIn(profile().cid, kept)                  # a host that requires the profile finds it in the snapshot

    def test_build_refuses_under_the_profile_too(self):
        entry, target = process_entry(True)
        self.assertEqual(self.rule(requested(entry, target, carriers=(profile(),)), "build"), "SECRET-DECLASS")

    def test_the_carrier_is_read_beside_groups_and_unused_graphs(self):
        """The finding of a wrong identity is reported whatever graphs the store holds.  No store holds a graph that
        no function or group uses, so none escapes the profile."""
        bad = profile(b"xax-no-declassify-v2")
        hidden = keep(graph_fragment([Block((B32,), (conceal(P(0, 0), S32), declassify(R(0, 0), B32)),
                                            Terminator.return_((R(0, 1),)))]))
        fine = one((B32,), [conceal(P(0, 0), S32)])
        groups = [group for group in declassifying_pair() if self.rule(store(group)) is None]
        self.assertEqual(len(groups), 1)
        for name, functions in (("group alone", groups), ("group and function", [*groups, fine])):
            with self.subTest(name):
                self.assertEqual(self.rule(store(*functions, carriers=(bad,))), "SECRET-CARRIER")
        for name, functions in (("beside a function", [fine]), ("alone", [])):
            with self.subTest("unused graph " + name):
                self.assertIn(self.rule(store(*functions, carriers=(profile(), hidden))), ("GRAPH-CHILD-KIND", "SECRET-DECLASS"))

    def test_an_edit_keeps_the_profile(self):
        def body(dirty):
            extra = [declassify(R(0, 0), B32)] if dirty else [binary(Operation.BIT_XOR, R(0, 0), R(0, 0), S32)]
            return one((B32,), [conceal(P(0, 0), S32), *extra], (R(0, 1) if dirty else P(0, 0),), (B32,))

        def run(data, text):
            path, batch, output = (self.directory / name for name in ("edit.xax", "edit.batch", "edit.out"))
            path.write_bytes(data)
            batch.write_text(text)
            output.unlink(missing_ok=True)
            status = subprocess.run([self.xaxc, "edit", path, batch, output], capture_output=True, timeout=900).returncode
            return status, output.read_bytes()

        def definition(function_):
            data = store(function_)
            status, view = run(data, "F0\n")
            self.assertEqual(status, 0, view)
            return "".join(line + "\n" for line in view.decode().splitlines()
                           if not line.startswith(("R ", "F0 ")) and line != "end")

        profiled = store(body(False), carriers=(profile(),))
        root = StoreReader(profiled).root_cid.hex()
        for dirty in (True, False):
            with self.subTest(declassifies=dirty):
                status, candidate = run(profiled, f"R {root}\nF0\ndefine @made\n{definition(body(dirty))}end\nreplace F0 @made\n")
                self.assertEqual(status, 0, candidate)     # ``edit`` writes a candidate; ``verify`` publishes it
                self.assertIn(profile().cid, [item.cid for item in StoreReader(candidate).objects()])
                self.assertEqual(self.rule(candidate), "SECRET-DECLASS" if dirty else None)
                status, produced = run(candidate, "F0\n")    # and ``edit`` takes no refused store as its input
                self.assertEqual(status, 1 if dirty else 0, produced)
                if dirty:
                    self.assertIn(b"SECRET-DECLASS", produced)


if __name__ == "__main__":
    unittest.main()
