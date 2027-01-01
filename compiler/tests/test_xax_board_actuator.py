"""The actuator board package and its device contract (ADR-552, rows 18 and 25 of issue #358, ADR-493 actuation).

``stdlib/xax.board.actuator.batch`` defines a board package of ``aarch64-qemu-virt-v1`` whose operations move two
contract-owned resources: the PL011 transmitter (the device contract: off, on) and eight PL061 pins (the actuator:
disarmed, armed).  ``pins_command`` writes a value of at most 100 and refuses a larger one; its reset entry commands 65,
then 200, and prints each status and the pins.  The compiler under test is ``$XAXC``, else the pinned Linux seed; with
``qemu-system-aarch64`` on ``PATH`` the image runs (emulation: no actuator hardware, no device evidence)."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from xax_compiler import AtomicScope, Kind, Operation, StoreReader, _decode_function_interface, resource_type, store_resolver
from xax_structured import B32, B64, Proc

import test_native_0062_board as board_tests

STDLIB = Path(__file__).resolve().parents[1] / "stdlib"
BATCH, STORE = STDLIB / "xax.board.actuator.batch", STDLIB / "xax.board.actuator.harness.xax"
BASE = STDLIB.parent / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"
DEVICE, B8 = board_tests.DEVICE, board_tests.B8
# the package's operation ids
TX_CLAIM, TX_ENABLE, TX_PUT, TX_DISABLE, TX_RELEASE = 1, 2, 3, 4, 5
PINS_CLAIM, PINS_ARM, PINS_WRITE, PINS_READ, PINS_DISARM, PINS_RELEASE, POWER_OFF = 11, 12, 13, 14, 15, 16, 20
OUTPUT = b"0A1A"  # 65 written (status 0); 200 refused (status 1) and the pins still hold 65, not 100


class Library:
    """The objects of the committed store."""

    def __init__(self):
        reader = StoreReader(STORE.read_bytes())
        resolve = store_resolver(reader)
        self.objects = [reader.get(cid) for cid in reader.object_cids]
        self.board = next(o for o in self.objects
                          if o.kind == Kind.TARGET and o.body[1:].startswith(board_tests.R.IDENTITY))
        arity = {o.cid: len(_decode_function_interface(o, resolve)[1]) for o in self.objects if o.kind == Kind.FUNCTION}
        (self.command,), (self.reset,) = ([resolve(cid) for cid, n in arity.items() if n == k] for k in (3, 1))
        owned = [o for o in self.objects if o.kind == Kind.TYPE and o.body[:1] == b"\x04"]
        self.types = {(o.body[1] | (o.body[2] << 7), o.body[3]): o for o in owned}  # kind (two bytes), state


class Program:
    """A reset function of its own over the library's package, function and types."""

    def __init__(self, library, target=None):
        self.library, self.proc = library, Proc((("dev", DEVICE),))
        self.target = target or library.board
        self.tx_off, self.tx_on = library.types[5101, 1], library.types[5101, 2]
        self.off, self.armed = library.types[5102, 1], library.types[5102, 2]

    def op(self, operation, *operands, results=()):
        values = self.proc.op(Operation.TARGET_OP, (*operands, self.proc["dev"]), (*results, DEVICE), entity=self.library.board,
                              attributes=(operation, int(AtomicScope.SYSTEM), 0, 0))
        self.proc["dev"] = values[-1]
        return (values[0] if len(results) == 1 else values[:-1]) if results else None

    def command(self, value, pins, state):
        self.status, pins, self.proc["dev"] = self.proc.op(Operation.CALL_DIRECT, (self.proc.const(value), pins, self.proc["dev"]),
                                                      (B32, state, DEVICE), entity=self.library.command)
        return pins

    def transmitter(self):
        claimed = self.op(TX_CLAIM, results=(self.tx_off,))
        return self.op(TX_ENABLE, self.proc.const(0x301), claimed, results=(self.tx_on,))

    def pins(self):
        return self.op(PINS_ARM, self.op(PINS_CLAIM, results=(self.off,)), results=(self.armed,))

    def disarmed(self, pins):
        return self.op(PINS_DISARM, pins, results=(self.off,))

    def off_tx(self, tx):
        self.op(TX_RELEASE, self.op(TX_DISABLE, tx, results=(self.tx_off,)))

    def function(self):
        self.proc.ret(self.proc["dev"])
        return self.proc.function((DEVICE,))


