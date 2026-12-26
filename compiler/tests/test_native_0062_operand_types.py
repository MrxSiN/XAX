"""ADR-556: the native verifier requires the exact operand types of the platform table operations, refuses storage
with an opaque element type, and keeps the initialization check of a raw load that yields a pointer.

The reference verifier does not have these rules. The compiler under test is ``$XAXC``, else the pinned Linux seed. A
seed of a release before 0062 does not have the rules, so without ``XAXC`` the test is not run until such a seed is
pinned."""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

from benchmarks.bench_android_arm64 import _reader
from xax_compiler import (
    AtomicScope, Block, EffectDomain, Node, Operation, OpaqueKind, Permission, Terminator, ValueRef,
    android_arm64_shared_target, bits_type, call_contract, effect_type, function, function_pointer_type, graph_fragment,
    call_interface_pointer_type, call_interface_type, heap_view_type, memory_effect_type, opaque_identity_type, opaque_type, pointer_type, stack_owner_type,
    x86_64_linux_exec_target,
)
from xax_graph_builder import GraphBuilder, program_store
from xax_jni import (
    java_vm_pointer_type, jni_env_pointer_type, jni_invoke_table_pointer_type, jni_memory_effect_type,
    jni_native_operation, jni_native_table_pointer_type, jni_type_objects,
)
from xax_linux import linux_api
from xax_selfhost_diagnostics import decode_record

BOOTSTRAP = Path(__file__).resolve().parents[1] / "bootstrap"

OPERAND = "TARGET-OPERATION-TYPE"
ELEMENT = "MEMORY-ELEMENT-OPAQUE"
WAIVER = "MEMORY-RAW-WAIVER"

B32, B64 = bits_type(32), bits_type(64)
EM = jni_memory_effect_type()
VM, ENV = java_vm_pointer_type(), jni_env_pointer_type()
INVOKE, NATIVE = jni_invoke_table_pointer_type(), jni_native_table_pointer_type()
FUNCTION = function_pointer_type()
OBJECT = pointer_type(opaque_type(OpaqueKind.OBJECT), Permission.READ, 8)
REFERENCE = pointer_type(opaque_identity_type(b"android.jni.ref/borrowed/java.lang.Object"), Permission.READ)
OWNER, MEMORY, UNSAFE = stack_owner_type(), memory_effect_type(), effect_type(EffectDomain.UNSAFE, 1)
ENV_SLOT = pointer_type(ENV, Permission.READ_WRITE, 8)
FUNCTION_SLOT = pointer_type(FUNCTION, Permission.READ_WRITE, 8)
WORD_SLOT = pointer_type(B64, Permission.READ_WRITE, 8)
NOTHING = call_contract((EM,), (EM,), may_return=True, may_trap=False)
P, R = ValueRef.parameter, ValueRef.node_result
GET_VERSION = jni_native_operation("GetVersion")


def android(params, nodes, returns, types, extra=()):
    graph = graph_fragment([Block(tuple(params), tuple(nodes), Terminator.return_(tuple(returns)))])
    entry = function(graph, tuple(params), tuple(types))
    objects = (*jni_type_objects(), *params, *types, *extra, B32, B64, opaque_type(OpaqueKind.OBJECT), OBJECT, OWNER, MEMORY, graph)
    return _reader((entry,), objects, android_arm64_shared_target())


def table(operation, base, result):
    """One platform table operation on the parameter ``base``."""
    node = Node(Operation.TARGET_OP, (P(0, 0), P(0, 1)), (result, EM), entity=android_arm64_shared_target(),
                attributes=(operation, AtomicScope.SYSTEM, 0, 0))
    return android((base, EM), (node,), (R(0, 0), R(0, 0, 1)), (result, EM))


def reference_word(base):
    node = Node(Operation.TARGET_OP, (P(0, 0),), (B64,), entity=android_arm64_shared_target(),
                attributes=(11, AtomicScope.SYSTEM, 0, 0))
    element = opaque_identity_type(b"android.jni.ref/borrowed/java.lang.Object")
    return android((base,), (node,), (R(0, 0),), (B64,), (element,))


def slot(pointer):
    """A stack slot for one value of the pointer's element type, allocated and ended."""
    nodes = (
        Node(Operation.STACK_ALLOC, (), (pointer, OWNER, MEMORY), attributes=(8, 8)),
        Node(Operation.STACK_END, (R(0, 0, 1), R(0, 0, 2)), ()),
    )
    return android((), nodes, (), ())


def raw_load(slot_type, value, waivers):
    """A raw load of ``value`` from a stack slot that nothing was stored in."""
    nodes = (
        Node(Operation.STACK_ALLOC, (), (slot_type, OWNER, MEMORY), attributes=(8, 8)),
        Node(Operation.RAW_LOAD_BITS_LE, (R(0, 0), R(0, 0, 2), P(0, 0)), (value, MEMORY, UNSAFE), attributes=(8, 8, waivers)),
        Node(Operation.STACK_END, (R(0, 0, 1), R(0, 1, 1)), ()),
    )
    return android((UNSAFE,), nodes, (R(0, 1), R(0, 1, 2)), (value, UNSAFE), (slot_type,))


