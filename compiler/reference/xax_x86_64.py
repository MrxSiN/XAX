"""Direct x86-64 Windows load-image backend for the verified XAX prototype."""

from __future__ import annotations

import ctypes
import json
import platform
import struct
import subprocess
import os
import sys
from dataclasses import dataclass
from typing import Callable, Sequence

from xax_artifact import ArtifactSemanticRange

from xax_compiler import parse_function_graph
from xax_compiler import (
    borrowed_view_returns,
    store_resolver,
    ATOMIC_OPERATIONS,
    AbiLayout,
    AtomicFamily,
    AtomicLegalizationPolicy,
    AtomicOrder,
    AtomicRmwKind,
    AtomicSupport,
    FloatCompare,
    IntCompare,
    Kind,
    NativeTargetDescription,
    Operation,
    LINUX_X86_64_SYSCALL_ABI,
    SYSV_X86_64_C_ABI,
    XAX_HOST_ABI,
    _heap_view_info,
    X86_64_LINUX_ABI,
    X86_64_LINUX_ELF_DYNAMIC_FORMAT,
    decode_foreign_function,
    pointer_extent_from_graph,
    RealtimeProfile,
    RESOURCE_EFFECT_OPERATIONS,
    SemanticObject,
    StoreReader,
    TerminatorKind,
    TrapReason,
    decode_trap_payload,
    ValueRef,
    _decode_constant,
    _decode_function_interface,
    _decode_pointer_type,
    _float_raw_bits,
    _int_to_float,
    _is_proof_type,
    abi_layout,
    _is_erased_proof_function,
    _parse_graph,
    _atomic_node_request,
    atomic_capability,
    analyze_realtime,
    decode_bits_width,
    decode_float_width,
    decode_foreign_function,
    foreign_entry_abi,
    LEND_ENTRY_ABI,
    value_bit_width,
    decode_native_target,
    fail,
    select_atomic_legalization,
    verify_store,
    validate_realtime_profile,
)


@dataclass(frozen=True)
class NativeImage:
    code: bytes
    entry_offset: int
    parameter_widths: tuple[int, ...]
    return_widths: tuple[int, ...]
    target_cid: bytes
    function_offsets: tuple[tuple[bytes, int], ...]
    semantic_ranges: tuple[ArtifactSemanticRange, ...] = ()
    # Win64 carrier per machine value: "u<bits>", "f32"/"f64", or "a<bytes>"
    # for an aggregate passed by value or by hidden reference per its size.
    parameter_kinds: tuple[str, ...] = ()
    return_kinds: tuple[str, ...] = ()
    # (disp32 position of a ``call [rip+disp32]``, library, symbol) for each
    # foreign call; a container emitter (e.g. PE) binds these to import slots.
    imports: tuple[tuple[int, bytes, bytes], ...] = ()

    @property
    def artifact_bytes(self) -> bytes:
        return self.code


class _Assembler:
    def __init__(self) -> None:
        self.code = bytearray()
        self.labels: dict[str, int] = {}
        self.branches: list[tuple[int, str]] = []
        self.calls: list[tuple[int, bytes]] = []
        self.chunks: list[int] = []

    def emit(self, data: bytes) -> None:
        self.chunks.append(len(self.code))
        self.code.extend(data)

    def forward_stores(self) -> list[tuple[int, int]]:
        """Forward ``mov [rsp+d],src`` into a directly following ``mov dst,[rsp+d]``.

        The reload becomes nothing (dst == src) or ``mov dst, src``.  Matches
        whole emitted chunks only and never a chunk that is a branch target.
        Returns (offset, bytes removed) per rewrite.
        """
        bounds = [*self.chunks, len(self.code)]
        targets = set(self.labels.values())
        rewrites: list[tuple[int, int, bytes]] = []
        for i in range(len(bounds) - 2):
            store = bytes(self.code[bounds[i]:bounds[i + 1]])
            load = bytes(self.code[bounds[i + 1]:bounds[i + 2]])
            if not (
                len(store) in (5, 8) and len(load) == len(store) and store[0] in (0x48, 0x4C) and load[0] in (0x48, 0x4C)
                and store[1] == 0x89 and load[1] == 0x8B and store[2] & 7 == 4
                and store[2] >> 6 == (1 if len(store) == 5 else 2) and store[3] == 0x24
                and load[2] & 0xC7 == store[2] & 0xC7 and load[3:] == store[3:] and bounds[i + 1] not in targets
            ):
                continue
            source = (store[0] & 4) << 1 | (store[2] >> 3) & 7
            destination = (load[0] & 4) << 1 | (load[2] >> 3) & 7
            replacement = b"" if source == destination else bytes((
                0x48 | (0x04 if source >= 8 else 0) | (0x01 if destination >= 8 else 0), 0x89, 0xC0 | (source & 7) << 3 | (destination & 7),
            ))
            rewrites.append((bounds[i + 1], len(load), replacement))
        for position, length, replacement in reversed(rewrites):
            self.code[position:position + length] = replacement
        removed = [(position, length - len(replacement)) for position, length, replacement in rewrites]

        def shift(offset: int) -> int:
            return offset - sum(delta for position, delta in removed if position < offset)

        self.labels = {name: shift(offset) for name, offset in self.labels.items()}
        self.branches = [(shift(position), label) for position, label in self.branches]
        self.calls = [(shift(position), callee) for position, callee in self.calls]
        self.chunks = []
        return removed

    def label(self, name: str) -> None:
        self.labels[name] = len(self.code)

    def relative(self, opcode: bytes, label: str) -> None:
        self.emit(opcode)
        self.branches.append((len(self.code), label))
        self.emit(bytes(4))

    def call(self, callee: bytes) -> None:
        self.emit(b"\xe8")
        self.calls.append((len(self.code), callee))
        self.emit(bytes(4))

    def call_import(self, carrier: bytes) -> None:
        self.emit(bytes((0xFF, 0x15)))  # call qword [rip+disp32]
        self.calls.append((len(self.code), carrier))
        self.emit(bytes(4))

    def address(self, register: int, callee: bytes) -> None:
        rex = 0x48 | (0x04 if register >= 8 else 0)
        self.emit(bytes((rex, 0x8D, 0x05 | ((register & 7) << 3))))
        self.calls.append((len(self.code), callee))
        self.emit(bytes(4))

    def finish(self) -> tuple[bytes, tuple[tuple[int, bytes], ...]]:
        for position, label in self.branches:
            try:
                target = self.labels[label]
            except KeyError:
                fail("XAX.NATIVE.LABEL", "x86_64", "NATIVE-LABEL-RESOLVED", label, "missing")
            displacement = target - (position + 4)
            self.code[position : position + 4] = displacement.to_bytes(4, "little", signed=True)
        return bytes(self.code), tuple(self.calls)


def _align(value: int, alignment: int) -> int:
    return (value + alignment - 1) & -alignment


def _reserve_stack(size: int, target: NativeTargetDescription) -> bytes:
    if target.identity != PE_HOSTED_IDENTITY or size <= 4096:
        return b"\x48\x81\xec" + size.to_bytes(4, "little")
    # Windows commits stack memory one guard page at a time.
    code = bytearray()
    while size:
        chunk = min(size, 4096)
        code += b"\x48\x81\xec" + chunk.to_bytes(4, "little")
        code += b"\xf6\x04\x24\x00"  # test byte ptr [rsp], 0
        size -= chunk
    return bytes(code)


