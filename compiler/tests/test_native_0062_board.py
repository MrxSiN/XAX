"""ADR-552: the native compiler builds board images (format 8, ADR-128) and lowers board target operations.

A board package's device addresses are data that the program supplies, so the build refuses a package with an operation
that could touch memory the image uses (``BOARD-DEVICE-MEMORY``).

Each image is compared byte for byte with the reference writer's (ADR-128) where both can build it: the reference writer
requires an interrupt handler and the native build takes none yet, so the reference's IRQ slot is replaced by the fault
branch that the native table holds, and it knows the operation classes 1 to 7 only.  With ``qemu-system-aarch64`` on
``PATH`` the images also run (emulation, not device evidence); ``XAX_BOARD_IMAGES`` names a directory that receives them.
The compiler under test is ``$XAXC``, else the pinned Linux seed; a seed before release 0062 has none of this."""

from __future__ import annotations

import os
import platform
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_board as R
from xax_build import build_profile, build_request, package
from xax_compiler import (
    AtomicScope, EffectDomain, Kind, Operation, SemanticObject, TargetValueConstraint, TargetValueConstraintKind,
    aarch64_baremetal_atomic_target, aarch64_baremetal_general_target, aarch64_baremetal_target,
    IntCompare, aarch64_linux_exec_target, bits_type, foreign_function_symbol, object_with_refs, resource_type, uleb,
    decode_native_target, heap_view_type, ResourceFlags, riscv64_baremetal_target, riscv64_views_target, AAPCS64_LINUX_C_ABI, AAPCS64_STATIC_C_ABI, AARCH64_GENERAL_OPERATIONS, ANDROID_AAPCS64_C_ABI,
    LINUX_AARCH64_SYSCALL_ABI, StoreReader,
)
from xax_selfhost_diagnostics import decode_record
from xax_structured import B32, B64, Proc

BOOTSTRAP = Path(__file__).resolve().parents[1] / "bootstrap"
DEVICE = R.DEVICE
B8 = bits_type(8)
_EFFECT = TargetValueConstraint(TargetValueConstraintKind.EFFECT, EffectDomain.DEVICE, 1)
_W = TargetValueConstraint(TargetValueConstraintKind.BITS, 32)
UART = R.UART_DATA
PL031, PL061 = 0x09010000, 0x09030000
LOAD, STACK_TOP = R.LOAD_ADDRESS, R.STACK_TOP  # the image, its stack: nothing a device operation may address
# The device windows an access may lie in (first byte, size).
WINDOWS = {"gicd": (0x08000000, 0x10000), "gicc": (0x08010000, 0x10000), "uart": (0x09000000, 0x1000),
           "rtc": (PL031, 0x1000), "gpio": (PL061, 0x1000)}
# operation class -> (access width, operands, results)
ACCESS = {R.MMIO_STORE8: (1, (TargetValueConstraint(TargetValueConstraintKind.BITS, 8),), ()),
          R.MMIO_STORE32: (4, (_W,), ()), R.MMIO_LOAD32: (4, (), (_W,)), 8: (4, (), ()), 9: (4, (), ())}


def contract(operation, lowering, encoding, operands=(), results=()):
    return R._contract(operation, lowering, encoding, (*operands, _EFFECT), (*results, _EFFECT))


def board(extra=(), *, handlers=0, identity=R.IDENTITY):
    """The reference board package with ``extra`` operation contracts and ``handlers`` handler contracts (0 to 2)."""
    saved = R.CONTRACTS, R.IDENTITY
    R.CONTRACTS, R.IDENTITY = (*saved[0], *extra), identity
    try:
        body = R.qemu_virt_board().body
    finally:
        R.CONTRACTS, R.IDENTITY = saved
    h = R.IRQ_HANDLER
    record = b"".join(uleb(v) for v in (h.event_kind, h.entry_abi, h.privilege, h.priority, h.nesting_policy,
                                          h.reentrancy_policy, h.saved_machine_state, len(h.allowed_effect_domains),
                                          *h.allowed_effect_domains, h.stack_bound, h.return_contract))
    assert body.count(uleb(1) + record) == 1
    second = uleb(h.event_kind + 1) + record[len(uleb(h.event_kind)):]
    body = body.replace(uleb(1) + record, uleb(handlers) + b"".join((record, second)[:handlers]))
    return SemanticObject.create(Kind.TARGET, body)