def misuse():
    """name -> (the steps of a reset function, the rule)."""

    def unarmed_library(p):
        pins = p.disarmed(p.pins())
        p.op(PINS_RELEASE, p.command(5, pins, p.off))

    def unarmed_operation(p):
        pins = p.disarmed(p.pins())
        p.op(PINS_RELEASE, p.op(PINS_WRITE, p.proc.const(5), pins, results=(p.off,)))

    def never_armed(p):
        p.op(PINS_RELEASE, p.command(5, p.op(PINS_CLAIM, results=(p.off,)), p.off))

    def return_armed(p):
        p.command(5, p.pins(), p.armed)

    def release_armed(p):
        p.op(PINS_RELEASE, p.pins())

    def not_released(p):
        p.disarmed(p.pins())

    def put_while_off(p):
        off = p.op(TX_CLAIM, results=(p.tx_off,))
        p.op(TX_RELEASE, p.op(TX_PUT, p.proc.const(65, B8), off, results=(p.tx_off,)))

    def transmitter_kept(p):
        p.transmitter()

    def other_resource(p):  # the transmitter's state is no pins state
        tx = p.transmitter()
        p.off_tx(p.op(PINS_WRITE, p.proc.const(5), tx, results=(p.tx_on,)))

    def generic(operation, *results):
        def build(p):
            pins = p.pins()
            operands = (p.proc["dev"],) if operation == Operation.RESOURCE_ACQUIRE else (pins, p.proc["dev"])
            p.proc["dev"] = p.proc.op(operation, operands, (*(getattr(p, name) for name in results), DEVICE))[-1]
            if operation != Operation.RESOURCE_ACQUIRE:
                pins = None
            else:
                p.op(PINS_RELEASE, p.disarmed(pins))

        return build

    return {
        "command-after-disarm": (unarmed_library, "GRAPH-CALL-CONTRACT"),
        "write-after-disarm": (unarmed_operation, "TARGET-OPERATION-TYPE"),
        "command-never-armed": (never_armed, "GRAPH-CALL-CONTRACT"),
        "return-armed": (return_armed, "RESOURCE-LINEAR-CONTINUATION"),
        "release-armed": (release_armed, "TARGET-OPERATION-TYPE"),
        "pins-not-released": (not_released, "RESOURCE-LINEAR-CONTINUATION"),
        "put-while-off": (put_while_off, "TARGET-OPERATION-TYPE"),
        "transmitter-kept": (transmitter_kept, "RESOURCE-LINEAR-CONTINUATION"),
        "transmitter-as-pins": (other_resource, "TARGET-OPERATION-TYPE"),
        "generic-acquire": (generic(Operation.RESOURCE_ACQUIRE, "armed"), "RESOURCE-ACQUIRE-ALLOWED"),
        "generic-transition": (generic(Operation.RESOURCE_TRANSITION, "off"), "RESOURCE-STATE-TRANSITION"),
        "generic-release": (generic(Operation.RESOURCE_RELEASE), "RESOURCE-TERMINAL-ALLOWED"),
    }


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class BoardActuator(unittest.TestCase):
    build = board_tests.BoardImages.build

    @classmethod
    def setUpClass(cls):
        board_tests.BoardImages.setUpClass.__func__(cls)
        cls.library = Library()

    def run_case(self, name, steps, target=None):
        p = Program(self.library, target)
        steps(p)
        reset = p.function()
        with tempfile.TemporaryDirectory() as directory:
            return self.build(directory, name, p.target, reset, (*p.proc.graph.objects.values(), *self.library.objects))

    def test_batch_makes_the_store(self):
        with tempfile.TemporaryDirectory() as directory:
            made = Path(directory) / "made.xax"
            subprocess.run([self.compiler, "edit", BASE, BATCH, made], check=True, timeout=600)
            self.assertEqual(made.read_bytes(), STORE.read_bytes())

    def test_run(self):
        library = self.library
        with tempfile.TemporaryDirectory() as directory:
            status, image = self.build(directory, "actuator", library.board, library.reset, library.objects)
            self.assertEqual(status, 0, image[:400])
            keep = os.environ.get("XAX_BOARD_IMAGES")
            if keep:
                (Path(keep) / "actuator.elf").write_bytes(image)
                (Path(keep) / "actuator.out").write_bytes(OUTPUT)
            qemu = shutil.which("qemu-system-aarch64")
            if qemu:
                done = subprocess.run([qemu, "-M", "virt", "-cpu", "cortex-a57", "-m", "128M", "-nographic", "-net",
                                       "none", "-monitor", "none", "-kernel", Path(directory) / "actuator.elf"],
                                      capture_output=True, timeout=60, check=False)
                self.assertEqual((done.returncode, done.stdout), (0, OUTPUT))

    def test_limit_boundaries(self):
        """100 is written; 101 and values with the top bit set are refused and leave the pins; then 0 is written."""

        def edges(p):
            tx, pins = p.transmitter(), p.pins()

            def put(value):  # the low byte of ``value``
                nonlocal tx
                byte = p.proc.op1(Operation.INT_TRUNCATE, (value,), B8)
                tx = p.op(TX_PUT, byte, tx, results=(p.tx_on,))

            for value in (100, 101, 1 << 31, (1 << 32) - 1, 0):
                pins = p.command(value, pins, p.armed)
                put(p.proc.bin(Operation.BIT_OR, p.status, 0x30))
                held, pins = p.op(PINS_READ, pins, results=(B32, p.armed))
                put(held)
            p.op(PINS_RELEASE, p.disarmed(pins))
            p.off_tx(tx)
            p.op(POWER_OFF)

        self.run_emulated("edges", edges, b"0d1d1d1d0\x00")

    def run_emulated(self, name, steps, output):
        p = Program(self.library)
        steps(p)
        reset = p.function()
        with tempfile.TemporaryDirectory() as directory:
            status, image = self.build(directory, name, p.target, reset, (*p.proc.graph.objects.values(), *self.library.objects))
            self.assertEqual(status, 0, image[:400])
            keep = os.environ.get("XAX_BOARD_IMAGES")
            if keep:
                (Path(keep) / f"{name}.elf").write_bytes(image)
                (Path(keep) / f"{name}.out").write_bytes(output)
            qemu = shutil.which("qemu-system-aarch64")
            if qemu:
                done = subprocess.run([qemu, "-M", "virt", "-cpu", "cortex-a57", "-m", "128M", "-nographic", "-net", "none",
                                       "-monitor", "none", "-kernel", Path(directory) / f"{name}.elf"],
                                      capture_output=True, timeout=60, check=False)
                self.assertEqual((done.returncode, done.stdout), (0, output))

    def test_accepted_control(self):
        def whole(p):
            tx = p.transmitter()
            p.op(PINS_RELEASE, p.disarmed(p.command(50, p.pins(), p.armed)))
            p.off_tx(tx)
            p.op(POWER_OFF)

        status, image = self.run_case("control", whole)
        self.assertEqual(status, 0, image[:400])

    def test_a_claim_is_not_unique(self):
        """The stated limit: two claims of the pins give two states."""

        def twice(p):
            first, second = p.op(PINS_CLAIM, results=(p.off,)), p.op(PINS_CLAIM, results=(p.off,))
            p.op(PINS_RELEASE, first)
            p.op(PINS_RELEASE, second)

        status, image = self.run_case("twice", twice)
        self.assertEqual(status, 0, image[:400])

    def test_misuse(self):
        for name, (steps, rule) in misuse().items():
            with self.subTest(name):
                status, record = self.run_case(name, steps)
                self.assertEqual(status, 1, record[:400])
                self.assertEqual(board_tests.rule_of(record), rule)

    def test_other_target(self):
        """The operations of the device and of the actuator contract, each under another board and on Linux."""

        def pins(p):
            p.op(PINS_RELEASE, p.op(PINS_CLAIM, results=(p.off,)))

        def transmitter(p):
            p.op(TX_RELEASE, p.op(TX_CLAIM, results=(p.tx_off,)))

        # the reference board package is the same machine with none of these contracts' states
        targets = (("other-board", board_tests.board(), "AARCH64-TARGET-OP-PACKAGE"),
                   ("linux", board_tests.aarch64_linux_exec_target(), "AARCH64-OP-TARGET-SUPPORTED"))
        for contract, steps in (("pins", pins), ("transmitter", transmitter)):
            for name, target, rule in targets:
                with self.subTest(f"{contract}-{name}"):
                    status, record = self.run_case(name, steps, target)
                    self.assertEqual(status, 1, record[:400])
                    self.assertEqual(board_tests.rule_of(record), rule)

if __name__ == "__main__":
    unittest.main()