def _memory_instruction(opcode: int, register: int, offset: int, width: int) -> bytes:
    if width not in (4, 8) or offset < 0 or offset >= 1 << 31:
        fail("XAX.NATIVE.MEMORY_ENCODING", "x86_64", "NATIVE-MEMORY-ENCODABLE", "4/8-byte access with disp32", [width, offset])
    rex = 0x40 | (0x08 if width == 8 else 0) | (0x04 if register >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    if offset < 128:
        return prefix + bytes((opcode, 0x44 | ((register & 7) << 3), 0x24, offset))
    return prefix + bytes((opcode, 0x84 | ((register & 7) << 3), 0x24)) + offset.to_bytes(4, "little")


def _atomic_memory_instruction(opcodes: bytes, register: int, offset: int, width: int, *, locked: bool = False) -> bytes:
    if width not in (4, 8) or offset < 0 or offset >= 1 << 31:
        fail("XAX.NATIVE.ATOMIC_ENCODING", "x86_64", "NATIVE-ATOMIC-ENCODABLE", "aligned 4/8-byte access with disp32", [width, offset])
    rex = 0x40 | (0x08 if width == 8 else 0) | (0x04 if register >= 8 else 0)
    prefix = (b"\xf0" if locked else b"") + (bytes((rex,)) if rex != 0x40 else b"")
    modrm = 0x44 | ((register & 7) << 3)
    if offset < 128:
        return prefix + opcodes + bytes((modrm, 0x24, offset))
    return prefix + opcodes + bytes((0x84 | ((register & 7) << 3), 0x24)) + offset.to_bytes(4, "little")


def _fence(order: AtomicOrder) -> bytes:
    return {
        AtomicOrder.ACQUIRE: b"\x0f\xae\xe8",  # lfence
        AtomicOrder.RELEASE: b"\x0f\xae\xf8",  # sfence
        AtomicOrder.ACQ_REL: b"\x0f\xae\xf0",  # mfence
        AtomicOrder.SEQ_CST: b"\x0f\xae\xf0",
    }[order]


def _load(register: int, offset: int, width: int = 8) -> bytes:
    if width in (1, 2):
        return _load_exact(register, RSP, offset, width)
    return _memory_instruction(0x8B, register, offset, width)


def _store(register: int, offset: int, width: int = 8) -> bytes:
    if width in (1, 2):
        return _store_exact(register, RSP, offset, width)
    return _memory_instruction(0x89, register, offset, width)


def _indexed_memory_instruction(opcode: int, register: int, index: int, offset: int, width: int) -> bytes:
    if width not in (4, 8) or offset < 0 or offset >= 1 << 31:
        fail("XAX.NATIVE.MEMORY_ENCODING", "x86_64", "NATIVE-INDEXED-MEMORY-ENCODABLE", "4/8-byte access with rsp+index+disp32", [width, offset])
    rex = 0x40 | (0x08 if width == 8 else 0) | (0x04 if register >= 8 else 0) | (0x02 if index >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    modrm = 0x84 | ((register & 7) << 3)
    sib = ((index & 7) << 3) | 0x04
    return prefix + bytes((opcode, modrm, sib)) + offset.to_bytes(4, "little")


def _base_index_access(opcode: bytes, register: int, base: int, index: int, offset: int, width: int) -> bytes:
    """[base + index + disp32] access of 1/2/4/8 bytes."""
    rex = 0x40 | (0x08 if width == 8 else 0) | (0x04 if register >= 8 else 0) | (0x02 if index >= 8 else 0) | (0x01 if base >= 8 else 0)
    prefix = (b"\x66" if width == 2 and opcode == b"\x89" else b"") + (bytes((rex,)) if rex != 0x40 or (width == 1 and 4 <= register < 8) else b"")
    return prefix + opcode + bytes((0x84 | ((register & 7) << 3), ((index & 7) << 3) | (base & 7))) + offset.to_bytes(4, "little", signed=True)


def _base_index_load(register: int, base: int, index: int, offset: int, width: int) -> bytes:
    """Zero-extending load."""
    return _base_index_access({1: b"\x0f\xb6", 2: b"\x0f\xb7", 4: b"\x8b", 8: b"\x8b"}[width], register, base, index, offset, width)


def _base_index_store(register: int, base: int, index: int, offset: int, width: int) -> bytes:
    return _base_index_access(b"\x88" if width == 1 else b"\x89", register, base, index, offset, width)


def _indexed_load(register: int, index: int, offset: int, width: int) -> bytes:
    return _indexed_memory_instruction(0x8B, register, index, offset, width)


def _indexed_store(register: int, index: int, offset: int, width: int) -> bytes:
    return _indexed_memory_instruction(0x89, register, index, offset, width)


def _cmp_imm32(register: int, value: int) -> bytes:
    if value < 0 or value >= 1 << 31:
        fail("XAX.NATIVE.MEMORY_ENCODING", "x86_64", "NATIVE-CHECKED-BOUND-ENCODABLE", "0..2^31-1", value)
    rex = 0x48 | (0x01 if register >= 8 else 0)
    return bytes((rex, 0x81, 0xF8 | (register & 7))) + value.to_bytes(4, "little")


def _immediate(register: int, value: int) -> bytes:
    return bytes((0x48 | (1 if register >= 8 else 0), 0xB8 + (register & 7))) + value.to_bytes(8, "little")


def _arithmetic(operation: int, width: int) -> bytes:
    if width == 64:
        return {
            Operation.ADD_WRAP: b"\x4c\x01\xd0",
            Operation.SUB_WRAP: b"\x4c\x29\xd0",
            Operation.MUL_WRAP: b"\x49\x0f\xaf\xc2",
            Operation.BIT_XOR: b"\x4c\x31\xd0",
            Operation.BIT_AND: b"\x4c\x21\xd0",
            Operation.BIT_OR: b"\x4c\x09\xd0",
        }[operation]
    if width == 32:
        return {
            Operation.ADD_WRAP: b"\x44\x01\xd0",
            Operation.SUB_WRAP: b"\x44\x29\xd0",
            Operation.MUL_WRAP: b"\x41\x0f\xaf\xc2",
            Operation.BIT_XOR: b"\x44\x31\xd0",
            Operation.BIT_AND: b"\x44\x21\xd0",
            Operation.BIT_OR: b"\x44\x09\xd0",
        }[operation]
    fail("XAX.NATIVE.BITS", "x86_64", "NATIVE-BITS-SUPPORTED", [32, 64], width)


def _move_register(destination: int, source: int, width: int) -> bytes:
    if width <= 0 or width > 64:
        fail("XAX.NATIVE.BITS", "x86_64", "NATIVE-BITS-SUPPORTED", "bits<1..64>", width)
    width = 64 if width == 64 else 32
    rex = 0x40 | (0x08 if width == 64 else 0) | (0x04 if source >= 8 else 0) | (0x01 if destination >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    return prefix + bytes((0x89, 0xC0 | ((source & 7) << 3) | (destination & 7)))


def _register_arithmetic(operation: int, destination: int, source: int, width: int) -> bytes:
    if width not in (32, 64):
        fail("XAX.NATIVE.BITS", "x86_64", "NATIVE-BITS-SUPPORTED", [32, 64], width)
    rex_w = 0x08 if width == 64 else 0
    if operation in (Operation.ADD_WRAP, Operation.SUB_WRAP, Operation.BIT_XOR, Operation.BIT_AND, Operation.BIT_OR):
        opcode = {Operation.ADD_WRAP: 0x01, Operation.SUB_WRAP: 0x29, Operation.BIT_XOR: 0x31, Operation.BIT_AND: 0x21, Operation.BIT_OR: 0x09}[operation]
        rex = 0x40 | rex_w | (0x04 if source >= 8 else 0) | (0x01 if destination >= 8 else 0)
        prefix = bytes((rex,)) if rex != 0x40 else b""
        return prefix + bytes((opcode, 0xC0 | ((source & 7) << 3) | (destination & 7)))
    if operation == Operation.MUL_WRAP:
        rex = 0x40 | rex_w | (0x04 if destination >= 8 else 0) | (0x01 if source >= 8 else 0)
        prefix = bytes((rex,)) if rex != 0x40 else b""
        return prefix + b"\x0f\xaf" + bytes((0xC0 | ((destination & 7) << 3) | (source & 7),))
    fail("XAX.NATIVE.OPERATION", "x86_64", "NATIVE-ARITHMETIC-OPERATION", [Operation.ADD_WRAP, Operation.SUB_WRAP, Operation.MUL_WRAP, Operation.BIT_XOR], operation)


def _rotate_right_immediate(register: int, amount: int, width: int) -> bytes:
    if width not in (32, 64) or not 0 <= amount < width:
        fail("XAX.NATIVE.ROTATE", "x86_64", "NATIVE-ROTATE-RIGHT", [32, 64, "amount < width"], [width, amount])
    rex = 0x40 | (0x08 if width == 64 else 0) | (0x01 if register >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    return prefix + bytes((0xC1, 0xC8 | (register & 7), amount))


def _test_register(register: int, width: int) -> bytes:
    width = 64 if width == 64 else 32
    rex = 0x40 | (0x08 if width == 64 else 0) | (0x04 if register >= 8 else 0) | (0x01 if register >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    return prefix + bytes((0x85, 0xC0 | ((register & 7) << 3) | (register & 7)))


def _type_form(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> int:
    obj = resolve(cid)
    if obj.kind != Kind.TYPE or not obj.body:
        return 0
    from xax_compiler import Cursor
    return Cursor(obj.body, obj.cid.hex()).uleb()


def _value_width(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> int | None:
    width = value_bit_width(resolve(cid), resolve)
    return width if width is not None and 0 < width <= 64 else None


def _is_float_cid(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> bool:
    return _type_form(resolve, cid) == 7


def _xmm_memory(load: bool, xmm: int, offset: int, width: int) -> bytes:
    if width not in (32, 64) or offset < 0 or offset >= 1 << 31 or xmm >= 16:
        fail("XAX.NATIVE.FLOAT_ENCODING", "x86_64", "NATIVE-XMM-MEMORY", "f32/f64 stack access", [xmm, offset, width])
    prefix = b"\xf3" if width == 32 else b"\xf2"
    rex = bytes((0x44,)) if xmm >= 8 else b""
    opcode = 0x10 if load else 0x11
    reg = xmm & 7
    if offset < 128:
        return prefix + rex + b"\x0f" + bytes((opcode, 0x44 | (reg << 3), 0x24, offset))
    return prefix + rex + b"\x0f" + bytes((opcode, 0x84 | (reg << 3), 0x24)) + offset.to_bytes(4, "little")


def _xmm_binary_memory(operation: Operation, xmm: int, offset: int, width: int) -> bytes:
    opcode = {
        Operation.FLOAT_ADD: 0x58,
        Operation.FLOAT_SUB: 0x5C,
        Operation.FLOAT_MUL: 0x59,
        Operation.FLOAT_DIV: 0x5E,
    }[operation]
    prefix = b"\xf3" if width == 32 else b"\xf2"
    reg = xmm & 7
    rex = bytes((0x44,)) if xmm >= 8 else b""
    if offset < 128:
        return prefix + rex + b"\x0f" + bytes((opcode, 0x44 | (reg << 3), 0x24, offset))
    return prefix + rex + b"\x0f" + bytes((opcode, 0x84 | (reg << 3), 0x24)) + offset.to_bytes(4, "little")


def _xmm_compare_registers(left: int, right: int, width: int) -> bytes:
    if width not in (32, 64):
        fail("XAX.NATIVE.FLOAT_ENCODING", "x86_64", "NATIVE-XMM-COMPARE", [32, 64], width)
    prefix = b"" if width == 32 else b"\x66"
    rex = 0x40 | (0x04 if left >= 8 else 0) | (0x01 if right >= 8 else 0)
    rex_bytes = bytes((rex,)) if rex != 0x40 else b""
    return prefix + rex_bytes + b"\x0f\x2e" + bytes((0xC0 | ((left & 7) << 3) | (right & 7),))


def _cvtsi_uint32_to_float(width: int) -> bytes:
    prefix = b"\xf3" if width == 32 else b"\xf2"
    return prefix + b"\x48\x0f\x2a\xc0"


def _cvtt_float_to_int64(width: int) -> bytes:
    prefix = b"\xf3" if width == 32 else b"\xf2"
    return prefix + b"\x48\x0f\x2c\xc0"


def _float_convert_xmm(source_width: int, destination_width: int) -> bytes:
    if source_width == destination_width:
        return b""
    if (source_width, destination_width) == (32, 64):
        return b"\xf3\x0f\x5a\xc0"
    if (source_width, destination_width) == (64, 32):
        return b"\xf2\x0f\x5a\xc0"
    fail("XAX.NATIVE.FLOAT_ENCODING", "x86_64", "NATIVE-FLOAT-CONVERT", [[32, 64], [64, 32]], [source_width, destination_width])


def _xmm_compare_memory(xmm: int, offset: int, width: int) -> bytes:
    prefix = b"" if width == 32 else b"\x66"
    reg = xmm & 7
    rex = bytes((0x44,)) if xmm >= 8 else b""
    if offset < 128:
        return prefix + rex + b"\x0f\x2e" + bytes((0x44 | (reg << 3), 0x24, offset))
    return prefix + rex + b"\x0f\x2e" + bytes((0x84 | (reg << 3), 0x24)) + offset.to_bytes(4, "little")


def _mov_gpr_xmm(to_xmm: bool, xmm: int, register: int, width: int) -> bytes:
    # MOVD/MOVQ between integer and XMM carriers; raw float bits are preserved.
    if width not in (32, 64):
        fail("XAX.NATIVE.FLOAT_ENCODING", "x86_64", "NATIVE-XMM-MOVE", [32, 64], width)
    prefix = b"\x66"
    rex = 0x40 | (0x08 if width == 64 else 0) | (0x04 if xmm >= 8 else 0) | (0x01 if register >= 8 else 0)
    rex_bytes = bytes((rex,)) if rex != 0x40 else b""
    opcode = b"\x0f\x6e" if to_xmm else b"\x0f\x7e"
    return prefix + rex_bytes + opcode + bytes((0xC0 | ((xmm & 7) << 3) | (register & 7),))


def _call_register(register: int) -> bytes:
    rex = bytes((0x41,)) if register >= 8 else b""
    return rex + b"\xff" + bytes((0xD0 | (register & 7),))


def _and_immediate(register: int, value: int, width: int = 64) -> bytes:
    if not 0 <= value <= 0xFFFFFFFF:
        fail("XAX.NATIVE.IMMEDIATE", "x86_64", "NATIVE-AND-IMM32", "0..2^32-1", value)
    rex = 0x40 | (0x08 if width == 64 else 0) | (0x01 if register >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    return prefix + b"\x81" + bytes((0xE0 | (register & 7),)) + value.to_bytes(4, "little")


def _or_register(destination: int, source: int) -> bytes:
    rex = 0x48 | (0x04 if source >= 8 else 0) | (0x01 if destination >= 8 else 0)
    return bytes((rex, 0x09, 0xC0 | ((source & 7) << 3) | (destination & 7)))


def _and_register(destination: int, source: int) -> bytes:
    rex = 0x48 | (0x04 if source >= 8 else 0) | (0x01 if destination >= 8 else 0)
    return bytes((rex, 0x21, 0xC0 | ((source & 7) << 3) | (destination & 7)))


def _cmp_registers(left: int, right: int, width: int) -> bytes:
    width = 64 if width == 64 else 32
    rex = 0x40 | (0x08 if width == 64 else 0) | (0x04 if right >= 8 else 0) | (0x01 if left >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    return prefix + b"\x39" + bytes((0xC0 | ((right & 7) << 3) | (left & 7),))


def _shl32(register: int, amount: int) -> bytes:
    return (b"A" if register >= 8 else b"") + bytes((0xC1, 0xE0 | (register & 7), amount))


def _setcc(kind: IntCompare) -> bytes:
    opcode = {
        IntCompare.EQ: 0x94, IntCompare.NE: 0x95,
        IntCompare.ULT: 0x92, IntCompare.ULE: 0x96,
        IntCompare.UGT: 0x97, IntCompare.UGE: 0x93,
        IntCompare.SLT: 0x9C, IntCompare.SLE: 0x9E,
        IntCompare.SGT: 0x9F, IntCompare.SGE: 0x9D,
    }[kind]
    return b"\x0f" + bytes((opcode, 0xC0)) + b"\x0f\xb6\xc0"


def _setcc_register(kind: IntCompare, register: int) -> bytes:
    """setcc r8 + movzx r32, r8 for any general register."""
    opcode = _setcc(kind)[1]
    low = bytes((0x40 | (0x01 if register >= 8 else 0),)) if register >= 4 else b""
    extend = bytes((0x40 | (0x04 if register >= 8 else 0) | (0x01 if register >= 8 else 0),)) if register >= 4 else b""
    return low + b"\x0f" + bytes((opcode, 0xC0 | (register & 7))) + extend + b"\x0f\xb6" + bytes((0xC0 | ((register & 7) << 3) | (register & 7),))


def _float_setcc(kind: FloatCompare) -> bytes:
    if kind == FloatCompare.EQ:
        return b"\x0f\x94\xc0\x0f\x9b\xc2\x20\xd0\x0f\xb6\xc0"
    if kind == FloatCompare.NE:
        return b"\x0f\x95\xc0\x0f\x9a\xc2\x08\xd0\x0f\xb6\xc0"
    opcode = {FloatCompare.LT: 0x92, FloatCompare.LE: 0x96, FloatCompare.GT: 0x97, FloatCompare.GE: 0x93}[kind]
    prefix = b"\x0f" + bytes((opcode, 0xC0))
    if kind in (FloatCompare.LT, FloatCompare.LE):
        prefix += b"\x0f\x9b\xc2\x20\xd0"
    return prefix + b"\x0f\xb6\xc0"


def _mxcsr_store(offset: int) -> bytes:
    # STMXCSR m32, /3
    if offset < 128:
        return b"\x0f\xae\x5c\x24" + bytes((offset,))
    return b"\x0f\xae\x9c\x24" + offset.to_bytes(4, "little")


def _mxcsr_load(offset: int) -> bytes:
    # LDMXCSR m32, /2
    if offset < 128:
        return b"\x0f\xae\x54\x24" + bytes((offset,))
    return b"\x0f\xae\x94\x24" + offset.to_bytes(4, "little")


RSP = 4
RAX = 0
RDX = 2


def _layout(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> AbiLayout | None:
    obj = resolve(cid)
    if obj.kind != Kind.TYPE or not obj.body or _is_proof_type(obj) or _type_form(resolve, cid) not in (1, 2, 7, 8, 9, 10):
        return None
    return abi_layout(obj, resolve, 8)


def _slot_bytes(layout: AbiLayout) -> int:
    return max(8, _align(layout.size, 8))


def _is_aggregate_cid(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> bool:
    return _type_form(resolve, cid) in (8, 9, 10)


def _win64_by_reference(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> bool:
    """Win64 passes and returns aggregates of 1, 2, 4, or 8 bytes in a GPR, others by reference."""
    return _is_aggregate_cid(resolve, cid) and _layout(resolve, cid).size not in (1, 2, 4, 8)


def _abi_kind(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> str:
    if _is_float_cid(resolve, cid):
        return f"f{decode_float_width(resolve(cid))}"
    if _is_aggregate_cid(resolve, cid):
        return f"a{_layout(resolve, cid).size}"
    return f"u{_value_width(resolve, cid) or 64}"


def _rex(wide: bool, reg: int, base: int, *, force: bool = False) -> bytes:
    value = 0x40 | (0x08 if wide else 0) | (0x04 if reg >= 8 else 0) | (0x01 if base >= 8 else 0)
    return bytes((value,)) if value != 0x40 or force else b""


def _modrm_base(reg: int, base: int, offset: int) -> bytes:
    rm = base & 7
    if -128 <= offset < 128:
        head, displacement = 0x40, offset.to_bytes(1, "little", signed=True)
    else:
        head, displacement = 0x80, offset.to_bytes(4, "little", signed=True)
    return bytes((head | ((reg & 7) << 3) | rm,)) + (b"\x24" if rm == 4 else b"") + displacement


def _load_exact(reg: int, base: int, offset: int, size: int) -> bytes:
    """Zero-extending load of 1/2/4/8 bytes from [base+offset]."""
    opcode = {1: b"\x0f\xb6", 2: b"\x0f\xb7", 4: b"\x8b", 8: b"\x8b"}[size]
    return _rex(size == 8, reg, base) + opcode + _modrm_base(reg, base, offset)


def _store_exact(reg: int, base: int, offset: int, size: int) -> bytes:
    if size == 1:
        return _rex(False, reg, base, force=4 <= reg < 8) + b"\x88" + _modrm_base(reg, base, offset)
    return (b"\x66" if size == 2 else b"") + _rex(size == 8, reg, base) + b"\x89" + _modrm_base(reg, base, offset)


def _lea(reg: int, base: int, offset: int) -> bytes:
    return _rex(True, reg, base) + b"\x8d" + _modrm_base(reg, base, offset)


def _zero32(reg: int) -> bytes:
    return _rex(False, reg, reg) + b"\x31" + bytes((0xC0 | ((reg & 7) << 3) | (reg & 7),))


def _copy_bytes(destination_base: int, destination: int, source_base: int, source: int, size: int, temp: int = RAX) -> bytes:
    out, done = bytearray(), 0
    while done < size:
        chunk = next(item for item in (8, 4, 2, 1) if item <= size - done)
        out += _load_exact(temp, source_base, source + done, chunk) + _store_exact(temp, destination_base, destination + done, chunk)
        done += chunk
    return bytes(out)


def _zero_bytes(base: int, offset: int, size: int, temp: int = RAX) -> bytes:
    """Zero an 8-byte-multiple region so aggregate padding is deterministic."""
    return _zero32(temp) + b"".join(_store_exact(temp, base, offset + item, 8) for item in range(0, size, 8))


def _bits_width(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> int | None:
    obj = resolve(cid)
    if obj.kind != Kind.TYPE or not obj.body or obj.body[0] != 1:
        return None
    return decode_bits_width(obj)


def _constant_value(graph, ref: ValueRef, resolve: Callable[[bytes], SemanticObject]) -> int | None:
    """Integer value of ``ref`` when it is directly produced by a CONSTANT node."""
    if ref.tag != 1:
        return None
    node = graph.blocks[ref.block].nodes[ref.index]
    if node.operation != Operation.CONSTANT or node.entity is None:
        return None
    _type, value = _decode_constant(node.entity, resolve)
    return value if isinstance(value, int) else None


# Pointer consumers that address a frame-resident pointer by its static offset.
_STATIC_POINTER_CONSUMERS = frozenset(
    {
        Operation.LOAD_BITS_LE,
        Operation.STORE_BITS_LE,
        Operation.CHECKED_LOAD_BITS_LE,
        Operation.CHECKED_STORE_BITS_LE,
        Operation.RAW_LOAD_BITS_LE,
        Operation.ADDRESS_OFFSET,
        Operation.POINTER_CAST,
        *ATOMIC_OPERATIONS,
    }
)
DYNAMIC_MEMORY_OPERATIONS = frozenset(
    {
        Operation.LOAD_BITS_LE,
        Operation.STORE_BITS_LE,
        Operation.CHECKED_LOAD_BITS_LE,
        Operation.CHECKED_STORE_BITS_LE,
        Operation.RAW_LOAD_BITS_LE,
    }
)


def _escaping_pointers(graph, pointers: dict[ValueRef, int]) -> frozenset[ValueRef]:
    """Frame-resident pointers whose address value is observed outside a static access."""
    escaping: set[ValueRef] = set()
    for block in graph.blocks:
        for node in block.nodes:
            for position, operand in enumerate(node.operands):
                if operand in pointers and not (position == 0 and node.operation in _STATIC_POINTER_CONSUMERS):
                    escaping.add(operand)
        uses = (*block.terminator.values, *(value for _target, arguments in block.terminator.edges for value in arguments))
        escaping.update(value for value in uses if value in pointers)
    return frozenset(escaping)


def _emit_dynamic_memory(
    assembler: "_Assembler",
    node,
    target: NativeTargetDescription,
    value_slot: Callable[[ValueRef], int],
    result_ref: ValueRef,
    block_index: int,
    node_index: int,
    *,
    pointer_extent: int,
    static_base: int | None = None,
) -> None:
    """Lower a byte-addressed access whose base is a first-class pointer value.

    ``static_base`` reuses the same encoding for frame pointers whose access
    width the legacy fixed-offset path cannot encode (1/2-byte accesses).
    """
    if static_base is None:
        base, displacement = target.argument_registers[0], 0
        assembler.emit(_load(base, value_slot(node.operands[0])))
    else:
        base, displacement = RSP, static_base
    size = node.attributes[0]
    if node.operation in (Operation.LOAD_BITS_LE, Operation.RAW_LOAD_BITS_LE):
        assembler.emit(_load_exact(target.result_register, base, displacement, size))
        assembler.emit(_store(target.result_register, value_slot(result_ref)))
        return
    if node.operation == Operation.STORE_BITS_LE:
        assembler.emit(_load(target.result_register, value_slot(node.operands[1])))
        assembler.emit(_store_exact(target.result_register, base, displacement, size))
        return
    maximum = pointer_extent - size
    if maximum < 0:
        assembler.emit(b"\x0f\x0b")
        return
    index = target.scratch_registers[0]
    assembler.emit(_load(index, value_slot(node.operands[1])))  # 8 bytes: a bits<64> offset (OI-52 R2)
    assembler.emit(_cmp_imm32(index, maximum))
    in_bounds = f"dynamic-checked-{block_index}-{node_index}"
    assembler.relative(b"\x0f\x86", in_bounds)
    assembler.emit(b"\x0f\x0b")
    assembler.label(in_bounds)
    if node.operation == Operation.CHECKED_LOAD_BITS_LE:
        assembler.emit(_base_index_load(target.result_register, base, index, displacement, size))
        assembler.emit(_store(target.result_register, value_slot(result_ref)))
    else:
        assembler.emit(_load(target.result_register, value_slot(node.operands[2])))
        assembler.emit(_base_index_store(target.result_register, base, index, displacement, size))


# linux-x86_64-syscall-v1: integer/pointer arguments in this register order.
_SYSCALL_ARGUMENT_REGISTERS = (7, 6, 2, 10, 8, 9)  # rdi, rsi, rdx, r10, r8, r9


def encode_syscall_name(number: int, arguments: Sequence[int | str] | None = None) -> bytes:
    """Encode an explicit syscall register template as a foreign symbol name.

    ``arguments`` items are ``"$k"`` (the k-th machine operand) or exact
    unsigned 64-bit literals.  ``None`` passes the machine operands in order.
    The template is semantic identity: no argument is supplied implicitly.
    """
    if not 0 <= number < 1 << 31:
        raise ValueError("syscall number out of range")
    if arguments is None:
        return str(number).encode("ascii")
    items = []
    for item in arguments:
        if isinstance(item, str):
            if not (item.startswith("$") and item[1:].isdigit()):
                raise ValueError("syscall operand reference must be $k")
            items.append(item)
        else:
            if not 0 <= item < 1 << 64:
                raise ValueError("syscall literal must be an unsigned 64-bit value")
            items.append(str(item))
    if len(items) > len(_SYSCALL_ARGUMENT_REGISTERS):
        raise ValueError("Linux x86-64 syscalls take at most six arguments")
    return f"{number}:{','.join(items)}".encode("ascii")


def decode_syscall_name(name: bytes, machine_inputs: int) -> tuple[int, tuple[int | str, ...]]:
    """Inverse of :func:`encode_syscall_name`, validated against the operand count."""
    try:
        text = name.decode("ascii")
        number_text, _, template = text.partition(":")
        number = int(number_text)
        if str(number) != number_text:
            raise ValueError
        if not _:
            arguments: tuple[int | str, ...] = tuple(f"${index}" for index in range(machine_inputs))
        else:
            arguments = tuple(item if item.startswith("$") else int(item) for item in template.split(","))
        if encode_syscall_name(number, arguments if _ else None) != name:
            raise ValueError
    except ValueError:
        fail("XAX.FOREIGN.SYSCALL", name.hex(), "SYSCALL-TEMPLATE-CANONICAL", "nr or nr:arg,...", name.decode("ascii", "replace"))
    references = sorted(int(item[1:]) for item in arguments if isinstance(item, str))
    if references != list(range(machine_inputs)) or len(arguments) > len(_SYSCALL_ARGUMENT_REGISTERS):
        fail("XAX.FOREIGN.SYSCALL", name.hex(), "SYSCALL-TEMPLATE-OPERANDS", f"each of {machine_inputs} machine operands exactly once", list(arguments))
    return number, arguments


def host_syscall_name(declaration, resolve, machine_inputs: int) -> bytes | None:
    """The Linux syscall template an ``xax-host-v1`` declaration with one machine operand means: private anonymous
    mmap for ``commit`` and ``reserve`` (with MAP_NORESERVE) with an allocator contract, munmap of the released view's extent for ``free``
    with a deallocator contract and no allocator; None for any other declaration, which no target owns."""
    if machine_inputs != 1:
        return None
    if declaration.name in (b"commit", b"reserve") and declaration.allocator is not None:
        # ADR-460: reserve adds MAP_NORESERVE (0x4000): no swap accounting for pages never touched.
        return encode_syscall_name(9, (0, "$0", 3, 34 | (0x4000 if declaration.name == b"reserve" else 0), (1 << 64) - 1, 0))
    if declaration.name == b"free" and declaration.deallocator is not None and declaration.allocator is None:
        view = _heap_view_info(resolve(declaration.inputs[declaration.deallocator.token_input]))
        if view is not None:
            return encode_syscall_name(11, ("$0", view[0]))
    return None


def host_win64_import(name: bytes) -> tuple[bytes, bytes]:
    """The kernel32 import an ``xax-host-v1`` call lowers to on PE."""
    return b"kernel32.dll", b"VirtualFree" if name == b"free" else b"VirtualAlloc"


# sysv-x86_64-c: INTEGER-class arguments in this order (System V AMD64 psABI).
_SYSV_ARGUMENT_REGISTERS = (7, 6, 2, 1, 8, 9)  # rdi, rsi, rdx, rcx, r8, r9


def _sysv_integer_class(resolve: Callable[[bytes], SemanticObject], cid: bytes) -> bool:
    """bits<1..64> or a pointer: the psABI INTEGER class this lowering supports."""
    width = _value_width(resolve, cid)
    return bool(width) and width <= 64 and not _is_float_cid(resolve, cid) and not _is_aggregate_cid(resolve, cid)


def require_sysv_profile(target: NativeTargetDescription, graph_object: SemanticObject) -> None:
    """C imports need the profile that explicitly requests the dynamic loader."""
    if target.abi != X86_64_LINUX_ABI or target.image_format != X86_64_LINUX_ELF_DYNAMIC_FORMAT:
        fail("XAX.NATIVE.FOREIGN_ABI", graph_object.cid.hex(), "SYSV-C-REQUIRES-DYNAMIC-PROFILE", [X86_64_LINUX_ABI, X86_64_LINUX_ELF_DYNAMIC_FORMAT], [target.abi, target.image_format])


# psABI SSE class: f32/f64 scalars in xmm0..xmm7, independent of the INTEGER sequence.
_SYSV_VECTOR_REGISTERS = 8


def _sysv_scalar_classes(resolve: Callable[[bytes], SemanticObject], cids: Sequence[bytes]) -> list[tuple[bool, int]] | None:
    """``(is_sse, register)`` per scalar in psABI order, or ``None`` outside the lowered subset."""
    classes: list[tuple[bool, int]] = []
    integers = vectors = 0
    for cid in cids:
        if _is_float_cid(resolve, cid) and vectors < _SYSV_VECTOR_REGISTERS:
            classes.append((True, vectors))
            vectors += 1
        elif _sysv_integer_class(resolve, cid) and integers < len(_SYSV_ARGUMENT_REGISTERS):
            classes.append((False, _SYSV_ARGUMENT_REGISTERS[integers]))
            integers += 1
        else:
            return None
    return classes


def _emit_sysv_c_call(assembler: "_Assembler", node, resolve, target: NativeTargetDescription, value_slot, graph_object) -> None:
    """Call an imported C function through its GOT slot.

    The lowered subset is register-passed scalars: at most six INTEGER-class
    (integer or pointer, at most 64 bits) and at most eight SSE-class (f32/f64)
    arguments, and at most one such result (rax or xmm0).  Spill code keeps no
    value in registers across a node and every frame keeps RSP 16-byte aligned
    at calls, so the psABI caller obligations are met without saving anything.
    Aggregates, stack arguments, and variadic calls reject rather than being guessed.
    """
    require_sysv_profile(target, graph_object)
    machine = [(operand, cid) for operand, cid in zip(node.operands, node.operand_types) if not _is_proof_type(resolve(cid))]
    results = [cid for cid in node.results if not _is_proof_type(resolve(cid))]
    classes = _sysv_scalar_classes(resolve, [cid for _operand, cid in machine])
    if classes is None or len(results) > 1 or _sysv_scalar_classes(resolve, results) is None:
        fail("XAX.NATIVE.FOREIGN_ABI", graph_object.cid.hex(), "SYSV-C-SCALAR-CLASS", "<=6 INTEGER and <=8 SSE scalar arguments, <=1 scalar result", [len(machine), len(results)])
    for (sse, register), (operand, cid) in zip(classes, machine):
        if sse:
            assembler.emit(_xmm_memory(True, register, value_slot(operand), decode_float_width(resolve(cid))))
        else:
            assembler.emit(_load(register, value_slot(operand)))
    assembler.call_import(node.entity.cid)


# Label of the compiler-generated SysV entry adapter for a function (ADR-102).
# Labels are 33 bytes, so they never collide with a 32-byte CID.
_SYSV_ENTRY_LABEL = b"E"


def code_address_label(node, resolve: Callable[[bytes], SemanticObject]) -> bytes:
    """Relocation label of a FUNCTION_ADDRESS: the function itself, or its SysV entry adapter."""
    if foreign_entry_abi(resolve(node.results[0]), resolve) in (SYSV_X86_64_C_ABI, LEND_ENTRY_ABI):
        return _SYSV_ENTRY_LABEL + node.entity.cid
    return node.entity.cid


def _zero_extending_move(destination: int, source: int, width: int) -> bytes:
    """``mov``/``movzx`` of the low ``width`` bits of ``source`` into ``destination``."""
    rex = 0x40 | (0x04 if destination >= 8 else 0) | (0x01 if source >= 8 else 0)
    prefix = bytes((rex,)) if rex != 0x40 else b""
    modrm = bytes((0xC0 | ((destination & 7) << 3) | (source & 7),))
    if width == 64:
        return bytes((rex | 0x08, 0x8B)) + modrm
    if width == 32:
        return prefix + b"\x8b" + modrm
    if width == 16:
        return prefix + b"\x0f\xb7" + modrm
    return bytes((rex,)) + b"\x0f\xb6" + modrm  # REX selects sil/dil


def _sysv_entry_adapter(function: SemanticObject, resolve: Callable[[bytes], SemanticObject], target: NativeTargetDescription) -> tuple[bytes, int]:
    """SysV caller to XAX internal convention; returns ``(code, call displacement offset)``.

    A SysV caller enters with RSP 8 mod 16; reserving the 32-byte shadow space
    plus 8 restores the alignment the internal callee expects.  Internal
    callees preserve rbx, rbp, and r12-r15 (the SysV callee-saved set), and
    every other register the adapter touches is SysV caller-saved.  Narrow
    integer arguments are zero-extended explicitly because SysV leaves the
    bits above the C type unspecified.  The result is already in rax.
    """
    _graph, all_parameters, all_returns = _decode_function_interface(function, resolve)
    # Proof values are erased and a lend entry's borrowed view pointer is
    # elided from the results (ADR-101, ADR-115): the adapter maps machine values only.
    elided = borrowed_view_returns(all_parameters, all_returns, resolve)
    parameters = [cid for cid in all_parameters if not _is_proof_type(resolve(cid))]
    returns = [cid for index, cid in enumerate(all_returns) if not _is_proof_type(resolve(cid)) and index not in elided]
    widths = [_value_width(resolve, cid) for cid in parameters]
    if (
        len(parameters) > len(target.argument_registers) or len(returns) > 1
        or not all(_sysv_integer_class(resolve, cid) for cid in (*parameters, *returns))
        or any(width not in (8, 16, 32, 64) for width in widths)
    ):
        fail(
            "XAX.NATIVE.FOREIGN_ENTRY", function.cid.hex(), "SYSV-ENTRY-SIGNATURE",
            "<=4 integer/pointer parameters of 8/16/32/64 bits, <=1 integer/pointer result",
            [[cid.hex() for cid in parameters], [cid.hex() for cid in returns]],
        )
    code = bytearray(b"\x48\x83\xec\x28")  # sub rsp, 40
    # Highest position first: each SysV source is read before the internal register that overwrites it.
    for position in reversed(range(len(parameters))):
        code += _zero_extending_move(target.argument_registers[position], _SYSV_ARGUMENT_REGISTERS[position], widths[position])
    code += b"\xe8"
    call = len(code)
    code += bytes(4) + b"\x48\x83\xc4\x28\xc3"  # call function; add rsp, 40; ret
    return bytes(code), call


def _win64_foreign_call(node, graph_object) -> bytes | None:
    """Bytes that call a ``win64-c`` declaration after the arguments are placed: ``None`` for an import (the assembler
    binds ``call [rip+slot]``), or ``mov rax, [rcx]; call [rax+8k]`` for COM method slot k (ADR-260)."""
    from xax_compiler import com_method_slot

    declaration = decode_foreign_function(node.entity)
    if declaration.abi != b"win64-c":
        fail("XAX.FOREIGN.ABI", graph_object.cid.hex(), "NATIVE-FOREIGN-ABI", "win64-c", declaration.abi.decode("ascii", "replace"))
    slot = com_method_slot(declaration)
    if slot is None:
        return None
    if slot < 0:
        fail("XAX.FOREIGN.ABI", graph_object.cid.hex(), "WIN64-COM-METHOD", "vtable:<k> and a bits<64> interface pointer first", declaration.name.decode("ascii", "replace"))
    return b"\x48\x8b\x01\xff\x90" + (8 * slot).to_bytes(4, "little")


def _linux_syscall(node, resolve, target: NativeTargetDescription, value_slot, graph_object) -> bytes:
    declaration = decode_foreign_function(node.entity)
    if declaration.abi != LINUX_X86_64_SYSCALL_ABI or target.abi != X86_64_LINUX_ABI:
        fail("XAX.NATIVE.FOREIGN_ABI", graph_object.cid.hex(), "NATIVE-FOREIGN-ABI-TARGET", [LINUX_X86_64_SYSCALL_ABI.decode(), X86_64_LINUX_ABI], [declaration.abi.decode("ascii", "replace"), target.abi])
    machine = tuple(operand for operand, cid in zip(node.operands, node.operand_types) if not _is_proof_type(resolve(cid)))
    if sum(1 for cid in node.results if not _is_proof_type(resolve(cid))) > 1:
        fail("XAX.NATIVE.FOREIGN_ABI", graph_object.cid.hex(), "SYSCALL-ONE-RESULT", 1, len(node.results))
    number, arguments = decode_syscall_name(declaration.name, len(machine))
    code = bytearray()
    for register, argument in zip(_SYSCALL_ARGUMENT_REGISTERS, arguments):
        if isinstance(argument, str):
            code += _load(register, value_slot(machine[int(argument[1:])]))
        else:
            code += _immediate(register, argument)
    code += b"\xb8" + number.to_bytes(4, "little")  # mov eax, nr
    code += b"\x0f\x05"  # syscall (clobbers rcx, r11; no value lives in registers here)
    if declaration.allocator is not None:
        # The kernel reports failure as -4095..-1; the allocator contract's
        # nullable result is the explicit ABI projection of that range.
        code += b"\x48\x3d\x01\xf0\xff\xff"  # cmp rax, -4095
        code += b"\x72\x02"  # jb success
        code += b"\x31\xc0"  # xor eax, eax
    return bytes(code)


def _general_x86_target(target: NativeTargetDescription) -> bool:
    return (
        Operation.FLOAT_ADD in target.supported_operations
        or Operation.AGGREGATE_MAKE in target.supported_operations
        or Operation.SUM_MAKE in target.supported_operations
    )


def _function_closure(
    entry: SemanticObject,
    resolve: Callable[[bytes], SemanticObject],
    target: NativeTargetDescription,
) -> tuple[SemanticObject, ...]:
    functions: dict[bytes, SemanticObject] = {}

    def visit(function: SemanticObject) -> None:
        if function.cid in functions:
            return
        functions[function.cid] = function
        graph_object, parameters, returns = _decode_function_interface(function, resolve)
        machine_parameters = tuple(cid for cid in parameters if not _is_proof_type(resolve(cid)))
        # Borrowed views a call gives back are not returned in registers (ADR-101).
        elided = borrowed_view_returns(parameters, returns, resolve)
        machine_returns = tuple(cid for index, cid in enumerate(returns) if not _is_proof_type(resolve(cid)) and index not in elided)
        # A Win64 by-reference return consumes the first argument position.
        # The legacy raw profile remains register-only; the general profile
        # follows Win64 into 8-byte stack argument slots after the first four.
        hidden = int(bool(machine_returns) and _win64_by_reference(resolve, machine_returns[0]))
        if len(machine_returns) > 1 or (not _general_x86_target(target) and len(machine_parameters) + hidden > len(target.argument_registers)):
            fail("XAX.NATIVE.ABI", function.cid.hex(), "NATIVE-ABI-ARITY", ["Win64 stack arguments" if _general_x86_target(target) else len(target.argument_registers), 1], [len(machine_parameters) + hidden, len(machine_returns)])
        for cid in (*machine_parameters, *machine_returns):
            layout = _layout(resolve, cid)
            if layout is None or (not _is_aggregate_cid(resolve, cid) and layout.size > 8):
                fail("XAX.NATIVE.VALUE", function.cid.hex(), "NATIVE-ABI-VALUE", "scalar <=64 bits or aggregate with a target ABI layout", [cid.hex() for cid in (*parameters, *returns)])
        graph = parse_function_graph(function, resolve)
        for block in graph.blocks:
            for node in block.nodes:
                if node.operation not in target.supported_operations:
                    fail("XAX.NATIVE.UNSUPPORTED_OPERATION", graph_object.cid.hex(), "NATIVE-OP-TARGET-SUPPORTED", list(target.supported_operations), node.operation)
                entry_abi = foreign_entry_abi(resolve(node.results[0]), resolve) if node.operation == Operation.FUNCTION_ADDRESS else None
                if entry_abi in (SYSV_X86_64_C_ABI, LEND_ENTRY_ABI) and target.abi != X86_64_LINUX_ABI:
                    fail("XAX.NATIVE.FOREIGN_ENTRY", graph_object.cid.hex(), "SYSV-ENTRY-TARGET", [SYSV_X86_64_C_ABI.decode(), X86_64_LINUX_ABI], [entry_abi.decode("ascii", "replace"), target.abi])
                if entry_abi in (b"win64-c", b"win64-c-effect") and target.abi == X86_64_LINUX_ABI:
                    fail("XAX.NATIVE.FOREIGN_ENTRY", graph_object.cid.hex(), "WIN64-ENTRY-TARGET", "x86-64 Windows ABI", target.abi)
                if entry_abi not in (None, SYSV_X86_64_C_ABI, LEND_ENTRY_ABI, b"win64-c", b"win64-c-effect"):
                    fail("XAX.NATIVE.FOREIGN_ENTRY", graph_object.cid.hex(), "SYSV-ENTRY-TARGET", "x86-64 foreign entry ABI", entry_abi.decode("ascii", "replace"))
                if node.operation in (Operation.CALL_DIRECT, Operation.FUNCTION_ADDRESS):
                    if node.entity is not None and node.entity.kind == Kind.FUNCTION and not _is_erased_proof_function(node.entity, resolve):
                        visit(node.entity)
            if block.terminator.kind not in target.supported_terminators:
                fail("XAX.NATIVE.UNSUPPORTED_TERMINATOR", graph_object.cid.hex(), "NATIVE-TERMINATOR-TARGET-SUPPORTED", list(target.supported_terminators), block.terminator.kind)

    visit(entry)
    return tuple(functions[cid] for cid in sorted(functions))


PE_HOSTED_IDENTITY = b"x86_64-windows-pe-v1"


def _compile_register_resident_function(
    function: SemanticObject,
    graph_object: SemanticObject,
    graph,
    return_types: tuple[bytes, ...],
    resolve: Callable[[bytes], SemanticObject],
    target: NativeTargetDescription,
) -> tuple[bytes, tuple[tuple[int, bytes], ...], tuple[ArtifactSemanticRange, ...]] | None:
    allowed = {
        Operation.ADD_WRAP,
        Operation.SUB_WRAP,
        Operation.MUL_WRAP,
        Operation.CONSTANT,
        Operation.CALL_DIRECT,
        *RESOURCE_EFFECT_OPERATIONS,
    }
    # The hosted PE profile also keeps compares, foreign calls, function
    # addresses, and heap-view memory in registers; legacy load-image
    # profiles keep their pinned bytes (U1.2b).
    hosted = target.identity == PE_HOSTED_IDENTITY
    heap_values: set[ValueRef] = set()
    extents: dict[ValueRef, int] = {}
    if hosted:
        allowed |= {
            Operation.INT_COMPARE, Operation.CALL_FOREIGN, Operation.FUNCTION_ADDRESS, Operation.HEAP_VIEW,
            Operation.ADDRESS_OFFSET, Operation.POINTER_CAST, Operation.LOAD_BITS_LE, Operation.STORE_BITS_LE,
            Operation.CHECKED_LOAD_BITS_LE, Operation.CHECKED_STORE_BITS_LE, Operation.POINTER_ADDRESS,
        }
        for block_index, block in enumerate(graph.blocks):
            for node_index, node in enumerate(block.nodes):
                result = ValueRef.node_result(block_index, node_index)
                if node.operation == Operation.HEAP_VIEW:
                    heap_values.add(result)
                    extents[result] = node.attributes[0]
                elif node.operation in (Operation.ADDRESS_OFFSET, Operation.POINTER_CAST) and node.operands[0] in heap_values:
                    heap_values.add(result)
                    extents[result] = extents[node.operands[0]] - (node.attributes[0] if node.operation == Operation.ADDRESS_OFFSET else 0)
                memory_operand = node.operation in (
                    Operation.ADDRESS_OFFSET, Operation.POINTER_CAST, Operation.LOAD_BITS_LE, Operation.STORE_BITS_LE,
                    Operation.CHECKED_LOAD_BITS_LE, Operation.CHECKED_STORE_BITS_LE, Operation.POINTER_ADDRESS,
                )
                if memory_operand and node.operands[0] not in heap_values:
                    return None  # stack storage stays on the frame path
                if node.operation == Operation.INT_COMPARE and _bits_width(resolve, node.operand_types[0]) not in (32, 64):
                    return None
                if node.operation == Operation.CALL_FOREIGN:
                    machine_inputs = [cid for cid in node.operand_types if not _is_proof_type(resolve(cid))]
                    machine_results = [cid for cid in node.results if not _is_proof_type(resolve(cid))]
                    if len(machine_inputs) > len(target.argument_registers) or len(machine_results) > 1:
                        return None
                    if any(_is_float_cid(resolve, cid) or _is_aggregate_cid(resolve, cid) for cid in (*machine_inputs, *machine_results)):
                        return None
                if node.operation in (Operation.LOAD_BITS_LE, Operation.STORE_BITS_LE, Operation.CHECKED_LOAD_BITS_LE, Operation.CHECKED_STORE_BITS_LE):
                    value_cid = node.results[0] if node.operation in (Operation.LOAD_BITS_LE, Operation.CHECKED_LOAD_BITS_LE) else node.operand_types[-2]
                    if _is_float_cid(resolve, value_cid) or _is_aggregate_cid(resolve, value_cid):
                        return None
    if any(node.operation not in allowed for block in graph.blocks for node in block.nodes):
        return None
    if any(block.terminator.kind not in (TerminatorKind.RETURN, TerminatorKind.BRANCH, TerminatorKind.CONDITIONAL_BRANCH) for block in graph.blocks):
        return None
    _graph, function_parameters, function_returns = _decode_function_interface(function, resolve)
    machine_function_parameters = tuple(cid for cid in function_parameters if not _is_proof_type(resolve(cid)))
    if len(machine_function_parameters) > len(target.argument_registers):
        return None
    if any(not _bits_width(resolve, cid) for cid in (*function_parameters, *function_returns) if not _is_proof_type(resolve(cid))):
        return None
    for block in graph.blocks:
        for node in block.nodes:
            if node.operation in (Operation.ADD_WRAP, Operation.SUB_WRAP, Operation.MUL_WRAP, Operation.BIT_XOR, Operation.BIT_AND, Operation.BIT_OR):
                if _bits_width(resolve, node.results[0]) not in (32, 64):
                    return None  # narrow wrapping values use the masking frame path
            if node.operation == Operation.CALL_DIRECT:
                machine_call_inputs = tuple(cid for cid in node.operand_types if not _is_proof_type(resolve(cid)))
                if len(machine_call_inputs) > len(target.argument_registers):
                    return None
                if any(not _bits_width(resolve, cid) for cid in (*node.operand_types, *node.results) if not _is_proof_type(resolve(cid))):
                    return None

    allocatable = tuple(dict.fromkeys((*target.argument_registers, target.scratch_registers[0], target.result_register)))
    scratch = target.scratch_registers[1]
    if target.result_register is None or scratch in allocatable:
        return None

    widths: dict[ValueRef, int] = {}
    machine_parameters: dict[int, tuple[ValueRef, ...]] = {}
    for block_index, block in enumerate(graph.blocks):
        params: list[ValueRef] = []
        for index, type_cid in enumerate(block.parameters):
            width = (_value_width if hosted else _bits_width)(resolve, type_cid)
            if hosted and width and (_is_float_cid(resolve, type_cid) or _is_aggregate_cid(resolve, type_cid)):
                return None
            if width and width <= 64:
                value = ValueRef.parameter(block_index, index)
                widths[value] = width
                params.append(value)
        machine_parameters[block_index] = tuple(params)
        for node_index, node in enumerate(block.nodes):
            for result_index, type_cid in enumerate(node.results):
                width = _value_width(resolve, type_cid)
                if width and width <= 64:
                    widths[ValueRef.node_result(block_index, node_index, result_index)] = width

    has_call = any(
        node.operation == Operation.CALL_FOREIGN
        or node.operation == Operation.CALL_DIRECT and not _is_erased_proof_function(node.entity, resolve)
        for block in graph.blocks
        for node in block.nodes
    )
    edge_spill_base = target.shadow_space if has_call else 0
    edge_spill_count = max(
        (max(0, len(machine_parameters[index]) - len(allocatable)) for index in range(len(graph.blocks))),
        default=0,
    )
    # Values used outside their defining block get one frame home, written at
    # definition and reloaded where used (dominance guarantees the write first).
    crossing: set[ValueRef] = set()
    for block_index, block in enumerate(graph.blocks):
        referenced = [operand for node in block.nodes for operand in node.operands]
        referenced += list(block.terminator.values) + [value for _, arguments in block.terminator.edges for value in arguments]
        crossing.update(value for value in referenced if value in widths and value.block != block_index)
    home_base = edge_spill_base + edge_spill_count * 8
    home_offset = {
        value: home_base + index * 8
        for index, value in enumerate(sorted(crossing, key=lambda item: (item.tag, item.block, item.index, item.result)))
    }
    dynamic_spill_base = home_base + len(home_offset) * 8

    def block_uses(block_index: int) -> dict[ValueRef, tuple[int, ...]]:
        block = graph.blocks[block_index]
        uses: dict[ValueRef, list[int]] = {}
        for node_index, node in enumerate(block.nodes):
            for operand in node.operands:
                if operand in widths:
                    uses.setdefault(operand, []).append(node_index)
        position = len(block.nodes)
        for value in block.terminator.values:
            if value in widths:
                uses.setdefault(value, []).append(position)
        for _, arguments in block.terminator.edges:
            for value in arguments:
                if value in widths:
                    uses.setdefault(value, []).append(position)
        return {value: tuple(items) for value, items in uses.items()}

    uses_by_block = {index: block_uses(index) for index in range(len(graph.blocks))}

    def lower_block(block_index: int, assembler: _Assembler | None, ranges: list[ArtifactSemanticRange] | None = None) -> int:
        block = graph.blocks[block_index]
        uses = uses_by_block[block_index]
        last_use = {value: positions[-1] for value, positions in uses.items()}
        register_for: dict[ValueRef, int] = {}
        value_for_register: dict[int, ValueRef] = {}
        spill_offset: dict[ValueRef, int] = {}
        spill_id: dict[ValueRef, int] = {}
        free_spills: list[int] = []
        next_spill = 0
        max_spills = 0

        def emit(data: bytes) -> None:
            if assembler is not None:
                assembler.emit(data)

        def width_bytes(value: ValueRef) -> int:
            return 8 if widths[value] == 64 else 4

        def bind(value: ValueRef, register: int) -> None:
            old_value = value_for_register.get(register)
            if old_value is not None and old_value != value:
                register_for.pop(old_value, None)
            old_register = register_for.get(value)
            if old_register is not None and old_register != register:
                value_for_register.pop(old_register, None)
            register_for[value] = register
            value_for_register[register] = value

        def unbind(value: ValueRef) -> None:
            register = register_for.pop(value, None)
            if register is not None and value_for_register.get(register) == value:
                value_for_register.pop(register, None)

        def define(value: ValueRef, register: int) -> None:
            bind(value, register)
            if value in home_offset:
                emit(_store(register, home_offset[value], width_bytes(value)))
                spill_offset[value] = home_offset[value]
            if value not in last_use:
                release(value)

        for value, offset in home_offset.items():
            if value.block != block_index:
                spill_offset[value] = offset

        def release(value: ValueRef) -> None:
            unbind(value)
            slot = spill_id.pop(value, None)
            if slot is not None:
                spill_offset.pop(value, None)
                free_spills.append(slot)

        def next_use(value: ValueRef, position: int) -> int:
            return next((item for item in uses.get(value, ()) if item > position), 1 << 30)

        def spill(value: ValueRef, keep: bool = False) -> None:
            nonlocal next_spill, max_spills
            register = register_for[value]
            if value not in spill_offset:
                if free_spills:
                    slot = min(free_spills)
                    free_spills.remove(slot)
                else:
                    slot = next_spill
                    next_spill += 1
                    max_spills = max(max_spills, next_spill)
                spill_id[value] = slot
                spill_offset[value] = dynamic_spill_base + slot * 8
                emit(_store(register, spill_offset[value], width_bytes(value)))
            if not keep:
                unbind(value)

        def acquire(position: int, protected: set[ValueRef] | None = None) -> int:
            protected = protected or set()
            for register in allocatable:
                if register not in value_for_register:
                    return register
            candidates = [value for value in register_for if value not in protected]
            if not candidates:
                fail("XAX.NATIVE.REGISTER_PRESSURE", graph_object.cid.hex(), "NATIVE-SPILLABLE-REGISTER", "one non-protected live value", len(protected))
            victim = max(candidates, key=lambda value: (next_use(value, position), register_for[value], value.tag, value.block, value.index, value.result))
            register = register_for[victim]
            spill(victim)
            return register

        def ensure(value: ValueRef, position: int, protected: set[ValueRef] | None = None) -> int:
            if value in register_for:
                return register_for[value]
            try:
                offset = spill_offset[value]
            except KeyError:
                fail("XAX.NATIVE.VALUE", graph_object.cid.hex(), "NATIVE-VALUE-LOCATION", "register or spill", [value.block, value.index, value.result])
            register = acquire(position, protected)
            emit(_load(register, offset, width_bytes(value)))
            bind(value, register)
            return register

        def parallel_moves(assignments: list[tuple[int, int, int]]) -> None:
            pending = [(dst, src, width) for dst, src, width in assignments if dst != src]
            while pending:
                sources = {src for _, src, _ in pending}
                safe = next((i for i, (dst, _, _) in enumerate(pending) if dst not in sources), None)
                if safe is not None:
                    dst, src, width = pending.pop(safe)
                    emit(_move_register(dst, src, width))
                    continue
                dst, src, width = pending[0]
                emit(_move_register(scratch, src, width))
                pending = [(d, scratch if s == src else s, w) for d, s, w in pending]

        for index, value in enumerate(machine_parameters[block_index]):
            if index < len(allocatable):
                bind(value, allocatable[index])
            else:
                spill_offset[value] = edge_spill_base + (index - len(allocatable)) * 8
        for value in machine_parameters[block_index]:
            if value in home_offset:
                kind_register = register_for.get(value)
                if kind_register is not None:
                    emit(_store(kind_register, home_offset[value], width_bytes(value)))
                else:
                    emit(_load(scratch, spill_offset[value], width_bytes(value)))
                    emit(_store(scratch, home_offset[value], width_bytes(value)))
                spill_offset[value] = home_offset[value]
            if value not in last_use:
                release(value)

        def location(value: ValueRef) -> tuple[str, int]:
            if value in register_for:
                return "reg", register_for[value]
            if value in spill_offset:
                return "spill", spill_offset[value]
            fail("XAX.NATIVE.VALUE", graph_object.cid.hex(), "NATIVE-VALUE-LOCATION", "register or spill", [value.block, value.index, value.result])

        def copy_edge(target_block: int, arguments: tuple[ValueRef, ...]) -> None:
            destinations = machine_parameters[target_block]
            pairs: list[tuple[ValueRef, int, ValueRef]] = []
            for index, argument in enumerate(arguments):
                destination = ValueRef.parameter(target_block, index)
                if argument in widths and destination in widths:
                    pairs.append((argument, destinations.index(destination), destination))
            for source, index, destination in pairs:
                if index < len(allocatable):
                    continue
                destination_offset = edge_spill_base + (index - len(allocatable)) * 8
                kind, source_location = location(source)
                if kind == "reg":
                    emit(_store(source_location, destination_offset, width_bytes(destination)))
                elif source_location != destination_offset:
                    emit(_load(scratch, source_location, width_bytes(source)))
                    emit(_store(scratch, destination_offset, width_bytes(destination)))
            moves: list[tuple[int, int, int]] = []
            delayed: list[tuple[int, int, int]] = []
            for source, index, destination in pairs:
                if index >= len(allocatable):
                    continue
                kind, source_location = location(source)
                if kind == "reg":
                    moves.append((allocatable[index], source_location, widths[destination]))
                else:
                    delayed.append((allocatable[index], source_location, width_bytes(destination)))
            parallel_moves(moves)
            for register, offset, width in delayed:
                emit(_load(register, offset, width))

        def prepare_call(position: int, operands: tuple[ValueRef, ...]) -> set[ValueRef]:
            for operand in operands:
                ensure(operand, position)
            live_after = {value for value in set((*register_for, *spill_offset)) if last_use.get(value, -1) > position}
            for value in sorted(live_after, key=lambda item: (item.tag, item.block, item.index, item.result)):
                if value in register_for:
                    spill(value, keep=True)
            moves: list[tuple[int, int, int]] = []
            for destination, operand in zip(target.argument_registers, operands):
                kind, source = location(operand)
                if kind == "reg":
                    moves.append((destination, source, widths[operand]))
            parallel_moves(moves)
            for destination, operand in zip(target.argument_registers, operands):
                kind, source = location(operand)
                if kind == "spill":
                    emit(_load(destination, source, width_bytes(operand)))
            return live_after

        if assembler is not None:
            assembler.label(f"block-{block_index}")

        for node_index, node in enumerate(block.nodes):
            start = len(assembler.code) if assembler is not None else 0
            result = ValueRef.node_result(block_index, node_index)
            if node.operation in (Operation.ADD_WRAP, Operation.SUB_WRAP, Operation.MUL_WRAP):
                width = widths[result]
                left, right = node.operands
                left_register = ensure(left, node_index)
                right_register = ensure(right, node_index, {left} if right != left else set())
                if last_use.get(left) == node_index:
                    destination, source = left_register, right_register
                elif last_use.get(right) == node_index and node.operation in (Operation.ADD_WRAP, Operation.MUL_WRAP):
                    destination, source = right_register, left_register
                else:
                    destination, source = acquire(node_index, {left, right}), right_register
                    emit(_move_register(destination, left_register, width))
                emit(_register_arithmetic(node.operation, destination, source, width))
                for operand in {left, right}:
                    if last_use.get(operand) == node_index:
                        release(operand)
                define(result, destination)

            elif node.operation == Operation.CONSTANT:
                _, value = _decode_constant(node.entity, resolve)
                register = acquire(node_index)
                emit(_immediate(register, value))
                define(result, register)

            elif node.operation == Operation.CALL_FOREIGN or (node.operation == Operation.CALL_DIRECT and not _is_erased_proof_function(node.entity, resolve)):
                com_call = _win64_foreign_call(node, graph_object) if node.operation == Operation.CALL_FOREIGN else None
                operands = tuple(operand for operand in node.operands if operand in widths)
                results = tuple(
                    ValueRef.node_result(block_index, node_index, result_index)
                    for result_index, type_cid in enumerate(node.results)
                    if ValueRef.node_result(block_index, node_index, result_index) in widths
                )
                live_after = prepare_call(node_index, operands)
                if com_call is not None:
                    emit(com_call)
                elif assembler is not None:
                    if node.operation == Operation.CALL_FOREIGN:
                        assembler.call_import(node.entity.cid)
                    else:
                        assembler.call(node.entity.cid)
                for value in tuple(register_for):
                    unbind(value)
                for value in tuple(spill_id):
                    if value not in live_after:
                        release(value)
                if results:
                    define(results[0], target.result_register)

            elif node.operation == Operation.INT_COMPARE:
                left, right = node.operands
                left_register = ensure(left, node_index)
                right_register = ensure(right, node_index, {left})
                emit(_cmp_registers(left_register, right_register, widths[left]))
                for operand in {left, right}:
                    if last_use.get(operand) == node_index:
                        release(operand)
                destination = acquire(node_index)
                emit(_setcc_register(IntCompare(node.attributes[0]), destination))
                define(result, destination)

            elif node.operation == Operation.FUNCTION_ADDRESS:
                destination = acquire(node_index)
                if assembler is not None:
                    assembler.address(destination, code_address_label(node, resolve))
                define(result, destination)

            elif node.operation in (Operation.HEAP_VIEW, Operation.ADDRESS_OFFSET, Operation.POINTER_CAST, Operation.POINTER_ADDRESS):
                source = node.operands[0]
                source_register = ensure(source, node_index)
                if last_use.get(source) == node_index:
                    release(source)
                destination = acquire(node_index, {source} if source in register_for else set())
                if node.operation == Operation.ADDRESS_OFFSET:
                    emit(_lea(destination, source_register, node.attributes[0]))
                elif destination != source_register:
                    emit(_move_register(destination, source_register, 64))
                if node.operation == Operation.HEAP_VIEW:
                    # The allocator result is nullable: non-null provenance is trapped, not assumed.
                    emit(_test_register(destination, 64))
                    if assembler is not None:
                        nonnull = f"heap-view-nonnull-{block_index}-{node_index}"
                        assembler.relative(b"\x0f\x85", nonnull)
                        assembler.emit(b"\x0f\x0b")
                        assembler.label(nonnull)
                define(result, destination)

            elif node.operation in (Operation.LOAD_BITS_LE, Operation.CHECKED_LOAD_BITS_LE):
                size = node.attributes[0]
                checked = node.operation == Operation.CHECKED_LOAD_BITS_LE
                pointer = node.operands[0]
                protected = {pointer} | ({node.operands[1]} if checked else set())
                base = ensure(pointer, node_index)
                index_register = ensure(node.operands[1], node_index, {pointer}) if checked else None
                destination = acquire(node_index, protected)
                if checked:
                    maximum = extents[pointer] - size
                    if maximum < 0:
                        emit(b"\x0f\x0b")
                    else:
                        emit(_cmp_imm32(index_register, maximum))
                        if assembler is not None:
                            ok = f"checked-load-{block_index}-{node_index}"
                            assembler.relative(b"\x0f\x86", ok)
                            assembler.emit(b"\x0f\x0b")
                            assembler.label(ok)
                        emit(_base_index_load(destination, base, index_register, 0, size))
                else:
                    emit(_load_exact(destination, base, 0, size))
                for operand in protected:
                    if last_use.get(operand) == node_index:
                        release(operand)
                define(result, destination)

            elif node.operation in (Operation.STORE_BITS_LE, Operation.CHECKED_STORE_BITS_LE):
                size = node.attributes[0]
                checked = node.operation == Operation.CHECKED_STORE_BITS_LE
                pointer = node.operands[0]
                value = node.operands[2] if checked else node.operands[1]
                base = ensure(pointer, node_index)
                index_register = ensure(node.operands[1], node_index, {pointer}) if checked else None
                value_register = ensure(value, node_index, {pointer} | ({node.operands[1]} if checked else set()))
                if checked:
                    maximum = extents[pointer] - size
                    if maximum < 0:
                        emit(b"\x0f\x0b")
                    else:
                        emit(_cmp_imm32(index_register, maximum))
                        if assembler is not None:
                            ok = f"checked-store-{block_index}-{node_index}"
                            assembler.relative(b"\x0f\x86", ok)
                            assembler.emit(b"\x0f\x0b")
                            assembler.label(ok)
                        emit(_base_index_store(value_register, base, index_register, 0, size))
                else:
                    emit(_store_exact(value_register, base, 0, size))
                for operand in {pointer, value, *((node.operands[1],) if checked else ())}:
                    if last_use.get(operand) == node_index:
                        release(operand)

            elif node.operation not in RESOURCE_EFFECT_OPERATIONS and node.operation != Operation.CALL_DIRECT:
                return max_spills

            if assembler is not None and ranges is not None and len(assembler.code) > start:
                ranges.append(ArtifactSemanticRange(function.cid, block_index, node_index, start, len(assembler.code)))

        terminator = block.terminator
        position = len(block.nodes)
        if terminator.kind == TerminatorKind.RETURN:
            values = tuple(value for value in terminator.values if value in widths)
            if values:
                value = values[0]
                if value in register_for:
                    source = register_for[value]
                    if source != target.result_register:
                        emit(_move_register(target.result_register, source, widths[value]))
                else:
                    emit(_load(target.result_register, spill_offset[value], width_bytes(value)))
            else:
                emit(b"\x31\xc0")
            return max_spills
        if terminator.kind == TerminatorKind.BRANCH:
            target_block, arguments = terminator.edges[0]
            copy_edge(target_block, arguments)
            if assembler is not None:
                assembler.relative(b"\xe9", f"block-{target_block}")
        elif terminator.kind == TerminatorKind.CONDITIONAL_BRANCH:
            condition = terminator.values[0]
            register = ensure(condition, position)
            emit(_test_register(register, widths[condition]))
            false_label = f"false-{block_index}"
            if assembler is not None:
                assembler.relative(b"\x0f\x84", false_label)
            target_block, arguments = terminator.edges[0]
            copy_edge(target_block, arguments)
            if assembler is not None:
                assembler.relative(b"\xe9", f"block-{target_block}")
                assembler.label(false_label)
            target_block, arguments = terminator.edges[1]
            copy_edge(target_block, arguments)
            if assembler is not None:
                assembler.relative(b"\xe9", f"block-{target_block}")
        else:
            reason, _ = decode_trap_payload(terminator.payload)
            emit(_immediate(target.result_register, reason))
            emit(b"\x0f\x0b")
        return max_spills

    spill_count = max((lower_block(index, None) for index in range(len(graph.blocks))), default=0)
    payload = dynamic_spill_base + spill_count * 8
    frame_size = (_align(payload + 8, target.stack_alignment) - 8) if payload else 0
    assembler = _Assembler()
    if frame_size:
        assembler.emit(_reserve_stack(frame_size, target))
    if graph.entry:
        assembler.relative(b"\xe9", f"block-{graph.entry}")
    ranges: list[ArtifactSemanticRange] = []
    for block_index, block in enumerate(graph.blocks):
        observed = lower_block(block_index, assembler, ranges)
        if observed > spill_count:
            fail("XAX.NATIVE.SPILL_PLAN", graph_object.cid.hex(), "NATIVE-SPILL-PLAN-DETERMINISTIC", spill_count, observed)
        if block.terminator.kind == TerminatorKind.RETURN:
            if frame_size:
                assembler.emit(b"\x48\x81\xc4" + frame_size.to_bytes(4, "little"))
            assembler.emit(b"\xc3")
    code, calls = assembler.finish()
    return code, calls, tuple(ranges)


def _compile_function(
    function: SemanticObject,
    resolve: Callable[[bytes], SemanticObject],
    target: NativeTargetDescription,
    atomic_policy: AtomicLegalizationPolicy,
    process_entry: bool = False,
    view=None,
    marks: dict | None = None,
) -> tuple[bytes, tuple[tuple[int, bytes], ...], tuple[ArtifactSemanticRange, ...]]:
    """Lower one function.

    ``process_entry`` marks a function entered by the OS with RSP 16-byte
    aligned and no return address (Linux ELF ``e_entry``): its frame is laid
    out for that alignment and ``ret`` becomes an explicit trap, because the
    process contract requires an explicit exit call instead of a return.
    """
    graph_object, parameter_types, return_types = _decode_function_interface(function, resolve)
    graph = parse_function_graph(function, resolve)
    for block in graph.blocks:
        for node in block.nodes:
            if node.operation in ATOMIC_OPERATIONS:
                capability = atomic_capability(target, *_atomic_node_request(node, resolve))
                selected = select_atomic_legalization(capability, atomic_policy)
                if selected == AtomicSupport.UNSUPPORTED:
                    fail(
                        "XAX.NATIVE.ATOMIC_UNSUPPORTED",
                        graph_object.cid.hex(),
                        "NATIVE-ATOMIC-CAPABILITY",
                        [AtomicSupport.NATIVE.name.lower(), AtomicSupport.BOUNDED_SEQUENCE.name.lower()],
                        capability.support.name.lower(),
                    )
                if selected == AtomicSupport.RUNTIME_ASSIST:
                    fail(
                        "XAX.NATIVE.ATOMIC_RUNTIME_ASSIST",
                        graph_object.cid.hex(),
                        "NATIVE-ATOMIC-RUNTIME-ASSIST-EXPLICIT",
                        "backend-declared explicit assist",
                        "none",
                    )
    if target.abi == X86_64_LINUX_ABI or target.identity == PE_HOSTED_IDENTITY:
        # One register allocator for the hosted x86-64 profiles (OI-38, ADR-095).
        from xax_inline import inline_leaf_calls
        from xax_prefetch import prefetch_next_iteration
        from xax_x86_64_regalloc import compile_register_resident

        # ``view``: the lowering view the XAX general backend decided (S12b, ADR-269), else the bootstrap's; with
        # ``marks`` that backend also selected the prefetch on it (S12c.1, ADR-270).
        if view is not None and marks is not None:
            prefetches = marks
        else:
            view, prefetches = prefetch_next_iteration(view if view is not None else inline_leaf_calls(graph, resolve), resolve)
        allocated = compile_register_resident(function, graph_object, view, parameter_types, return_types, resolve, target, process_entry, prefetches)
        if allocated is not None:
            return allocated
    register_resident = None if process_entry else _compile_register_resident_function(
        function, graph_object, graph, return_types, resolve, target
    )
    if register_resident is not None:
        return register_resident

    # Every machine value owns a frame slot holding its target ABI layout bytes
    # (zero padded to 8).  Scalars keep the historical one-qword slot; larger
    # aggregates occupy consecutive qwords.
    slots: dict[ValueRef, int] = {}
    layouts: dict[ValueRef, AbiLayout] = {}
    outgoing_stack_slots = 0
    for block in graph.blocks:
        for node in block.nodes:
            if node.operation not in (Operation.CALL_DIRECT, Operation.CALL_FOREIGN, Operation.CALL_INDIRECT):
                continue
            machine_inputs = [cid for cid in node.operand_types if not _is_proof_type(resolve(cid))]
            if node.operation == Operation.CALL_INDIRECT and machine_inputs:
                machine_inputs = machine_inputs[1:]
            machine_results = [cid for cid in node.results if not _is_proof_type(resolve(cid))]
            hidden_call_return = int(bool(machine_results) and _win64_by_reference(resolve, machine_results[0]))
            outgoing_stack_slots = max(
                outgoing_stack_slots,
                max(0, len(machine_inputs) + hidden_call_return - len(target.argument_registers)),
            )
    # At every real call RSP already names the mandatory 32-byte Win64 home
    # area; stack arguments occupy successive 8-byte slots immediately after it.
    cursor = target.shadow_space + outgoing_stack_slots * 8

    for block_index, block in enumerate(graph.blocks):
        for index, type_cid in enumerate(block.parameters):
            if _is_proof_type(resolve(type_cid)):
                continue
            layout = _layout(resolve, type_cid)
            if layout is None or (not _is_aggregate_cid(resolve, type_cid) and layout.size > 8):
                fail("XAX.NATIVE.BLOCK_TYPE", graph_object.cid.hex(), "NATIVE-BLOCK-PARAMETER-VALUE", "scalar <=64 bits or aggregate", type_cid.hex())
            if _win64_by_reference(resolve, type_cid):
                # Win64 requires caller-provided indirect aggregate temporaries
                # to be 16-byte aligned.  Align every by-reference aggregate
                # slot so the same storage is also valid as a hidden-return
                # destination or a subsequent indirect argument source.
                cursor = _align(cursor, 16)
            slots[ValueRef.parameter(block_index, index)] = cursor
            layouts[ValueRef.parameter(block_index, index)] = layout
            cursor += _slot_bytes(layout)
        for node_index, node in enumerate(block.nodes):
            for result_index, type_cid in enumerate(node.results):
                layout = _layout(resolve, type_cid)
                if layout is not None and (_is_aggregate_cid(resolve, type_cid) or layout.size <= 8):
                    if _win64_by_reference(resolve, type_cid):
                        cursor = _align(cursor, 16)
                    slots[ValueRef.node_result(block_index, node_index, result_index)] = cursor
                    layouts[ValueRef.node_result(block_index, node_index, result_index)] = layout
                    cursor += _slot_bytes(layout)

    temporary_base = cursor
    cursor += max(
        (
            sum(_slot_bytes(layouts[ValueRef.parameter(block_index, index)]) for index in range(len(block.parameters)) if ValueRef.parameter(block_index, index) in slots)
            for block_index, block in enumerate(graph.blocks)
        ),
        default=0,
    )
    pointers: dict[ValueRef, int] = {}
    # Proven heap views: (view root value whose frame slot holds the base, byte offset).
    heap_pointers: dict[ValueRef, tuple[ValueRef, int]] = {}
    pointer_extents: dict[ValueRef, int] = {}
    # Profiles with a foreign/heap boundary treat pointers as first-class
    # machine values; legacy profiles keep their frame-offset-only pointers.
    dynamic_pointers = Operation.HEAP_VIEW in target.supported_operations and (
        target.abi == X86_64_LINUX_ABI or target.identity == PE_HOSTED_IDENTITY
    )
    for block_index, block in enumerate(graph.blocks):
        for node_index, node in enumerate(block.nodes):
            result = ValueRef.node_result(block_index, node_index)
            if node.operation == Operation.STACK_ALLOC:
                cursor = _align(cursor, node.attributes[1])
                pointers[result] = cursor
                pointer_extents[result] = node.attributes[0]
                cursor += node.attributes[0]
            elif node.operation == Operation.ADDRESS_OFFSET:
                if node.operands[0] in heap_pointers:
                    root, offset = heap_pointers[node.operands[0]]
                    heap_pointers[result] = (root, offset + node.attributes[0])
                    pointer_extents[result] = pointer_extents[node.operands[0]] - node.attributes[0]
                    continue
                if node.operands[0] in pointers:
                    pointers[result] = pointers[node.operands[0]] + node.attributes[0]
                    pointer_extents[result] = pointer_extents[node.operands[0]] - node.attributes[0]
                elif not dynamic_pointers:
                    fail("XAX.NATIVE.POINTER", graph_object.cid.hex(), "NATIVE-POINTER-LOCAL", "local stack pointer", node.operands[0].index)
            elif node.operation == Operation.POINTER_CAST:
                if node.operands[0] in pointers:
                    pointers[result] = pointers[node.operands[0]]
                    pointer_extents[result] = pointer_extents[node.operands[0]]
                elif node.operands[0] in heap_pointers:
                    heap_pointers[result] = heap_pointers[node.operands[0]]
                    pointer_extents[result] = pointer_extents[node.operands[0]]
            elif node.operation == Operation.HEAP_VIEW:
                heap_pointers[result] = (result, 0)
                pointer_extents[result] = node.attributes[0]

    escaping_pointers = _escaping_pointers(graph, pointers) if dynamic_pointers else frozenset()
    float_control = any(
        node.operation in (
            Operation.FLOAT_ADD, Operation.FLOAT_SUB, Operation.FLOAT_MUL, Operation.FLOAT_DIV,
            Operation.FLOAT_COMPARE, Operation.UINT_TO_FLOAT, Operation.FLOAT_TO_UINT_TRUNC, Operation.FLOAT_CONVERT,
            Operation.SINT_TO_FLOAT, Operation.FLOAT_TO_SINT_TRUNC,
        )
        for block in graph.blocks for node in block.nodes
    )
    mxcsr_old = mxcsr_ieee = None
    if float_control:
        mxcsr_old, mxcsr_ieee = cursor, cursor + 4
        cursor += 8
    # The function's own borrowed views stay with the caller (ADR-101): only the rest is returned (issue #445).
    own_elided = borrowed_view_returns(parameter_types, return_types, resolve)
    machine_returns = tuple(cid for index, cid in enumerate(return_types) if not _is_proof_type(resolve(cid)) and index not in own_elided)
    hidden_return = bool(machine_returns) and _win64_by_reference(resolve, machine_returns[0])
    return_pointer_slot = None
    if hidden_return:
        return_pointer_slot = cursor
        cursor += 8
    # A by-reference argument is a caller-owned copy the callee may write, so
    # each such argument of each call gets its own frame copy.
    call_copies: dict[tuple[int, int, int], int] = {}
    for block_index, block in enumerate(graph.blocks):
        for node_index, node in enumerate(block.nodes):
            if node.operation not in (Operation.CALL_DIRECT, Operation.CALL_FOREIGN, Operation.CALL_INDIRECT):
                continue
            for operand_index, type_cid in enumerate(node.operand_types):
                if not _is_proof_type(resolve(type_cid)) and _win64_by_reference(resolve, type_cid):
                    cursor = _align(cursor, 16)
                    call_copies[(block_index, node_index, operand_index)] = cursor
                    cursor += _slot_bytes(_layout(resolve, type_cid))
    # A called function starts with RSP % 16 == 8 (return address pushed); a
    # process entry starts aligned with nothing pushed.
    entry_bias = 0 if process_entry else 8
    frame_size = _align(cursor + entry_bias, target.stack_alignment) - entry_bias
    assembler = _Assembler()
    assembler.emit(_reserve_stack(frame_size, target))
    entry = graph.blocks[graph.entry]
    argument_position = 0
    if hidden_return:
        assembler.emit(_store(target.argument_registers[0], return_pointer_slot))
        argument_position = 1
    for index, type_cid in enumerate(entry.parameters):
        if _is_proof_type(resolve(type_cid)):
            continue
        value_ref = ValueRef.parameter(graph.entry, index)
        destination = slots[value_ref]
        layout = layouts[value_ref]
        if argument_position < len(target.argument_registers):
            if _is_float_cid(resolve, type_cid):
                assembler.emit(_xmm_memory(False, argument_position, destination, decode_float_width(resolve(type_cid))))
            elif _is_aggregate_cid(resolve, type_cid):
                register = target.argument_registers[argument_position]
                assembler.emit(_zero_bytes(RSP, destination, _slot_bytes(layout)))
                if _win64_by_reference(resolve, type_cid):
                    assembler.emit(_copy_bytes(RSP, destination, register, 0, layout.size))
                else:
                    assembler.emit(_store_exact(register, RSP, destination, layout.size))
            else:
                assembler.emit(_store(target.argument_registers[argument_position], destination))
        else:
            incoming = frame_size + 8 + target.shadow_space + (argument_position - len(target.argument_registers)) * 8
            if _is_float_cid(resolve, type_cid):
                assembler.emit(_xmm_memory(True, 4, incoming, decode_float_width(resolve(type_cid))))
                assembler.emit(_xmm_memory(False, 4, destination, decode_float_width(resolve(type_cid))))
            elif _is_aggregate_cid(resolve, type_cid):
                assembler.emit(_zero_bytes(RSP, destination, _slot_bytes(layout)))
                if _win64_by_reference(resolve, type_cid):
                    assembler.emit(_load(target.scratch_registers[0], incoming))
                    assembler.emit(_copy_bytes(RSP, destination, target.scratch_registers[0], 0, layout.size))
                else:
                    assembler.emit(_load_exact(target.scratch_registers[0], RSP, incoming, layout.size))
                    assembler.emit(_store_exact(target.scratch_registers[0], RSP, destination, layout.size))
            else:
                assembler.emit(_load(target.scratch_registers[0], incoming))
                assembler.emit(_store(target.scratch_registers[0], destination))
        argument_position += 1
    if graph.entry:
        assembler.relative(b"\xe9", f"block-{graph.entry}")
    node_ranges: list[ArtifactSemanticRange] = []

    def heap_base_register(pointer: ValueRef) -> tuple[int, int]:
        root, offset = heap_pointers[pointer]
        assembler.emit(_load(target.scratch_registers[1], slots[root]))
        return target.scratch_registers[1], offset

    def value_slot(value: ValueRef) -> int:
        try:
            return slots[value]
        except KeyError:
            fail("XAX.NATIVE.VALUE", graph_object.cid.hex(), "NATIVE-VALUE-MACHINE", "scalar/compact value <=64 bits", [value.block, value.index, value.result])

    def begin_float() -> None:
        if mxcsr_old is None or mxcsr_ieee is None:
            return
        assembler.emit(_mxcsr_store(mxcsr_old))
        assembler.emit(_load(target.result_register, mxcsr_old, 4))
        assembler.emit(_and_immediate(target.result_register, 0xFFFF1FBF, width=32))
        assembler.emit(_store(target.result_register, mxcsr_ieee, 4))
        assembler.emit(_mxcsr_load(mxcsr_ieee))

    def end_float() -> None:
        if mxcsr_old is not None:
            assembler.emit(_mxcsr_load(mxcsr_old))

    def mask_register(register: int, width: int) -> None:
        if width >= 64:
            return
        mask = (1 << width) - 1
        if mask <= 0xFFFFFFFF:
            assembler.emit(_and_immediate(register, mask, width=32 if width <= 32 else 64))
            return
        temporary = target.scratch_registers[1] if register != target.scratch_registers[1] else target.result_register
        assembler.emit(_immediate(temporary, mask))
        assembler.emit(_and_register(register, temporary))

    def copy_edge(target_block: int, arguments: tuple[ValueRef, ...]) -> None:
        machine_arguments = tuple(
            (argument, ValueRef.parameter(target_block, index))
            for index, argument in enumerate(arguments)
            if argument in slots and ValueRef.parameter(target_block, index) in slots
        )
        placements: list[tuple[int, ValueRef, int]] = []
        temporary = temporary_base
        for argument, destination in machine_arguments:
            size = _slot_bytes(layouts[destination])
            for qword in range(0, size, 8):
                assembler.emit(_load(target.scratch_registers[1], value_slot(argument) + qword))
                assembler.emit(_store(target.scratch_registers[1], temporary + qword))
            placements.append((temporary, destination, size))
            temporary += size
        for temporary, destination, size in placements:
            for qword in range(0, size, 8):
                assembler.emit(_load(target.scratch_registers[1], temporary + qword))
                assembler.emit(_store(target.scratch_registers[1], slots[destination] + qword))

    for block_index, block in enumerate(graph.blocks):
        assembler.label(f"block-{block_index}")
        for node_index, node in enumerate(block.nodes):
            node_start = len(assembler.code)
            if node.operation in (Operation.LOAD_BITS_LE, Operation.STORE_BITS_LE, Operation.CHECKED_LOAD_BITS_LE, Operation.CHECKED_STORE_BITS_LE):
                value_cid = node.results[0] if node.operation in (Operation.LOAD_BITS_LE, Operation.CHECKED_LOAD_BITS_LE) else node.operand_types[-2]
                if _type_form(resolve, value_cid) == 2 and node.attributes[0] * 8 != target.pointer_bits:
                    fail("XAX.NATIVE.POINTER_WIDTH", graph_object.cid.hex(), "NATIVE-POINTER-ELEMENT-WIDTH", target.pointer_bits // 8, node.attributes[0])
            result_ref = ValueRef.node_result(block_index, node_index)
            if node.operation in (Operation.UDIV, Operation.UREM):
                width = _bits_width(resolve, node.results[0])
                if width not in (32, 64):
                    fail("XAX.NATIVE.BITS", graph_object.cid.hex(), "NATIVE-BITS-SUPPORTED", [32, 64], width)
                divisor = target.scratch_registers[0]
                assembler.emit(_load(target.result_register, value_slot(node.operands[0]), 8 if width == 64 else 4))
                if (_constant_value(graph, node.operands[1], resolve) or 0) == 0:
                    # Divisor not proven nonzero: the explicit portable trap is emitted.
                    assembler.emit(_load(divisor, value_slot(node.operands[1]), 8 if width == 64 else 4))
                    assembler.emit(_test_register(divisor, width))
                    nonzero = f"divisor-nonzero-{block_index}-{node_index}"
                    assembler.relative(b"\x0f\x85", nonzero)
                    assembler.emit(_immediate(target.result_register, TrapReason.INTEGER_DIVIDE_BY_ZERO))
                    assembler.emit(b"\x0f\x0b")
                    assembler.label(nonzero)
                else:
                    assembler.emit(_load(divisor, value_slot(node.operands[1]), 8 if width == 64 else 4))
                assembler.emit(_zero32(RDX))
                assembler.emit(_rex(width == 64, 0, divisor) + b"\xf7" + bytes((0xF0 | (divisor & 7),)))  # div divisor
                quotient_or_remainder = target.result_register if node.operation == Operation.UDIV else RDX
                assembler.emit(_store(quotient_or_remainder, value_slot(result_ref)))
            elif node.operation in (Operation.INT_TRUNCATE, Operation.INT_ZERO_EXTEND):
                # Machine slots hold zero-extended values, so widening is a copy
                # and narrowing masks to the exact result width.
                assembler.emit(_load(target.result_register, value_slot(node.operands[0])))
                if node.operation == Operation.INT_TRUNCATE:
                    mask_register(target.result_register, _bits_width(resolve, node.results[0]))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation in (Operation.ADD_WRAP, Operation.SUB_WRAP, Operation.MUL_WRAP, Operation.BIT_XOR, Operation.BIT_AND, Operation.BIT_OR):
                width = _bits_width(resolve, node.results[0])
                assembler.emit(_load(target.result_register, value_slot(node.operands[0]), 8 if width == 64 else 4))
                assembler.emit(_load(target.scratch_registers[0], value_slot(node.operands[1]), 8 if width == 64 else 4))
                assembler.emit(_arithmetic(node.operation, 32 if 0 < width < 32 else width))
                if 0 < width < 32:
                    mask_register(target.result_register, width)
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.ROTATE_RIGHT:
                width = _bits_width(resolve, node.results[0])
                assembler.emit(_load(target.result_register, value_slot(node.operands[0]), 8 if width == 64 else 4))
                assembler.emit(_rotate_right_immediate(target.result_register, node.attributes[0], width))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.CONSTANT:
                type_cid, value = _decode_constant(node.entity, resolve)
                if _is_float_cid(resolve, type_cid):
                    width = decode_float_width(resolve(type_cid))
                    assembler.emit(_immediate(target.result_register, _float_raw_bits(value, width)))
                    assembler.emit(_store(target.result_register, value_slot(result_ref), width // 8))
                else:
                    assembler.emit(_immediate(target.result_register, value))
                    assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation in (Operation.FLOAT_ADD, Operation.FLOAT_SUB, Operation.FLOAT_MUL, Operation.FLOAT_DIV):
                width = decode_float_width(resolve(node.results[0]))
                begin_float()
                assembler.emit(_xmm_memory(True, 0, value_slot(node.operands[0]), width))
                assembler.emit(_xmm_binary_memory(node.operation, 0, value_slot(node.operands[1]), width))
                assembler.emit(_xmm_memory(False, 0, value_slot(result_ref), width))
                end_float()
            elif node.operation == Operation.FLOAT_COMPARE:
                width = decode_float_width(resolve(node.operand_types[0]))
                begin_float()
                assembler.emit(_xmm_memory(True, 0, value_slot(node.operands[0]), width))
                assembler.emit(_xmm_compare_memory(0, value_slot(node.operands[1]), width))
                assembler.emit(_float_setcc(FloatCompare(node.attributes[0])))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
                end_float()
            elif node.operation in (Operation.UINT_TO_FLOAT, Operation.SINT_TO_FLOAT):
                width = decode_float_width(resolve(node.results[0]))
                source_width = decode_bits_width(resolve(node.operand_types[0]))
                signed = node.operation == Operation.SINT_TO_FLOAT
                begin_float()
                assembler.emit(_load(target.result_register, value_slot(node.operands[0]), 4 if source_width <= 32 else 8))
                if signed and source_width == 32:
                    assembler.emit(b"\x48\x63\xc0")  # movsxd rax, eax
                elif signed and source_width < 64:
                    assembler.emit(bytes((0x48, 0xC1, 0xE0, 64 - source_width)))  # shl rax, 64-w
                    assembler.emit(bytes((0x48, 0xC1, 0xF8, 64 - source_width)))  # sar rax, 64-w
                if signed or source_width < 64:
                    # Every unsigned value below 2**63 is exactly representable
                    # as a signed 64-bit source; one cvtsi2s rounds once.
                    assembler.emit(_cvtsi_uint32_to_float(width))
                else:
                    large = f"uint64-to-float-large-{block_index}-{node_index}"
                    converted = f"uint64-to-float-done-{block_index}-{node_index}"
                    assembler.emit(b"\x48\x85\xc0")  # test rax, rax
                    assembler.relative(b"\x0f\x88", large)
                    assembler.emit(_cvtsi_uint32_to_float(width))
                    assembler.relative(b"\xe9", converted)
                    assembler.label(large)
                    # Halve with a sticky low bit, convert, double: one correct rounding.
                    assembler.emit(_move_register(10, RAX, 64))
                    assembler.emit(b"\x49\xd1\xea")  # shr r10, 1
                    assembler.emit(b"\x83\xe0\x01")  # and eax, 1
                    assembler.emit(_or_register(10, RAX))
                    assembler.emit((b"\xf3" if width == 32 else b"\xf2") + b"\x49\x0f\x2a\xc2")  # cvtsi2s xmm0, r10
                    assembler.emit((b"\xf3" if width == 32 else b"\xf2") + b"\x0f\x58\xc0")  # adds xmm0, xmm0
                    assembler.label(converted)
                assembler.emit(_xmm_memory(False, 0, value_slot(result_ref), width))
                end_float()
            elif node.operation in (Operation.FLOAT_TO_UINT_TRUNC, Operation.FLOAT_TO_SINT_TRUNC):
                in_width = decode_float_width(resolve(node.operand_types[0]))
                out_width = decode_bits_width(resolve(node.results[0]))
                signed = node.operation == Operation.FLOAT_TO_SINT_TRUNC
                trap = f"float-convert-trap-{block_index}-{node_index}"
                done = f"float-convert-done-{block_index}-{node_index}"
                prefix = b"\xf3" if in_width == 32 else b"\xf2"

                def compare_with(value: float) -> None:
                    assembler.emit(_immediate(target.result_register, _float_raw_bits(value, in_width)))
                    assembler.emit(_mov_gpr_xmm(True, 1, target.result_register, in_width))
                    assembler.emit(_xmm_compare_registers(0, 1, in_width))

                begin_float()
                assembler.emit(_xmm_memory(True, 0, value_slot(node.operands[0]), in_width))
                if signed:
                    # Truncation fits iff -2**(w-1)-1 < v < 2**(w-1).  When the
                    # exclusive lower bound is not representable, the next
                    # representable value up is -2**(w-1) itself.  Unordered
                    # compares set CF, so NaN traps on the lower check.
                    lower = -(1 << (out_width - 1))
                    if _int_to_float(lower - 1, in_width) == lower - 1:
                        compare_with(float(lower - 1))
                        assembler.relative(b"\x0f\x86", trap)
                    else:
                        compare_with(float(lower))
                        assembler.relative(b"\x0f\x82", trap)
                    compare_with(float(1 << (out_width - 1)))
                    assembler.relative(b"\x0f\x83", trap)
                    assembler.emit(_cvtt_float_to_int64(in_width))
                    mask_register(target.result_register, out_width)
                else:
                    assembler.emit(_immediate(target.result_register, 0))
                    assembler.emit(_mov_gpr_xmm(True, 1, target.result_register, in_width))
                    assembler.emit(_xmm_compare_registers(0, 1, in_width))
                    assembler.relative(b"\x0f\x82", trap)
                    compare_with(float(1 << out_width))
                    assembler.relative(b"\x0f\x83", trap)
                    if out_width < 64:
                        assembler.emit(_cvtt_float_to_int64(in_width))
                    else:
                        small = f"float-to-uint64-small-{block_index}-{node_index}"
                        converted = f"float-to-uint64-done-{block_index}-{node_index}"
                        compare_with(float(1 << 63))
                        assembler.relative(b"\x0f\x82", small)
                        assembler.emit(prefix + b"\x0f\x5c\xc1")  # subs xmm0, xmm1
                        assembler.emit(_cvtt_float_to_int64(in_width))
                        assembler.emit(b"\x48\x0f\xba\xf8\x3f")  # btc rax, 63
                        assembler.relative(b"\xe9", converted)
                        assembler.label(small)
                        assembler.emit(_cvtt_float_to_int64(in_width))
                        assembler.label(converted)
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
                end_float()
                assembler.relative(b"\xe9", done)
                assembler.label(trap)
                end_float()
                assembler.emit(b"\x0f\x0b")
                assembler.label(done)
            elif node.operation == Operation.FLOAT_CONVERT:
                source_width = decode_float_width(resolve(node.operand_types[0]))
                destination_width = decode_float_width(resolve(node.results[0]))
                begin_float()
                assembler.emit(_xmm_memory(True, 0, value_slot(node.operands[0]), source_width))
                conversion = _float_convert_xmm(source_width, destination_width)
                if conversion:
                    assembler.emit(conversion)
                assembler.emit(_xmm_memory(False, 0, value_slot(result_ref), destination_width))
                end_float()
            elif node.operation == Operation.INT_COMPARE:
                width = decode_bits_width(resolve(node.operand_types[0]))
                assembler.emit(_load(target.result_register, value_slot(node.operands[0]), 8 if width == 64 else 4))
                assembler.emit(_load(target.scratch_registers[0], value_slot(node.operands[1]), 8 if width == 64 else 4))
                if width < 32 and IntCompare(node.attributes[0]) in (IntCompare.SLT, IntCompare.SLE, IntCompare.SGT, IntCompare.SGE):
                    # Slots hold zero-extended values: move the narrow sign bit to bit 31 so the 32-bit compare sees it.
                    assembler.emit(_shl32(target.result_register, 32 - width) + _shl32(target.scratch_registers[0], 32 - width))
                assembler.emit(_cmp_registers(target.result_register, target.scratch_registers[0], width))
                assembler.emit(_setcc(IntCompare(node.attributes[0])))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.AGGREGATE_MAKE:
                layout = layouts[result_ref]
                destination = value_slot(result_ref)
                assembler.emit(_zero_bytes(RSP, destination, _slot_bytes(layout)))
                for operand, offset in zip(node.operands, layout.offsets):
                    assembler.emit(_copy_bytes(RSP, destination + offset, RSP, value_slot(operand), layouts[operand].size))
            elif node.operation == Operation.AGGREGATE_GET:
                offset = layouts[node.operands[0]].offsets[node.attributes[0]]
                destination = value_slot(result_ref)
                assembler.emit(_zero_bytes(RSP, destination, _slot_bytes(layouts[result_ref])))
                assembler.emit(_copy_bytes(RSP, destination, RSP, value_slot(node.operands[0]) + offset, layouts[result_ref].size))
            elif node.operation == Operation.SUM_MAKE:
                layout = layouts[result_ref]
                destination = value_slot(result_ref)
                assembler.emit(_zero_bytes(RSP, destination, _slot_bytes(layout)))
                assembler.emit(_immediate(target.result_register, node.attributes[0]))
                assembler.emit(_store_exact(target.result_register, RSP, destination, 4))
                assembler.emit(_copy_bytes(RSP, destination + layout.payload_offset, RSP, value_slot(node.operands[0]), layouts[node.operands[0]].size))
            elif node.operation == Operation.SUM_TAG:
                assembler.emit(_load_exact(target.result_register, RSP, value_slot(node.operands[0]), 4))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.SUM_GET:
                source = value_slot(node.operands[0])
                ok = f"sum-get-ok-{block_index}-{node_index}"
                assembler.emit(_load_exact(target.result_register, RSP, source, 4))
                assembler.emit(_cmp_imm32(target.result_register, node.attributes[0]))
                assembler.relative(b"\x0f\x84", ok)
                assembler.emit(b"\x0f\x0b")
                assembler.label(ok)
                destination = value_slot(result_ref)
                assembler.emit(_zero_bytes(RSP, destination, _slot_bytes(layouts[result_ref])))
                assembler.emit(_copy_bytes(RSP, destination, RSP, source + layouts[node.operands[0]].payload_offset, layouts[result_ref].size))
            elif node.operation == Operation.FUNCTION_ADDRESS:
                assembler.address(target.result_register, code_address_label(node, resolve))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation in (Operation.STACK_ALLOC, Operation.ADDRESS_OFFSET, Operation.POINTER_CAST) and result_ref in escaping_pointers:
                # A frame-resident pointer that flows into a call, edge, or
                # return is materialized once at its definition.
                assembler.emit(_lea(target.result_register, RSP, pointers[result_ref]))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif dynamic_pointers and node.operation == Operation.ADDRESS_OFFSET and result_ref not in pointers and result_ref not in heap_pointers:
                assembler.emit(_load(target.result_register, value_slot(node.operands[0])))
                assembler.emit(_lea(target.result_register, target.result_register, node.attributes[0]))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.CALL_FOREIGN and decode_foreign_function(node.entity).abi in (LINUX_X86_64_SYSCALL_ABI, SYSV_X86_64_C_ABI):
                if decode_foreign_function(node.entity).abi == SYSV_X86_64_C_ABI:
                    _emit_sysv_c_call(assembler, node, resolve, target, value_slot, graph_object)
                else:
                    assembler.emit(_linux_syscall(node, resolve, target, value_slot, graph_object))
                machine_results = tuple((index, cid) for index, cid in enumerate(node.results) if not _is_proof_type(resolve(cid)))
                if machine_results:
                    result_index, cid = machine_results[0]
                    slot = value_slot(ValueRef.node_result(block_index, node_index, result_index))
                    if _is_float_cid(resolve, cid):
                        assembler.emit(_xmm_memory(False, 0, slot, decode_float_width(resolve(cid))))
                    else:
                        mask_register(target.result_register, _value_width(resolve, cid) or 64)
                        assembler.emit(_store(target.result_register, slot))
            elif dynamic_pointers and node.operation in DYNAMIC_MEMORY_OPERATIONS and node.operands[0] not in pointers and node.operands[0] not in heap_pointers:
                _emit_dynamic_memory(assembler, node, target, value_slot, result_ref, block_index, node_index, pointer_extent=pointer_extent_from_graph(graph, node.operands[0], resolve) if node.operation in (Operation.CHECKED_LOAD_BITS_LE, Operation.CHECKED_STORE_BITS_LE) else 0)
            elif node.operation in (Operation.CHECKED_LOAD_BITS_LE, Operation.CHECKED_STORE_BITS_LE, Operation.LOAD_BITS_LE, Operation.STORE_BITS_LE) and node.attributes[0] not in (4, 8) and node.operands[0] in pointers:
                _emit_dynamic_memory(assembler, node, target, value_slot, result_ref, block_index, node_index, pointer_extent=pointer_extents[node.operands[0]], static_base=pointers[node.operands[0]])
            elif node.operation in (Operation.CALL_DIRECT, Operation.CALL_INDIRECT, Operation.CALL_FOREIGN):
                com_call = _win64_foreign_call(node, graph_object) if node.operation == Operation.CALL_FOREIGN else None
                operand_pairs = tuple(
                    (operand, cid, operand_index)
                    for operand_index, (operand, cid) in enumerate(zip(node.operands, node.operand_types))
                    if not _is_proof_type(resolve(cid))
                )
                if node.operation == Operation.CALL_INDIRECT:
                    function_operand = operand_pairs[0]
                    operand_pairs = operand_pairs[1:]
                # A direct callee gives borrowed views back in place (ADR-101, ADR-379): the result is the
                # passed pointer, wherever it falls among the results (issue #445).
                elided = borrowed_view_returns(node.operand_types, node.results, resolve) if node.operation == Operation.CALL_DIRECT else {}
                machine_results = tuple((index, cid) for index, cid in enumerate(node.results) if not _is_proof_type(resolve(cid)) and index not in elided)
                hidden = bool(machine_results) and _win64_by_reference(resolve, machine_results[0][1])
                if len(machine_results) > 1:
                    fail("XAX.NATIVE.ABI", graph_object.cid.hex(), "NATIVE-CALL-ARITY", ["Win64 stack arguments", 1], [len(operand_pairs) + hidden, len(machine_results)])
                for operand, cid, operand_index in operand_pairs:
                    if _win64_by_reference(resolve, cid):
                        assembler.emit(_copy_bytes(RSP, call_copies[(block_index, node_index, operand_index)], RSP, value_slot(operand), layouts[operand].size))
                if node.operation == Operation.CALL_INDIRECT:
                    assembler.emit(_load(target.scratch_registers[1], value_slot(function_operand[0])))
                if hidden:
                    assembler.emit(_lea(target.argument_registers[0], RSP, value_slot(ValueRef.node_result(block_index, node_index, machine_results[0][0]))))
                for position, (operand, cid, operand_index) in enumerate(operand_pairs, start=int(hidden)):
                    if position < len(target.argument_registers):
                        if _is_float_cid(resolve, cid):
                            assembler.emit(_xmm_memory(True, position, value_slot(operand), decode_float_width(resolve(cid))))
                        elif _win64_by_reference(resolve, cid):
                            assembler.emit(_lea(target.argument_registers[position], RSP, call_copies[(block_index, node_index, operand_index)]))
                        elif operand in pointers:
                            # Frame-resident storage is addressed only where it escapes.
                            assembler.emit(_lea(target.argument_registers[position], RSP, pointers[operand]))
                        else:
                            assembler.emit(_load(target.argument_registers[position], value_slot(operand)))
                        continue
                    outgoing = target.shadow_space + (position - len(target.argument_registers)) * 8
                    if _is_float_cid(resolve, cid):
                        assembler.emit(_xmm_memory(True, 4, value_slot(operand), decode_float_width(resolve(cid))))
                        assembler.emit(_xmm_memory(False, 4, outgoing, decode_float_width(resolve(cid))))
                    elif _win64_by_reference(resolve, cid):
                        assembler.emit(_lea(target.scratch_registers[0], RSP, call_copies[(block_index, node_index, operand_index)]))
                        assembler.emit(_store(target.scratch_registers[0], outgoing))
                    elif _is_aggregate_cid(resolve, cid):
                        layout = layouts[operand]
                        assembler.emit(_load_exact(target.scratch_registers[0], RSP, value_slot(operand), layout.size))
                        assembler.emit(_store_exact(target.scratch_registers[0], RSP, outgoing, layout.size))
                    else:
                        if operand in pointers:
                            assembler.emit(_lea(target.scratch_registers[0], RSP, pointers[operand]))
                        else:
                            assembler.emit(_load(target.scratch_registers[0], value_slot(operand)))
                        assembler.emit(_store(target.scratch_registers[0], outgoing))
                if node.operation == Operation.CALL_INDIRECT:
                    assembler.emit(_call_register(target.scratch_registers[1]))
                elif com_call is not None:
                    assembler.emit(com_call)
                elif node.operation == Operation.CALL_FOREIGN:
                    assembler.call_import(node.entity.cid)
                elif not _is_erased_proof_function(node.entity, resolve):
                    assembler.call(node.entity.cid)
                if machine_results and not hidden:
                    result_index, cid = machine_results[0]
                    slot = value_slot(ValueRef.node_result(block_index, node_index, result_index))
                    if _is_float_cid(resolve, cid):
                        assembler.emit(_xmm_memory(False, 0, slot, decode_float_width(resolve(cid))))
                    elif _is_aggregate_cid(resolve, cid):
                        # Bytes above the aggregate in RAX are unspecified by Win64.
                        assembler.emit(_zero_bytes(RSP, slot, 8, temp=target.scratch_registers[0]))
                        assembler.emit(_store_exact(target.result_register, RSP, slot, _layout(resolve, cid).size))
                    else:
                        assembler.emit(_store(target.result_register, slot))
                for result_index, operand_index in elided.items():
                    operand = node.operands[operand_index]
                    if operand in pointers:
                        assembler.emit(_lea(target.scratch_registers[0], RSP, pointers[operand]))
                    else:
                        assembler.emit(_load(target.scratch_registers[0], value_slot(operand)))
                    assembler.emit(_store(target.scratch_registers[0], value_slot(ValueRef.node_result(block_index, node_index, result_index))))
            elif node.operation == Operation.CHECKED_LOAD_BITS_LE:
                size, _alignment = node.attributes
                base = pointers.get(node.operands[0])
                extent = pointer_extents[node.operands[0]]
                maximum = extent - size
                if maximum < 0:
                    assembler.emit(b"\x0f\x0b")
                else:
                    index_register = target.scratch_registers[0]
                    assembler.emit(_load(index_register, value_slot(node.operands[1])))  # 8 bytes (OI-52 R2)
                    assembler.emit(_cmp_imm32(index_register, maximum))
                    ok = f"checked-load-{block_index}-{node_index}"
                    assembler.relative(b"\x0f\x86", ok)
                    assembler.emit(b"\x0f\x0b")
                    assembler.label(ok)
                    if base is None:
                        heap_base, offset = heap_base_register(node.operands[0])
                        assembler.emit(_base_index_load(target.result_register, heap_base, index_register, offset, size))
                    else:
                        assembler.emit(_indexed_load(target.result_register, index_register, base, size))
                    assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.CHECKED_STORE_BITS_LE:
                size, _alignment = node.attributes
                base = pointers.get(node.operands[0])
                extent = pointer_extents[node.operands[0]]
                maximum = extent - size
                if maximum < 0:
                    assembler.emit(b"\x0f\x0b")
                else:
                    index_register = target.scratch_registers[0]
                    assembler.emit(_load(index_register, value_slot(node.operands[1])))  # 8 bytes (OI-52 R2)
                    assembler.emit(_cmp_imm32(index_register, maximum))
                    ok = f"checked-store-{block_index}-{node_index}"
                    assembler.relative(b"\x0f\x86", ok)
                    assembler.emit(b"\x0f\x0b")
                    assembler.label(ok)
                    assembler.emit(_load(target.result_register, value_slot(node.operands[2])))
                    if base is None:
                        heap_base, offset = heap_base_register(node.operands[0])
                        assembler.emit(_base_index_store(target.result_register, heap_base, index_register, offset, size))
                    else:
                        assembler.emit(_indexed_store(target.result_register, index_register, base, size))
            elif node.operation == Operation.RAW_LOAD_BITS_LE:
                assembler.emit(_load(target.result_register, pointers[node.operands[0]], node.attributes[0]))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.STORE_BITS_LE and node.operands[0] in heap_pointers:
                assembler.emit(_load(target.result_register, value_slot(node.operands[1])))
                heap_base, offset = heap_base_register(node.operands[0])
                assembler.emit(_store_exact(target.result_register, heap_base, offset, node.attributes[0]))
            elif node.operation in (Operation.LOAD_BITS_LE, Operation.RAW_LOAD_BITS_LE) and node.operands[0] in heap_pointers:
                heap_base, offset = heap_base_register(node.operands[0])
                assembler.emit(_load_exact(target.result_register, heap_base, offset, node.attributes[0]))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.HEAP_VIEW:
                # The allocator result is nullable; the proven view's non-null
                # provenance is backed by an explicit trap, not an assumption.
                register = target.result_register
                assembler.emit(_load(register, value_slot(node.operands[0])))
                assembler.emit(_rex(True, register, register) + b"\x85" + bytes((0xC0 | ((register & 7) << 3) | (register & 7),)))
                nonnull = f"heap-view-nonnull-{block_index}-{node_index}"
                assembler.relative(b"\x0f\x85", nonnull)
                assembler.emit(b"\x0f\x0b")
                assembler.label(nonnull)
                assembler.emit(_store(register, value_slot(result_ref)))
            elif node.operation in (Operation.ADDRESS_OFFSET, Operation.POINTER_CAST) and result_ref in heap_pointers:
                # Heap addresses are values: materialize so calls, returns, and
                # block arguments see them; memory ops fold the offset instead.
                # ponytail: always materialized; skip unused ones once frames get a register allocator.
                heap_base, offset = heap_base_register(result_ref)
                assembler.emit(_lea(target.result_register, heap_base, offset))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.LINK_TARGET:
                pass  # proof only (ADR-101)
            elif node.operation in (Operation.LINK_MAKE, Operation.LINK_FOLLOW):
                fail("XAX.NATIVE.LINK", graph_object.cid.hex(), "NATIVE-LINK-REGISTER-PATH", "register-resident hosted function", "frame lowering")
            elif node.operation == Operation.POINTER_REBASE:
                # Frame lowering models heap pointers as base + static offset;
                # a dynamic rebase needs the register path (ADR-092).
                fail("XAX.NATIVE.REBASE", graph_object.cid.hex(), "NATIVE-REBASE-REGISTER-PATH", "register-resident Linux function", "frame lowering")
            elif node.operation == Operation.POINTER_ADDRESS:
                if _bits_width(resolve, node.results[0]) != target.pointer_bits:
                    fail("XAX.NATIVE.ADDRESS_WIDTH", graph_object.cid.hex(), "NATIVE-ADDRESS-POINTER-WIDTH", target.pointer_bits, _bits_width(resolve, node.results[0]))
                operand = node.operands[0]
                if operand in pointers:
                    assembler.emit(_lea(target.result_register, RSP, pointers[operand]))
                elif operand in heap_pointers:
                    heap_base, offset = heap_base_register(operand)
                    assembler.emit(_lea(target.result_register, heap_base, offset))
                else:
                    assembler.emit(_load(target.result_register, value_slot(operand)))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation in (Operation.ATOMIC_LOAD, Operation.ATOMIC_STORE, Operation.ATOMIC_RMW, Operation.ATOMIC_CMPXCHG) and node.operands[0] in heap_pointers:
                fail("XAX.NATIVE.POINTER", graph_object.cid.hex(), "NATIVE-ATOMIC-STACK-STORAGE", "stack storage", "heap view")
            elif node.operation == Operation.STORE_BITS_LE:
                assembler.emit(_load(target.result_register, value_slot(node.operands[1])))
                assembler.emit(_store(target.result_register, pointers[node.operands[0]], node.attributes[0]))
            elif node.operation == Operation.LOAD_BITS_LE:
                assembler.emit(_load(target.result_register, pointers[node.operands[0]], node.attributes[0]))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.ATOMIC_LOAD:
                width = _bits_width(resolve, node.results[0])
                size = width // 8
                assembler.emit(_load(target.result_register, pointers[node.operands[0]], size))
                if AtomicOrder(node.attributes[0]) == AtomicOrder.SEQ_CST:
                    assembler.emit(_fence(AtomicOrder.SEQ_CST))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.ATOMIC_STORE:
                width = _bits_width(resolve, node.operand_types[1])
                size = width // 8
                assembler.emit(_load(target.result_register, value_slot(node.operands[1])))
                if AtomicOrder(node.attributes[0]) == AtomicOrder.SEQ_CST:
                    assembler.emit(_atomic_memory_instruction(b"\x87", target.result_register, pointers[node.operands[0]], size))
                else:
                    assembler.emit(_store(target.result_register, pointers[node.operands[0]], size))
            elif node.operation == Operation.ATOMIC_RMW:
                width = _bits_width(resolve, node.results[0])
                size = width // 8
                assembler.emit(_load(target.result_register, value_slot(node.operands[1])))
                kind = AtomicRmwKind(node.attributes[0])
                opcode = b"\x87" if kind == AtomicRmwKind.EXCHANGE else b"\x0f\xc1"
                assembler.emit(_atomic_memory_instruction(opcode, target.result_register, pointers[node.operands[0]], size, locked=kind == AtomicRmwKind.ADD_WRAP))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation == Operation.ATOMIC_CMPXCHG:
                width = _bits_width(resolve, node.results[0])
                size = width // 8
                assembler.emit(_load(target.result_register, value_slot(node.operands[1])))
                assembler.emit(_load(target.scratch_registers[0], value_slot(node.operands[2])))
                assembler.emit(_atomic_memory_instruction(b"\x0f\xb1", target.scratch_registers[0], pointers[node.operands[0]], size, locked=True))
                assembler.emit(_store(target.result_register, value_slot(result_ref)))
                assembler.emit(b"\x0f\x94\xc0\x0f\xb6\xc0")
                assembler.emit(_store(target.result_register, value_slot(ValueRef.node_result(block_index, node_index, 1))))
            elif node.operation == Operation.ATOMIC_FENCE:
                assembler.emit(_fence(AtomicOrder(node.attributes[0])))
            elif node.operation == Operation.POINTER_CAST:
                if result_ref not in pointers:
                    assembler.emit(_load(target.result_register, value_slot(node.operands[0])))
                    assembler.emit(_store(target.result_register, value_slot(result_ref)))
            elif node.operation not in (Operation.STACK_ALLOC, Operation.ADDRESS_OFFSET, Operation.STACK_END, *RESOURCE_EFFECT_OPERATIONS):
                fail("XAX.NATIVE.UNSUPPORTED_OPERATION", graph_object.cid.hex(), "NATIVE-OP-LOWERED", list(target.supported_operations), node.operation)
            node_end = len(assembler.code)
            if node_end > node_start:
                node_ranges.append(ArtifactSemanticRange(function.cid, block_index, node_index, node_start, node_end))

        terminator = block.terminator
        if terminator.kind == TerminatorKind.RETURN:
            machine_values = tuple(
                (value, cid) for index, (value, cid) in enumerate(zip(terminator.values, return_types))
                if not _is_proof_type(resolve(cid)) and index not in own_elided
            )
            if machine_values:
                value, cid = machine_values[0]
                if _is_float_cid(resolve, cid):
                    assembler.emit(_xmm_memory(True, 0, value_slot(value), decode_float_width(resolve(cid))))
                elif hidden_return:
                    pointer_register = target.scratch_registers[0]
                    assembler.emit(_load(pointer_register, return_pointer_slot))
                    assembler.emit(_copy_bytes(pointer_register, 0, RSP, value_slot(value), layouts[value].size))
                    assembler.emit(_move_register(target.result_register, pointer_register, 64))
                else:
                    assembler.emit(_load(target.result_register, value_slot(value)))
            else:
                assembler.emit(b"\x31\xc0")
            if process_entry:
                assembler.emit(b"\x0f\x0b")  # a process entry must exit explicitly; returning traps
            else:
                assembler.emit(b"\x48\x81\xc4" + frame_size.to_bytes(4, "little") + b"\xc3")
        elif terminator.kind == TerminatorKind.BRANCH:
            target_block, arguments = terminator.edges[0]
            copy_edge(target_block, arguments)
            assembler.relative(b"\xe9", f"block-{target_block}")
        elif terminator.kind == TerminatorKind.CONDITIONAL_BRANCH:
            assembler.emit(_load(target.result_register, value_slot(terminator.values[0])))
            assembler.emit(b"\x48\x85\xc0")
            false_label = f"false-{block_index}"
            assembler.relative(b"\x0f\x84", false_label)
            true_target, true_arguments = terminator.edges[0]
            copy_edge(true_target, true_arguments)
            assembler.relative(b"\xe9", f"block-{true_target}")
            assembler.label(false_label)
            false_target, false_arguments = terminator.edges[1]
            copy_edge(false_target, false_arguments)
            assembler.relative(b"\xe9", f"block-{false_target}")
        else:
            reason, _target_data = decode_trap_payload(terminator.payload)
            assembler.emit(_immediate(target.result_register, reason))
            assembler.emit(b"\x0f\x0b")
    if target.identity == PE_HOSTED_IDENTITY:
        # ponytail: local store->load forwarding over the spill-every-value frame;
        # legacy load-image profiles keep their pinned bytes. Replace with a register allocator (U1.2b).
        removed = assembler.forward_stores()
        if removed:
            def shift(offset: int) -> int:
                return offset - sum(delta for position, delta in removed if position < offset)
            node_ranges = [
                ArtifactSemanticRange(item.function_cid, item.block_index, item.node_index, shift(item.start), shift(item.end))
                for item in node_ranges
            ]
    code, calls = assembler.finish()
    return code, calls, tuple(node_ranges)


def _compile_native_with_target(
    reader: StoreReader,
    function_cid: bytes,
    target_object: SemanticObject,
    realtime_profile: RealtimeProfile | None = None,
    atomic_policy: AtomicLegalizationPolicy = AtomicLegalizationPolicy(),
    process_entry: bool = False,
    extra_roots: tuple[bytes, ...] = (),
    closure: tuple[SemanticObject, ...] | None = None,
    verified: bool = False,
    views: dict | None = None,
    prefetches: dict | None = None,
    code: dict | None = None,
) -> NativeImage:
    """``closure``: the entry's function closure in image order when a caller's front end already decided it (S12a,
    ADR-268); ``verified``: ``verify_store`` already accepted ``reader`` in this call chain; ``views``: each function's
    lowering view by CID, when decided by the XAX general backend (S12b, ADR-269); ``prefetches``: the prefetch marks
    by CID where that backend also selected them on the view (S12c.1, ADR-270); ``code``: the register-resident code,
    fixups, and ranges by CID where that backend emitted them (S12d, ADR-272)."""
    if not verified:
        verify_store(reader)
    resolve = store_resolver(reader)
    entry = resolve(function_cid)
    if entry.kind != Kind.FUNCTION:
        fail("XAX.NATIVE.FUNCTION", function_cid.hex(), "NATIVE-ENTRY-FUNCTION", Kind.FUNCTION.name, entry.kind.name)
    description = decode_native_target(target_object)
    functions = closure if closure is not None else _function_closure(entry, resolve, description)
    # DLL exports (ADR-259): further roots, appended in the caller's order after the entry's closure.
    for root in extra_roots:
        if resolve(root).kind != Kind.FUNCTION:
            fail("XAX.NATIVE.FUNCTION", root.hex(), "NATIVE-ENTRY-FUNCTION", Kind.FUNCTION.name, resolve(root).kind.name)
        functions = (*functions, *(item for item in _function_closure(resolve(root), resolve, description) if item.cid not in {f.cid for f in functions}))
    fragments: dict[bytes, tuple[bytes, tuple[tuple[int, bytes], ...], tuple[ArtifactSemanticRange, ...]]] = {
        function.cid: (code or {}).get(function.cid) if isinstance((code or {}).get(function.cid), tuple) else _compile_function(
            function, resolve, description, atomic_policy, process_entry and function.cid == entry.cid,
            (views or {}).get(function.cid), (prefetches or {}).get(function.cid))
        for function in functions
    }
    if realtime_profile is not None:
        validate_realtime_profile(analyze_realtime(reader, function_cid, target_object), realtime_profile)
    offsets: dict[bytes, int] = {}
    image = bytearray()
    semantic_ranges: list[ArtifactSemanticRange] = []
    for function in functions:
        while len(image) % 16:
            image.append(0x90)
        base = len(image)
        offsets[function.cid] = base
        fragment = fragments[function.cid][0]
        image.extend(fragment)
        semantic_ranges.append(ArtifactSemanticRange(function.cid, None, None, base, base + len(fragment)))
        semantic_ranges.extend(
            ArtifactSemanticRange(item.function_cid, item.block_index, item.node_index, base + item.start, base + item.end)
            for item in fragments[function.cid][2]
        )
    # Compiler-generated foreign entry adapters follow the functions (ADR-102).
    adapter_calls: list[tuple[int, bytes]] = []
    labels = {callee for fragment in fragments.values() for _position, callee in fragment[1] if len(callee) == len(_SYSV_ENTRY_LABEL) + len(entry.cid)}
    for label in sorted(labels):
        while len(image) % 16:
            image.append(0x90)
        code, call = _sysv_entry_adapter(resolve(label[len(_SYSV_ENTRY_LABEL):]), resolve, description)
        offsets[label] = len(image)
        adapter_calls.append((len(image) + call, label[len(_SYSV_ENTRY_LABEL):]))
        image.extend(code)
    for position, callee in adapter_calls:
        image[position : position + 4] = (offsets[callee] - (position + 4)).to_bytes(4, "little", signed=True)
    imports: list[tuple[int, bytes, bytes]] = []
    for function in functions:
        base = offsets[function.cid]
        for local_position, callee in fragments[function.cid][1]:
            position = base + local_position
            if callee not in offsets:
                declaration = decode_foreign_function(resolve(callee))
                if declaration.abi == XAX_HOST_ABI:
                    imports.append((position, *host_win64_import(declaration.name)))
                    continue
                imports.append((position, declaration.library, declaration.name))
                continue
            displacement = offsets[callee] - (position + 4)
            image[position : position + 4] = displacement.to_bytes(4, "little", signed=True)
    _, parameter_types, return_types = _decode_function_interface(entry, resolve)
    return NativeImage(
        bytes(image),
        offsets[entry.cid],
        tuple(_value_width(resolve, cid) or 64 for cid in parameter_types if not _is_proof_type(resolve(cid))),
        tuple(_value_width(resolve, cid) or 64 for cid in return_types if not _is_proof_type(resolve(cid))),
        target_object.cid,
        tuple((function.cid, offsets[function.cid]) for function in functions),
        tuple(semantic_ranges),
        tuple(_abi_kind(resolve, cid) for cid in parameter_types if not _is_proof_type(resolve(cid))),
        tuple(_abi_kind(resolve, cid) for cid in return_types if not _is_proof_type(resolve(cid))),
        tuple(imports),
    )


def compile_native(
    reader: StoreReader,
    function_cid: bytes,
    target_cid: bytes,
    realtime_profile: RealtimeProfile | None = None,
    atomic_policy: AtomicLegalizationPolicy = AtomicLegalizationPolicy(),
    *,
    process_entry: bool = False,
    closure: tuple[SemanticObject, ...] | None = None,
    verified: bool = False,
    views: dict | None = None,
    prefetches: dict | None = None,
    code: dict | None = None,
) -> NativeImage:
    resolve = store_resolver(reader)
    return _compile_native_with_target(reader, function_cid, resolve(target_cid), realtime_profile, atomic_policy, process_entry,
                                       closure=closure, verified=verified, views=views, prefetches=prefetches, code=code)


def compile_native_bound_target(
    reader: StoreReader,
    function_cid: bytes,
    target_object: SemanticObject,
    realtime_profile: RealtimeProfile | None = None,
    atomic_policy: AtomicLegalizationPolicy = AtomicLegalizationPolicy(),
    extra_roots: tuple[bytes, ...] = (),
) -> NativeImage:
    """Compile against an explicitly bound target package that need not be stored under the program root."""
    return _compile_native_with_target(reader, function_cid, target_object, realtime_profile, atomic_policy, extra_roots=extra_roots)


def _ctype(kind: str):
    if kind == "f32":
        return ctypes.c_float
    if kind == "f64":
        return ctypes.c_double
    if kind.startswith("a"):
        # Win64 classifies aggregates purely by size, so a byte-array struct
        # of the same size exercises exactly the ABI the compiler targets.
        return type(f"XaxAggregate{kind[1:]}", (ctypes.Structure,), {"_fields_": [("bytes", ctypes.c_ubyte * int(kind[1:]))]})
    return ctypes.c_uint64


# Test-harness thunk (never part of an artifact): a SysV-callable
# ``u64 thunk(fn, const u64 *slots, u64 count, u64 *xmm0_out)`` that makes one
# Win64 call.  Slots 0..3 go to RCX/RDX/R8/R9 *and* XMM0..3 (Win64 assigns
# argument registers by position, so loading both is exact); slots 4.. go to
# the stack above the 32-byte shadow area.  ``count`` is at least 4.
_SYSV_TO_WIN64_THUNK = bytes.fromhex(
    "554889e553415441554156"            # push rbp; mov rbp,rsp; push rbx,r12,r13,r14
    "4889fb4989f44989d54989ce"          # rbx=fn r12=slots r13=count r14=out
    "4c89e84883e804730231c0"            # rax = max(count-4, 0)
    "488d04c52f0000004883e0f04829c4"    # rsp -= align16(32 + 8*rax)
    "b904000000"                        # rcx = 4
    "4c39e9730d498b04cc488904cc48ffc1ebee"  # copy slots[4..count) to [rsp+8*i]
    "498b0c24498b5424084d8b4424104d8b4c2418"  # rcx,rdx,r8,r9 = slots[0..3]
    "66480f6ec166480f6eca66490f6ed066490f6ed9"  # xmm0..3 = slots[0..3]
    "ffd3"                              # call fn
    "66410fd606"                        # [r14] = xmm0
    "488d65e0415e415d415c5b5dc3"        # restore and return rax
)


def _run_native_win64_on_sysv(image: NativeImage, arguments: Sequence[object], parameter_kinds, return_kinds) -> tuple[object, ...]:
    """Linux x86-64 harness: map the raw Win64 image and call it through the thunk.

    Aggregates follow the Win64 size rule the compiler targets: 1/2/4/8-byte
    values travel in an integer slot, others by pointer to a 16-byte-aligned
    copy; a larger aggregate result is written through a hidden pointer in
    the first slot.
    """
    import mmap

    code = _SYSV_TO_WIN64_THUNK + bytes(-len(_SYSV_TO_WIN64_THUNK) % 16) + image.code
    mapping = mmap.mmap(-1, len(code), prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    keep: list[object] = []

    def by_reference(data: bytes) -> int:
        buffer = (ctypes.c_ubyte * (len(data) + 16))()
        keep.append(buffer)
        address = (ctypes.addressof(buffer) + 15) & ~15
        ctypes.memmove(address, data, len(data))
        return address

    try:
        mapping.write(code)
        base = ctypes.addressof(ctypes.c_char.from_buffer(mapping))
        slots: list[int] = []
        result_buffer = None
        if return_kinds and return_kinds[0].startswith("a") and int(return_kinds[0][1:]) not in (1, 2, 4, 8):
            result_buffer = by_reference(bytes(int(return_kinds[0][1:])))
            slots.append(result_buffer)
        for argument, kind in zip(arguments, parameter_kinds):
            if kind == "f32":
                slots.append(int.from_bytes(struct.pack("<f", argument), "little"))
            elif kind == "f64":
                slots.append(int.from_bytes(struct.pack("<d", argument), "little"))
            elif kind.startswith("a"):
                data = bytes(argument)
                slots.append(int.from_bytes(data, "little") if len(data) in (1, 2, 4, 8) else by_reference(data))
            else:
                slots.append(int(argument))
        slots.extend([0] * (4 - len(slots)))
        slot_array = (ctypes.c_uint64 * len(slots))(*slots)
        xmm0 = ctypes.c_uint64()
        thunk = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64, ctypes.c_void_p)(base)
        offset = len(code) - len(image.code)
        result = thunk(base + offset + image.entry_offset, ctypes.addressof(slot_array), len(slots), ctypes.addressof(xmm0))
        del thunk
        if not return_kinds:
            return ()
        kind = return_kinds[0]
        if kind.startswith("a"):
            size = int(kind[1:])
            if result_buffer is not None:
                return (ctypes.string_at(result_buffer, size),)
            return (result.to_bytes(8, "little")[:size],)
        if kind == "f32":
            return (struct.unpack("<f", (xmm0.value & 0xFFFFFFFF).to_bytes(4, "little"))[0],)
        if kind == "f64":
            return (struct.unpack("<d", xmm0.value.to_bytes(8, "little"))[0],)
        return (result & ((1 << image.return_widths[0]) - 1),)
    finally:
        keep.clear()
        mapping.close()


def run_native(image: NativeImage, arguments: Sequence[object]) -> tuple[object, ...]:
    """Call the entry through libffi.  Floats are Python floats; aggregates are layout bytes.

    On Linux x86-64 the same Win64-convention image runs through a harness
    thunk (``_SYSV_TO_WIN64_THUNK``); the image bytes are identical.
    """
    machine = platform.machine().lower() in ("amd64", "x86_64")
    linux_host = sys.platform.startswith("linux") and machine
    if not linux_host and (sys.platform != "win32" or not machine):
        fail("XAX.NATIVE.HOST", "host", "NATIVE-HOST-X86-64", "Windows or Linux x86-64", [sys.platform, platform.machine()])
    if image.imports:
        fail("XAX.NATIVE.IMPORTS", "entry", "NATIVE-RAW-IMAGE-NO-IMPORTS", "import-free raw image", len(image.imports))
    if len(arguments) != len(image.parameter_widths):
        fail("XAX.NATIVE.ARGUMENT_COUNT", "entry", "NATIVE-ARGUMENT-COUNT", len(image.parameter_widths), len(arguments))
    parameter_kinds = image.parameter_kinds or tuple(f"u{width}" for width in image.parameter_widths)
    return_kinds = image.return_kinds or tuple(f"u{width}" for width in image.return_widths)
    for argument, width, kind in zip(arguments, image.parameter_widths, parameter_kinds):
        if kind.startswith("u") and (argument < 0 or argument >= 1 << width):
            fail("XAX.NATIVE.ARGUMENT_RANGE", "entry", "NATIVE-ARGUMENT-RANGE", f"bits<{width}>", argument)

    if linux_host:
        return _run_native_win64_on_sysv(image, arguments, parameter_kinds, return_kinds)

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.VirtualAlloc.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32)
    kernel32.VirtualAlloc.restype = ctypes.c_void_p
    kernel32.VirtualProtect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32))
    kernel32.VirtualProtect.restype = ctypes.c_int
    kernel32.VirtualFree.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32)
    kernel32.VirtualFree.restype = ctypes.c_int
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.FlushInstructionCache.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t)
    kernel32.FlushInstructionCache.restype = ctypes.c_int
    address = kernel32.VirtualAlloc(None, len(image.code), 0x3000, 0x04)
    if not address:
        raise OSError(ctypes.get_last_error(), "VirtualAlloc")
    try:
        ctypes.memmove(address, image.code, len(image.code))
        old_protection = ctypes.c_uint32()
        if not kernel32.VirtualProtect(address, len(image.code), 0x20, ctypes.byref(old_protection)):
            raise OSError(ctypes.get_last_error(), "VirtualProtect")
        kernel32.FlushInstructionCache(kernel32.GetCurrentProcess(), address, len(image.code))
        argument_types = [_ctype(kind) for kind in parameter_kinds]
        values = [
            argument_type.from_buffer_copy(bytes(argument)) if kind.startswith("a") else argument
            for argument, argument_type, kind in zip(arguments, argument_types, parameter_kinds)
        ]
        restype = _ctype(return_kinds[0]) if return_kinds else ctypes.c_uint64
        prototype = ctypes.CFUNCTYPE(restype, *argument_types)
        result = prototype(address + image.entry_offset)(*values)
        if not return_kinds:
            return ()
        if return_kinds[0].startswith("a"):
            return (bytes(result),)
        if return_kinds[0].startswith("f"):
            return (float(result),)
        return (result & ((1 << image.return_widths[0]) - 1),)
    finally:
        kernel32.VirtualFree(address, 0, 0x8000)


def run_native_isolated(image: NativeImage, arguments: Sequence[object]) -> tuple[object, ...]:
    payload = {
        "code": image.code.hex(),
        "entry": image.entry_offset,
        "parameter_widths": list(image.parameter_widths),
        "return_widths": list(image.return_widths),
        "parameter_kinds": list(image.parameter_kinds),
        "return_kinds": list(image.return_kinds),
        "arguments": [{"hex": bytes(item).hex()} if isinstance(item, (bytes, bytearray)) else item for item in arguments],
    }
    command = [sys.executable, "-m", "xax_x86_64", "--json", json.dumps(payload)]
    # W4 (ADR-363): the child imports what this process imports (src/ and reference/), however the path was set
    environment = {**os.environ, "PYTHONPATH": os.pathsep.join(item for item in sys.path if item)}
    completed = subprocess.run(command, check=False, capture_output=True, text=True, env=environment)
    if completed.returncode:
        raise RuntimeError(completed.stderr.strip() or f"native child exited {completed.returncode}")
    return tuple(bytes.fromhex(item["hex"]) if isinstance(item, dict) else item for item in json.loads(completed.stdout))


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 2 or arguments[0] != "--json":
        return 2
    payload = json.loads(arguments[1])
    image = NativeImage(
        bytes.fromhex(payload["code"]), payload["entry"], tuple(payload["parameter_widths"]), tuple(payload["return_widths"]),
        bytes(32), (), (), tuple(payload["parameter_kinds"]), tuple(payload["return_kinds"]),
    )
    values = tuple(bytes.fromhex(item["hex"]) if isinstance(item, dict) else item for item in payload["arguments"])
    results = run_native(image, values)
    print(json.dumps([{"hex": item.hex()} if isinstance(item, bytes) else item for item in results]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