class Reset:
    """A reset function ``fn(device, extra...)`` of one block chain that uses the operations of ``package``."""

    def __init__(self, target, extra=()):
        self.target, self.proc = target, Proc((("dev", DEVICE), *extra))
        self.extra = [name for name, _ in extra]
        self.types = [kind for _, kind in extra]

    def op(self, operation, *operands, result=None, on=None):
        results = (() if result is None else (result,)) + (DEVICE,)
        values = self.proc.op(Operation.TARGET_OP, (*operands, self.proc["dev"]), results, entity=on or self.target,
                              attributes=(operation, int(AtomicScope.SYSTEM), 0, 0))
        self.proc["dev"] = values[-1]
        return None if result is None else values[0]

    def put(self, value):
        self.op(R.UART_PUT, value if not isinstance(value, int) else self.proc.const(value, B8))

    def done(self, *, off=True):
        if off:
            self.op(R.POWER_OFF)
        self.proc.ret(self.proc["dev"], *(self.proc[name] for name in self.extra))
        return self.proc.function((DEVICE, *self.types))


def program(reset, objects, target, members=()):
    """The request store of the program whose entry is ``reset``, built for ``target``; ``members`` are further module
    members that no code uses."""
    module = object_with_refs(Kind.MODULE, (reset, *members))
    app = package(b"board", (module,), build_entries=((b"image", reset),))
    request = build_request(app, b"image", target, build_profile())
    everything = (*objects, *members, reset, module, app, target, build_profile(), request)
    by_cid = {item.cid: item for item in everything}
    reached, pending = {}, [request.cid]
    while pending:
        cid = pending.pop()
        if cid not in reached:
            reached[cid] = by_cid[cid]
            pending.extend(by_cid[cid].references)
    return StoreReader.from_objects(request.cid, reached.values())


def reference_reader(reset, objects, target):
    module = object_with_refs(Kind.MODULE, (reset, target))
    root = object_with_refs(Kind.PROGRAM_ROOT, (module,))
    by_cid = {item.cid: item for item in (*objects, reset, target, module, root)}
    reached, pending = {}, [root.cid]
    while pending:
        cid = pending.pop()
        if cid not in reached:
            reached[cid] = by_cid[cid]
            pending.extend(by_cid[cid].references)
    return StoreReader.from_objects(root.cid, reached.values())