def raw_load_filled(waivers):
    """A function address stored in a stack slot and raw loaded back."""
    empty = graph_fragment([Block((), (), Terminator.return_(()))])
    callee = function(empty, (), ())
    address = call_interface_pointer_type((), ())
    cell = pointer_type(address, Permission.READ_WRITE, 8)
    nodes = (
        Node(Operation.FUNCTION_ADDRESS, (), (address,), entity=callee),
        Node(Operation.STACK_ALLOC, (), (cell, OWNER, MEMORY), attributes=(8, 8)),
        Node(Operation.STORE_BITS_LE, (R(0, 1), R(0, 0), R(0, 1, 2)), (MEMORY,), attributes=(8, 8)),
        Node(Operation.RAW_LOAD_BITS_LE, (R(0, 1), R(0, 2), P(0, 0)), (address, MEMORY, UNSAFE), attributes=(8, 8, waivers)),
        Node(Operation.STACK_END, (R(0, 1, 1), R(0, 3, 1)), ()),
    )
    graph = graph_fragment([Block((UNSAFE,), nodes, Terminator.return_((R(0, 3), R(0, 3, 2))))])
    entry = function(graph, (UNSAFE,), (address, UNSAFE))
    objects = (empty, callee, call_interface_type((), ()), address, cell, OWNER, MEMORY, UNSAFE, graph)
    return _reader((entry, callee), objects, android_arm64_shared_target())


def heap_view(element):
    api = linux_api()
    mem, extent = api.memory_effect, 65536
    view_type, view = heap_view_type(extent), pointer_type(element, Permission.READ_WRITE, 1, space=2)
    graph = GraphBuilder()
    graph.track(*api.types, B32, B64, element, view, view_type)
    block = graph.block(api.process_effect, api.filesystem_effect, mem)
    process, files, memory = block.params
    raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, extent), memory), (api.bytes_rw, api.heap_owner, mem),
                                  entity=api.mmap_anonymous)
    pointer, token, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (view, view_type, mem), attributes=(extent, 1))
    memory = block.op(Operation.CALL_FOREIGN, (pointer, token, memory), (B64, mem), entity=api.munmap_view(view, extent))[1]
    status = block.const(B32, 0)
    process = block.op1(Operation.CALL_FOREIGN, (status, process), api.process_effect, entity=api.exit_group)
    block.ret(status, process, files, memory)
    signature = (api.process_effect, api.filesystem_effect, mem)
    entry = graph.function(signature, (B32, *signature))
    return program_store(entry, x86_64_linux_exec_target(), tuple(graph.objects.values()))


def cases():
    """name -> (store builder, the rule that rejects it, or None)."""
    code_slot = pointer_type(FUNCTION, Permission.READ_WRITE, 8)
    return {
        # platform table operations: accepted
        "env-api-table": (lambda: table(2, OBJECT, FUNCTION), None),
        "vm": (lambda: table(4, VM, INVOKE), None),
        "invoke": (lambda: table(5, INVOKE, FUNCTION), None),
        "env": (lambda: table(10, ENV, NATIVE), None),
        "native": (lambda: table(GET_VERSION, NATIVE, FUNCTION), None),
        "reference": (lambda: reference_word(REFERENCE), None),
        # operand and result types
        "env-api-table-operand": (lambda: table(2, ENV, FUNCTION), OPERAND),
        "vm-operand": (lambda: table(4, OBJECT, INVOKE), OPERAND),
        "vm-result": (lambda: table(4, VM, OBJECT), OPERAND),
        "invoke-operand": (lambda: table(5, OBJECT, FUNCTION), OPERAND),
        "env-operand": (lambda: table(10, OBJECT, NATIVE), OPERAND),
        "env-result": (lambda: table(10, ENV, INVOKE), OPERAND),
        "native-operand": (lambda: table(GET_VERSION, INVOKE, FUNCTION), OPERAND),
        "reference-operand": (lambda: reference_word(ENV), OPERAND),
        # storage element types; a slot of pointers to opaque types stays legal
        "slot-of-pointers": (lambda: slot(ENV_SLOT), None),
        "slot-of-function": (lambda: slot(FUNCTION), ELEMENT),
        "slot-of-table": (lambda: slot(NATIVE), ELEMENT),
        "view-of-bytes": (lambda: heap_view(bits_type(8)), None),
        "view-of-object": (lambda: heap_view(opaque_type(OpaqueKind.OBJECT)), ELEMENT),
        # raw loads
        "raw-pointer-initialized": (lambda: raw_load_filled(1), None),
        "raw-bits-uninitialized": (lambda: raw_load(WORD_SLOT, B64, 2), None),
        "raw-pointer-uninitialized": (lambda: raw_load(ENV_SLOT, ENV, 2), WAIVER),
        "raw-function-uninitialized": (lambda: raw_load(FUNCTION_SLOT, FUNCTION, 2), WAIVER),
    }


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class OperandTypes(unittest.TestCase):
    def test_verdicts(self):
        given = os.environ.get("XAXC")
        pinned = [line.split()[1] for line in (BOOTSTRAP / "RELEASES").read_text().splitlines() if line.startswith("validated ")]
        if not given and int(pinned[-1].split("-")[0]) < 62:
            self.skipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")
        compiler = given or str(BOOTSTRAP / "seed/xaxc-linux-x86_64")
        with tempfile.TemporaryDirectory() as directory:
            for name, (build, rule) in cases().items():
                with self.subTest(name):
                    store, record = Path(directory) / f"{name}.xax", Path(directory) / f"{name}.rec"
                    store.write_bytes(build().data)
                    done = subprocess.run([compiler, "verify", store, record], timeout=600, check=False)
                    self.assertEqual(done.returncode, 0 if rule is None else 1)
                    if rule is not None:
                        data = record.read_bytes()
                        words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
                        self.assertEqual(decode_record(words).rule, rule)


if __name__ == "__main__":
    unittest.main()