def reference_image(reader, reset, target):
    """The reference writer's image, its IRQ slot (vector 5) replaced by the branch to the fault stub."""
    saved = R.validate_handler_entry
    R.validate_handler_entry = lambda *_: None
    try:
        data = bytearray(R.compile_board_image(reader, reset.cid, reset.cid, target.cid).data)
    finally:
        R.validate_handler_entry = saved
    vectors, slot = 128 + 2048, 128 + 2048 + 5 * 128
    fault = vectors + (struct.unpack_from("<I", data, vectors)[0] & 0x3FFFFFF) * 4
    fault = fault if fault < len(data) else fault - 0x10000000
    data[slot:slot + 128] = bytes(128)
    struct.pack_into("<I", data, slot, 0x14000000 | ((fault - slot) // 4 & 0x3FFFFFF))
    return bytes(data)


def call_helper(r, package, operation):
    """Call a function ``fn(device) -> (device)`` of one operation of ``package``."""
    helper = Proc((("dev", DEVICE),))
    helper["dev"] = helper.op(Operation.TARGET_OP, (helper["dev"],), (DEVICE,), entity=package,
                              attributes=(operation, int(AtomicScope.SYSTEM), 0, 0))[-1]
    helper.ret(helper["dev"])
    r.proc["dev"] = r.proc.op(Operation.CALL_DIRECT, (r.proc["dev"],), (DEVICE,), entity=helper.function((DEVICE,)))[-1]
    r.proc.graph.objects.update(helper.graph.objects)


def uart_reset(target):
    """Prints ``xax``; loads the PL031 data register, divides, keeps values live across the operations."""
    r = Reset(target)
    for byte in b"xax\n":
        r.put(byte)
    return r


def accepted():
    """name -> (target, reset, objects, output under QEMU, comparable with the reference)."""
    out = {}

    def add(name, target, build, output, compare=True, off=True):
        r = Reset(target)
        build(r)
        reset = r.done(off=off)
        out[name] = (target, reset, (*r.proc.graph.objects.values(), DEVICE, B8, B32, B64), output, compare)

    def text(r):
        for byte in b"xax\n":
            r.put(byte)

    add("uart", board(), text, b"xax\n")
    add("return", board(), lambda r: r.put(0x52), b"R!", off=False)

    def every_class(r):  # MMIO load/store, system register read/write, instruction
        flag = r.proc.const(1)
        r.op(R.GICD_CTLR, flag)
        r.op(R.GICC_IAR, result=B32)
        frequency = r.op(R.CNTFRQ, result=B64)
        r.op(R.CNTV_TVAL, r.proc.bin(Operation.UDIV, frequency, 100, B64))
        r.op(R.CNTV_CTL, r.proc.const(0, B64))
        r.op(R.IRQ_MASK)
        r.put(0x6F)

    add("classes", board(), every_class, b"o")

    def live(r):  # values that stay live in registers across operations
        values = [r.proc.const(0x30 + k, B8) for k in range(12)]
        for value in values:
            r.put(value)
        for value in values:
            r.put(value)

    add("live", board(), live, b"0123456789:;" * 2)
    byte_contract = contract(20, R.MMIO_STORE8, UART + 1, (TargetValueConstraint(TargetValueConstraintKind.BITS, 8),))

    def odd(r):  # boundary: a one-byte access has no alignment
        r.op(20, r.proc.const(0, B8))
        r.put(0x62)

    # QEMU's PL011 takes a byte at offset 1 as a write of its data register, so the zero byte is printed too
    add("byte-odd-address", board((byte_contract,)), odd, b"\x00b")
    device = board((
        contract(21, 3, PL061 + 0x400, results=(_W,)),  # load32 GPIO direction
        contract(22, 8, PL061 + 0x400),  # store zero
        contract(23, 9, PL061 + 0x400),  # store ones
    ))

    def zero_ones(r):
        def show():
            value = r.op(21, result=B32)
            r.put(r.proc.op1(Operation.INT_TRUNCATE, (r.proc.bin(Operation.BIT_AND, value, 15, B32),), B8))

        r.op(23)
        show()
        r.op(22)
        show()

    add("zero-ones", device, zero_ones, b"\x0f\x00", compare=False)
    # boundary: the last bytes of a window
    edges = board((contract(24, R.MMIO_STORE8, UART + 0xFFF, ACCESS[R.MMIO_STORE8][1]),
                   contract(25, R.MMIO_LOAD32, UART + 0xFFC, results=(_W,))))

    def last(r):
        r.op(24, r.proc.const(0, B8))
        r.op(25, result=B32)
        r.put(0x65)

    add("window-last-byte", edges, last, b"e", compare=False)
    # boundary: the first and the last access of every window, for every class that reads or writes memory
    every = []
    for base, size in WINDOWS.values():
        for lowering, (width, operands, results) in ACCESS.items():
            for address in (base, base + size - width):
                every.append(contract(100 + len(every), lowering, address, operands, results))
    # and the first and the last system register a read may name
    for encoding in (0, 0x7FFF):
        every.append(contract(100 + len(every), R.SYSREG_READ, encoding,
                              results=(TargetValueConstraint(TargetValueConstraintKind.BITS, 64),)))
    add("window-edges", board(tuple(every)), lambda r: r.put(0x77), b"w", compare=False)

    def in_helper(r):  # an operation of a called function is lowered as one of the entry
        call_helper(r, board(), R.IRQ_MASK)
        r.put(0x7A)

    add("helper", board(), in_helper, b"z", compare=False)

    def ordered(r):  # operations in a loop and under a branch run in the program's order
        def body(p):
            r.put(p.op1(Operation.INT_TRUNCATE, (p.bin(Operation.BIT_OR, p["i"], 0x30),), B8))
            p.if_(p.cmp(IntCompare.EQ, p.bin(Operation.BIT_AND, p["i"], 1), 1), lambda p: r.put(0x2B), lambda p: r.put(0x2D))
            p["i"] = p.bin(Operation.ADD_WRAP, p["i"], 1)

        r.proc.let("i", B32, r.proc.const(0))
        r.proc.while_(lambda p: p.cmp(IntCompare.ULT, p["i"], 5), body)

    add("loop-and-branch", board(), ordered, b"0-1+2-3+4-", compare=False)
    return out


FOREIGN = (("android", "AARCH64-FOREIGN-ABI", ANDROID_AAPCS64_C_ABI), ("static-c", "AARCH64-FOREIGN-ABI", AAPCS64_STATIC_C_ABI),
           ("linux-c", "AARCH64-FOREIGN-ABI", AAPCS64_LINUX_C_ABI), ("syscall", None, LINUX_AARCH64_SYSCALL_ABI))
DECLINED = "declined"  # the compiler declines: exit 2, no record and no image


def rejected():
    """name -> (target, reset, objects, the rule, module members that no code uses)."""
    out = {}

    def add(name, rule, target, build=lambda r: r.put(65), extra=(), types=(), returns=None, members=()):
        r = Reset(target, extra)
        build(r)
        reset = r.done() if returns is None else returns(r)
        out[name] = (target, reset, (*r.proc.graph.objects.values(), DEVICE, B8, B32, B64, *types), rule, members)

    plain, other = board(), board((contract(30, R.INSTRUCTION, R.WFI),))
    add("other-board-operation", "AARCH64-TARGET-OP-PACKAGE", plain,
        lambda r: r.op(R.WAIT_FOR_INTERRUPT, on=other), types=(other,))
    add("other-identity", "BOARD-TARGET", board(identity=b"aarch64-qemu-virt-v9"))
    for n in (1, 2):
        add(f"handlers-{n}", "BOARD-HANDLER-UNSUPPORTED", board(handlers=n))
    for name, lowering in (("store32", R.MMIO_STORE32), ("load32", R.MMIO_LOAD32), ("zero", 8), ("ones", 9)):
        _, operand, results = ACCESS[lowering]

        def use(r, operand=operand, results=results):
            r.op(31, *([r.proc.const(1)] if operand else []), result=B32 if results else None)

        for offset in (1, 2, 3):
            add(f"misaligned-{name}-{offset}", "BOARD-MMIO-ALIGNMENT",
                board((contract(31, lowering, PL061 + 4 + offset, operand, results),)), use)
    general = aarch64_baremetal_general_target()
    at = 1 + general.body[0] + 3  # the image format: 8 is the board's ELF file, which only a board package (profile 5) has
    assert general.body[at] == 1
    add("format-8-without-a-board", "TARGET-AARCH64-BOARD-PROFILE",
        SemanticObject.create(Kind.TARGET, general.body[:at] + uleb(8) + general.body[at + 1:]), lambda r: None,
        returns=lambda r: r.done(off=False))
    body = board().body
    form = 1 + body[0] + 3
    assert body[form] == 8
    add("board-profile-without-format-8", "TARGET-AARCH64-BOARD-PROFILE",
        SemanticObject.create(Kind.TARGET, body[:form] + uleb(1) + body[form + 1:]), lambda r: None,
        returns=lambda r: r.done(off=False))
    add("other-board-operation-in-a-helper", "AARCH64-TARGET-OP-PACKAGE", plain,
        lambda r: call_helper(r, other, 30), types=(other,))
    add("unknown-class", "BOARD-OPERATION-LOWERING", board((contract(32, 11, 0),)), lambda r: r.op(32))
    for lowering in (0, 10, 11, 12, 255, 1 << 31, (1 << 32) - 1, 1 << 32):
        add(f"class-{lowering}", "BOARD-OPERATION-LOWERING", board((contract(32, lowering, UART),)))
    add("pointer-to-device", "BOARD-OPERATION-LOWERING", board((contract(32, 10, 0x09020010),)))
    address_of = TargetValueConstraint(TargetValueConstraintKind.POINTER, 0, 0)
    held = TargetValueConstraint(TargetValueConstraintKind.RESOURCE, 900, 1)
    for name, operands in (("pointer", (address_of,)), ("pointer-with-state", (held, address_of))):
        add(f"device-{name}", "BOARD-OPERATION-LOWERING", board((contract(32, 10, UART, operands, operands[:-1]),)))

    def refused(name, lowering, encoding, operands=(), results=(), rule="BOARD-DEVICE-MEMORY"):
        """A package that only lists the operation is refused; the program does not use it."""
        add(name, rule, board((contract(33, lowering, encoding, operands, results),)))

    # the machine values of a class are fixed bits widths: no operation yields or takes a pointer
    narrow, wide = (TargetValueConstraint(TargetValueConstraintKind.BITS, w) for w in (8, 64))
    pointers = [TargetValueConstraint(kind, 0, 0) for kind in (TargetValueConstraintKind.POINTER, TargetValueConstraintKind.FUNCTION_POINTER)]
    shapes = [("load32-result-narrow", R.MMIO_LOAD32, UART, (), (narrow,)),
              ("load32-result-wide", R.MMIO_LOAD32, UART, (), (wide,)),
              ("load32-two-results", R.MMIO_LOAD32, UART, (), (_W, _W)),
              ("load32-operand", R.MMIO_LOAD32, UART, (_W,), (_W,)),
              ("store32-wide", R.MMIO_STORE32, UART, (wide,), ()),
              ("store32-none", R.MMIO_STORE32, UART, (), ()),
              ("store8-wide", R.MMIO_STORE8, UART, (_W,), ()),
              ("sysreg-read-narrow", R.SYSREG_READ, 0x5F00, (), (_W,)),
              ("sysreg-write-narrow", R.SYSREG_WRITE, 0x5F18, (_W,), ()),
              ("instruction-result", R.INSTRUCTION, R.WFI, (), (wide,)),
              ("psci-operand", R.PSCI_OFF, R.PSCI_SYSTEM_OFF, (wide,), ()),
              ("zero-operand", 8, PL061, (_W,), ()), ("ones-result", 9, PL061, (), (_W,))]
    shapes += [("load32-no-result", R.MMIO_LOAD32, UART, (), ()),
               ("store8-result", R.MMIO_STORE8, UART, (narrow,), (narrow,)),
               ("store32-result", R.MMIO_STORE32, UART, (_W,), (_W,)),
               ("store32-two-operands", R.MMIO_STORE32, UART, (_W, _W), ()),
               ("sysreg-read-operand", R.SYSREG_READ, 0x5F00, (wide,), (wide,)),
               ("sysreg-write-result", R.SYSREG_WRITE, 0x5F18, (wide,), (wide,)),
               ("instruction-operand", R.INSTRUCTION, R.WFI, (wide,), ()),
               ("psci-result", R.PSCI_OFF, R.PSCI_SYSTEM_OFF, (), (wide,)),
               ("zero-result", 8, PL061, (), (_W,)), ("ones-operand", 9, PL061, (_W,), ())]
    for k, pointer in enumerate(pointers):
        shapes += [(f"sysreg-write-pointer-{k}", R.SYSREG_WRITE, 0x5F18, (pointer,), ()),
                   (f"sysreg-read-pointer-{k}", R.SYSREG_READ, 0x5F00, (), (pointer,)),
                   (f"load32-pointer-{k}", R.MMIO_LOAD32, UART, (), (pointer,)),
                   (f"store32-pointer-{k}", R.MMIO_STORE32, UART, (pointer,), ()),
                   (f"zero-pointer-{k}", 8, PL061, (), (pointer,))]
    for name, lowering, address, operands, results in shapes:
        refused(name, lowering, address, operands, results, "BOARD-OPERATION-VALUES")

    # an identity is a length and bytes: a length of 128 or more takes two bytes and is still not this board's
    add("identity-empty", "TARGET-IDENTITY-NONEMPTY", board(identity=b""), lambda r: None)
    for n in (1, 19, 21, 127, 128, 200, 20000):
        add(f"identity-length-{n}", "BOARD-TARGET", board(identity=(R.IDENTITY + b"a" * n)[:n]), lambda r: None)
    # the identity that counts is the build target's, whatever other board package the program carries
    wrong = board(identity=b"aarch64-qemu-virt-v9")
    add("wrong-target-beside-right-package", "BOARD-TARGET", wrong, members=(plain,))
    add("right-target-beside-wrong-package", "AARCH64-TARGET-OP-PACKAGE", plain,
        lambda r: r.op(R.GICD_CTLR, r.proc.const(1), on=wrong), types=(wrong,))

    # one contract for each operation id, in increasing order: the verifier and the lowering must read the same one
    wfi, load = contract(40, R.INSTRUCTION, R.WFI), contract(40, R.MMIO_LOAD32, UART, results=(_W,))
    canonical = "TARGET-OPERATIONS-CONTRACT-CANONICAL"
    add("duplicate-id-first-used", canonical, board((wfi, load)), lambda r: r.op(40))
    add("duplicate-id-last-used", "TARGET-OPERATION-ARITY", board((wfi, load)), lambda r: r.op(40, result=B32))
    add("duplicate-id-other-order", canonical, board((load, wfi)), lambda r: r.op(40, result=B32))
    add("duplicate-id-unused", canonical, board((wfi, wfi)))
    add("unsorted-ids", canonical, board((contract(41, R.INSTRUCTION, R.WFI), wfi)))

    add("operand-type", "TARGET-OPERATION-TYPE", plain, lambda r: r.op(R.GICD_CTLR, r.proc.const(1, B8)))
    add("operand-missing", "TARGET-OPERATION-ARITY", plain, lambda r: r.op(R.GICD_CTLR))
    add("operation-undefined", "TARGET-OPERATION-DEFINED", plain, lambda r: r.op(9999))

    for lowering, (width, operands, results) in ACCESS.items():
        for where, address in (("image-before", LOAD - width), ("image-first-byte", LOAD - width + 1), ("image-start", LOAD),
                               ("stack-last-byte", STACK_TOP - 1), ("stack-top", STACK_TOP), ("ram", 0x40000000),
                               ("image-second-byte", LOAD + 1), ("image-code", LOAD + 4096), ("image-below", LOAD - width - 1),
                               ("stack-last-access", STACK_TOP - width), ("stack-over", STACK_TOP + 1),
                               ("stack-above", STACK_TOP + width), ("end-of-32-bits", (1 << 32) - width),
                               ("over-32-bits", (1 << 32) - 1), ("alias-image", (1 << 32) + LOAD),
                               ("alias-stack", (1 << 32) + STACK_TOP - width),
                               ("flash", 0), ("high-word", (1 << 32) + PL061),  # its low 32 bits are a device
                               ("outside-1", 0x09020010), ("outside-2", 0x0A000000), ("outside-3", 0x3F000000)):
            refused(f"{where}-{lowering}", lowering, address, operands, results)
        for where, address in (("near-the-end", (1 << 64) - 3), ("top-of-space", (1 << 64) - width),
                               ("sign-bit-image", (1 << 63) + LOAD)):
            refused(f"{where}-{lowering}", lowering, address, operands, results, DECLINED)
        for window, (base, size) in WINDOWS.items():
            if base - size not in (b for b, _ in WINDOWS.values()):
                refused(f"before-{window}-{lowering}", lowering, base - 1, operands, results)
            if base + size not in (b for b, _ in WINDOWS.values()):
                refused(f"after-{window}-{lowering}", lowering, base + size - width + 1, operands, results)
    for lowering, (width, operands, results) in ACCESS.items():
        if width == 4:  # across the edge the distributor and the CPU interface share: each byte is in one of them
            for k in (1, 2, 3):
                refused(f"gicd-gicc-edge-{k}-{lowering}", lowering, WINDOWS["gicc"][0] - k, operands, results)
        for where, address in (("past-64-bits-device", (1 << 64) + PL061), ("past-64-bits-zero", 1 << 64)):
            refused(f"{where}-{lowering}", lowering, address, operands, results, DECLINED)
        # more than ten bytes of address: the verifier's reader of the package refuses it
        refused(f"past-70-bits-device-{lowering}", lowering, (1 << 70) + UART, operands, results, "TARGET-PLATFORM-ENUM")
    refused("sysreg-read-outside", R.SYSREG_READ, 0x8000, results=(TargetValueConstraint(TargetValueConstraintKind.BITS, 64),))
    system_value = (TargetValueConstraint(TargetValueConstraintKind.BITS, 64),)
    refused("sysreg-write-other", R.SYSREG_WRITE, 0x4080, operands=system_value)
    refused("sysreg-write-before", R.SYSREG_WRITE, 0x5F17, operands=system_value)
    refused("sysreg-write-after", R.SYSREG_WRITE, 0x5F1A, operands=system_value)
    refused("instruction-other", R.INSTRUCTION, 0xF9000020)
    for name, word in (("nop", 0xD503201F), ("before-wfi", R.WFI - 1), ("eret", 0xD69F03E0), ("svc", 0xD4000001),
                       ("hvc", 0xD4000002), ("daifclr-all", 0xD5034FFF), ("zero-word", 0), ("dc-zva", 0xD50B7420)):
        refused(f"instruction-{name}", R.INSTRUCTION, word)
    for name, register in (("vbar", 0x4600), ("ttbr0", 0x4100), ("bit-15", 0x8000 + 0x5F18), ("zero", 0)):
        refused(f"sysreg-write-{name}", R.SYSREG_WRITE, register, operands=system_value)
    refused("instruction-past-wfi", R.INSTRUCTION, R.WFI + 1)
    refused("psci-other", R.PSCI_OFF, 0xC4000003)
    refused("psci-high-word", R.PSCI_OFF, (1 << 32) + R.PSCI_SYSTEM_OFF)

    # no foreign call of a board links: the code generator takes no C ABI, and the image writer no declaration at all
    for name, rule, abi in FOREIGN:
        symbol = foreign_function_symbol(b"board.o", b"board_tick", (), (), abi=abi)
        add(f"foreign-call-{name}", rule or "BOARD-STATIC-SYMBOL", plain,
            lambda r, symbol=symbol: r.proc.op(Operation.CALL_FOREIGN, (), (), entity=symbol), types=(symbol,))
    for name, abi in ((name, abi) for name, _, abi in FOREIGN):
        symbol = foreign_function_symbol(b"board.o", b"board_tick", (), (), abi=abi)
        add(f"unused-declaration-{name}", "BOARD-STATIC-SYMBOL", plain, members=(symbol,))
    for n in (200, 20000):  # the declaration's length takes two and three bytes
        symbol = foreign_function_symbol(b"board.o", b"x" * n, (), (), abi=LINUX_AARCH64_SYSCALL_ABI)
        add(f"unused-declaration-name-{n}", "BOARD-STATIC-SYMBOL", plain, members=(symbol,))
        add(f"foreign-call-name-{n}", "BOARD-STATIC-SYMBOL", plain,
            lambda r, symbol=symbol: r.proc.op(Operation.CALL_FOREIGN, (), (), entity=symbol), types=(symbol,))
    # an address, a class or an operation id that does not fit 32 bits is none of the listed ones
    for name, address in (("first-over-32-bits", 1 << 32), ("32-bits", (1 << 32) - 1)):
        refused(name, R.MMIO_STORE8, address, ACCESS[R.MMIO_STORE8][1])
    # the verifier's reader takes an address below 2^35; from there on the package is declined, without a record
    refused("bit-34", R.MMIO_STORE8, (1 << 34) + PL061, ACCESS[R.MMIO_STORE8][1])
    for bit in (35, 48, 62):
        refused(f"bit-{bit}", R.MMIO_STORE8, (1 << bit) + PL061, ACCESS[R.MMIO_STORE8][1], (), DECLINED)
    refused("class-over-32-bits", (1 << 32) + R.MMIO_STORE8, UART, ACCESS[R.MMIO_STORE8][1], (), "BOARD-OPERATION-LOWERING")
    add("operation-id-over-32-bits", "BOARD-OPERATION-LOWERING", board((contract((1 << 32) + 1, R.INSTRUCTION, R.WFI),)))
    add("bits-parameter", "BOARD-RESET-PROOF-ONLY", plain, extra=(("x", B32),))
    token, view = resource_type(900, 1), heap_view_type(8)
    add("resource-parameter", "RESOURCE-ENTRY-SIGNATURE", plain, extra=(("a", token),), types=(token,))
    held = resource_type(5001, 1, flags=ResourceFlags.CONTRACT_OWNED)
    add("owned-resource-parameter", "RESOURCE-ENTRY-SIGNATURE", plain, extra=(("a", held),), types=(held,))
    owned = TargetValueConstraint(TargetValueConstraintKind.CONTRACT_OWNED_RESOURCE, 5001, 1)
    opened = board((contract(42, R.INSTRUCTION, R.WFI, results=(owned,)),))

    def keep(r):  # the entry hands a proof value out: the startup has nothing to do with it
        value = r.op(42, result=held)
        r.proc.ret(r.proc["dev"], value)
        return r.proc.function((DEVICE, held))

    add("resource-returned", "RESOURCE-ENTRY-SIGNATURE", opened, lambda r: None, types=(held,), returns=keep)
    add("heap-view-parameter", DECLINED, plain, extra=(("a", view),), types=(view,))
    return out


def rule_of(record):
    return decode_record([int.from_bytes(record[k:k + 8], "little") for k in range(0, len(record), 8)]).rule


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class BoardImages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        given = os.environ.get("XAXC")
        pinned = [line.split()[1] for line in (BOOTSTRAP / "RELEASES").read_text().splitlines() if line.startswith("validated ")]
        if not given and int(pinned[-1].split("-")[0]) < 62:
            raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")
        cls.compiler = given or str(BOOTSTRAP / "seed/xaxc-linux-x86_64")

    def build(self, directory, name, target, reset, objects, members=()):
        store, snapshot, image = (Path(directory) / f"{name}.{kind}" for kind in ("xax", "snapshot", "elf"))
        store.write_bytes(program(reset, objects, target, members).data)
        done = subprocess.run([self.compiler, "resolve", store, snapshot], timeout=600, check=False)
        if done.returncode:  # the verifier's record, in place of the snapshot
            return done.returncode, snapshot.read_bytes() if snapshot.exists() else b""
        done = subprocess.run([self.compiler, "build", snapshot, image, Path(directory) / f"{name}.prov"], timeout=600, check=False)
        return done.returncode, image.read_bytes() if image.exists() else b""

    def test_images(self):
        keep = os.environ.get("XAX_BOARD_IMAGES")
        qemu = shutil.which("qemu-system-aarch64")
        with tempfile.TemporaryDirectory() as directory:
            for name, (target, reset, objects, output, compare) in accepted().items():
                with self.subTest(name):
                    status, image = self.build(directory, name, target, reset, objects)
                    self.assertEqual(status, 0, image[:400])
                    if keep:
                        (Path(keep) / f"{name}.elf").write_bytes(image)
                        (Path(keep) / f"{name}.out").write_bytes(output)
                    if compare:
                        reference = reference_image(reference_reader(reset, objects, target), reset, target)
                        self.assertEqual(image, reference)
                    if qemu:
                        done = subprocess.run([qemu, "-M", "virt", "-cpu", "cortex-a57", "-m", "128M", "-nographic",
                                               "-net", "none", "-monitor", "none", "-kernel", Path(directory) / f"{name}.elf"],
                                              capture_output=True, timeout=60, check=False)
                        self.assertEqual((done.returncode, done.stdout), (0, output))

    def test_image_imports_nothing(self):
        """A board image is a static ELF file: the import list of it (row 22) is empty."""
        with tempfile.TemporaryDirectory() as directory:
            snapshot, tool = Path(directory) / "tool.xax", Path(directory) / "imports"
            subprocess.run([self.compiler, "resolve", BOOTSTRAP / "imports-tool/xax_imports.xax", snapshot], check=True, timeout=600)
            subprocess.run([self.compiler, "build", snapshot, tool, Path(directory) / "tool.prov"], check=True, timeout=600)
            tool.chmod(0o755)
            target, reset, objects, *_ = accepted()["uart"]
            status, image = self.build(directory, "uart", target, reset, objects)
            self.assertEqual(status, 0, image[:400])
            with open(Path(directory) / "uart.elf", "rb") as source:  # the tool maps its standard input, so it is a file
                done = subprocess.run([tool], stdin=source, capture_output=True, timeout=60, check=False)
            self.assertEqual((done.returncode, done.stdout), (0, b""))

    def test_refusals(self):
        with tempfile.TemporaryDirectory() as directory:
            for name, (target, reset, objects, rule, members) in rejected().items():
                with self.subTest(name):
                    status, record = self.build(directory, name, target, reset, objects, members)
                    self.assertEqual(status, {None: 0, DECLINED: 2}.get(rule, 1), record[:400])
                    if status == 1:
                        self.assertEqual(rule_of(record), rule)

    def test_bare_metal_takes_no_foreign_call(self):
        """A bare-metal target that is no board and lists ``call.foreign`` links nothing either: AArch64 and RISC-V."""

        def listing_foreign(target, operations):
            operations = sorted(operations)
            listed = sorted({*operations, int(Operation.CALL_FOREIGN)})
            old = uleb(len(operations)) + bytes(operations)
            self.assertEqual(target.body.count(old), 1)
            return SemanticObject.create(Kind.TARGET, target.body.replace(old, uleb(len(listed)) + bytes(listed)))

        aarch64 = listing_foreign(aarch64_baremetal_general_target(), {1, 2, 3, *range(5, 20), *AARCH64_GENERAL_OPERATIONS})
        cases = [("aarch64", aarch64, name, rule or "BARE-METAL-STATIC-SYMBOL", abi) for name, rule, abi in FOREIGN]
        for kind, target in (("riscv64", riscv64_baremetal_target()), ("riscv64-views", riscv64_views_target())):
            target = listing_foreign(target, map(int, decode_native_target(target).supported_operations))
            cases += [(kind, target, name, "RISCV64-OP-LOWERED", abi) for name, _, abi in FOREIGN]
        with tempfile.TemporaryDirectory() as directory:
            # an unused declaration, on every AArch64 target with a raw image: each rejects, the program without it builds
            for target in (aarch64, aarch64_baremetal_target(), aarch64_baremetal_atomic_target(),
                           aarch64_baremetal_general_target()):
                r = Reset(target)
                reset = r.done(off=False)
                objects = (*r.proc.graph.objects.values(), DEVICE)
                identity = target.body[1:1 + target.body[0]].decode()
                with self.subTest(f"{identity}-empty"):
                    status, image = self.build(directory, "empty", target, reset, objects)
                    self.assertEqual(status, 0, image[:400])
                for name, _, abi in FOREIGN:
                    with self.subTest(f"{identity}-unused-{name}"):
                        symbol = foreign_function_symbol(b"x.o", b"tick", (), (), abi=abi)
                        status, record = self.build(directory, "unused", target, reset, objects, (symbol,))
                        self.assertEqual(status, 1, record[:400])
                        self.assertEqual(rule_of(record), "BARE-METAL-STATIC-SYMBOL")
            for kind, target, name, rule, abi in cases:
                with self.subTest(f"{kind}-{name}"):
                    symbol = foreign_function_symbol(b"x.o", b"tick", (), (), abi=abi)
                    r = Reset(target)
                    r.proc.op(Operation.CALL_FOREIGN, (), (), entity=symbol)
                    r.proc.ret(r.proc["dev"])
                    reset = r.proc.function((DEVICE,))
                    status, record = self.build(directory, f"{kind}-{name}", target, reset,
                                                (*r.proc.graph.objects.values(), DEVICE, symbol))
                    self.assertEqual(status, 1, record[:400])
                    self.assertEqual(rule_of(record), rule)

    def test_operation_of_a_board_needs_its_target(self):
        target, linux = board(), aarch64_linux_exec_target()
        r = Reset(target)
        r.put(65)
        reset = r.done()
        with tempfile.TemporaryDirectory() as directory:
            status, record = self.build(directory, "linux", linux, reset, (*r.proc.graph.objects.values(), DEVICE, B8, B32, B64, target))
            self.assertEqual(status, 1, record[:400])
            self.assertEqual(rule_of(record), "AARCH64-OP-TARGET-SUPPORTED")


if __name__ == "__main__":
    unittest.main()
