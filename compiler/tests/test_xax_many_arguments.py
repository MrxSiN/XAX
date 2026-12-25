"""Calls with more than four machine arguments (issue #520): each program compares its results with exact arithmetic.

A leaf with one to twenty parameters of mixed width and kind is called directly and through a function pointer, in a loop
of a caller with three to seventeen parameters whose values stay live over the call. The program exits with 0 when the
result equals the value computed here.
"""

from __future__ import annotations

import os
import platform
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import xax_compiler as X
from xax_compiler import FloatFormat, IntCompare, Operation as O
from xax_linux import linux_api
from xax_platform import win32_kernel32_api

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_xax_selfhost_general_build import _program  # noqa: E402
from xax_structured import B8, B32, B64, Proc  # noqa: E402

X86_64 = platform.machine().lower() in ("x86_64", "amd64")
WINDOWS = sys.platform == "win32"
SEED = Path(__file__).resolve().parents[1] / "bootstrap" / ("windows/xaxc-windows-x86_64.exe" if WINDOWS else "seed/xaxc-linux-x86_64")
KINDS = {"d": X.float_type(FloatFormat.BINARY64), "s": X.float_type(FloatFormat.BINARY32), "q": B64, "l": B32, "b": B8}
SIGNATURES = ("q", "qqqq", "qqqqq", "qqqqqq", "q" * 9, "q" * 15, "q" * 16, "q" * 17, "q" * 20, "dqqqq", "qqqqd", "dddddq",
              "qdqdqdqd", "ddddqqqqq", "bqlqbqlb", "ddddd", "sqsqsqs", "qqqqqqqqd", "lbdsqlbdsq", "qqqqb")
CALLERS = (3, 5, 17)
MASK = (1 << 64) - 1


def _passed(value: int, kind: str) -> int:
    """What the leaf sees of a 64-bit value passed as one of its parameters."""
    return value & {"q": MASK, "l": 0xFFFFFFFF, "b": 0xFF}.get(kind, 1023)


def _leaf(signature):
    p = Proc(tuple((f"a{i}", KINDS[k]) for i, k in enumerate(signature)))
    for i, k in enumerate(signature):
        value = p[f"a{i}"]
        if k != "q":
            value = p.op1(O.FLOAT_TO_UINT_TRUNC if k in "ds" else O.INT_ZERO_EXTEND, (value,), B64)
        p.let(f"u{i}", B64, value)
    p.let("v", B64, p[f"u{len(signature) - 1}"])
    for i in range(len(signature)):
        p["v"] = p.bin(O.BIT_XOR, p.bin(O.MUL_WRAP, p["v"], p.const(7, B64), B64), p[f"u{i}"], B64)
    p.let("i", B64, p.const(0, B64))

    def step(q):  # a loop keeps the leaf from being inlined
        q["v"] = q.bin(O.ADD_WRAP, q.bin(O.MUL_WRAP, q["v"], q.const(3, B64), B64), q[f"u{len(signature) // 2}"], B64)
        q["i"] = q.bin(O.ADD_WRAP, q["i"], q.const(1, B64), B64)

    p.while_(lambda q: q.cmp(IntCompare.ULT, q["i"], q.const(3, B64), B64), step)
    p.ret(p["v"])
    return p.function((B64,)), dict(p.graph.objects)


def _leaf_value(signature, values) -> int:
    seen = [_passed(v, k) for v, k in zip(values, signature)]
    result = seen[-1]
    for value in seen:
        result = (result * 7 & MASK) ^ value
    for _ in range(3):
        result = (result * 3 + seen[len(seen) // 2]) & MASK
    return result


def _caller(signature, leaf, count, indirect):
    p = Proc(tuple((f"a{i}", B64) for i in range(count)))
    p.let("s", B64, p.const(1, B64))
    p.let("i", B64, p.const(0, B64))
    types = (tuple(KINDS[k] for k in signature), (B64,))

    def argument(q, i, kind):
        value = q.bin(O.ADD_WRAP, q[f"a{(i * 5 + 1) % count}"], q["s"] if i % 3 == 2 else q.const(i, B64), B64)
        if kind in "ds":
            return q.op1(O.UINT_TO_FLOAT, (q.bin(O.BIT_AND, value, q.const(1023, B64), B64),), KINDS[kind])
        return value if kind == "q" else q.op1(O.INT_TRUNCATE, (value,), KINDS[kind])

    def step(q):
        arguments = tuple(argument(q, i, k) for i, k in enumerate(signature))
        if indirect:
            contract = X.call_contract(*types, may_return=True, may_trap=False)
            q.graph.track(contract, X.call_interface_type(*types))
            callee = q.op1(O.FUNCTION_ADDRESS, (), X.call_interface_pointer_type(*types), entity=leaf)
            result = q.op1(O.CALL_INDIRECT, (callee, *arguments), B64, entity=contract)
        else:
            result = q.op1(O.CALL_DIRECT, arguments, B64, entity=leaf)
        q["s"] = q.bin(O.ADD_WRAP, q.bin(O.MUL_WRAP, q["s"], q[f"a{count - 1}"], B64), result, B64)
        q["i"] = q.bin(O.ADD_WRAP, q["i"], q.const(1, B64), B64)

    p.while_(lambda q: q.cmp(IntCompare.ULT, q["i"], q.const(4, B64), B64), step)
    for i in range(count):
        p["s"] = p.bin(O.BIT_XOR, p.bin(O.MUL_WRAP, p["s"], p.const(5, B64), B64), p[f"a{i}"], B64)
    p.ret(p["s"])
    return p.function((B64,)), dict(p.graph.objects)


def _caller_value(signature, values) -> int:
    count, s = len(values), 1
    for _ in range(4):
        passed = [values[(i * 5 + 1) % count] + (s if i % 3 == 2 else i) & MASK for i in range(len(signature))]
        s = (s * values[-1] + _leaf_value(signature, passed)) & MASK
    for value in values:
        s = (s * 5 & MASK) ^ value
    return s


def _store(signature, count, indirect) -> bytes:
    leaf, objects = _leaf(signature)
    caller, more = _caller(signature, leaf, count, indirect)
    objects.update(more)
    values = [0x9E3779B97F4A7C15 * (i + 3) & MASK for i in range(count)]
    api, target = (win32_kernel32_api(), X.x86_64_windows_pe_target()) if WINDOWS else (linux_api(), X.x86_64_linux_exec_target())
    p = Proc((("proc", api.process_effect),))
    result = p.op1(O.CALL_DIRECT, tuple(p.const(v, B64) for v in values), B64, entity=caller)
    wrong = p.cmp(IntCompare.NE, result, p.const(_caller_value(signature, values), B64), B64)
    status = p.op1(O.INT_ZERO_EXTEND, (wrong,), B32)
    p.ret(status, p.op1(O.CALL_FOREIGN, (status, p["proc"]), api.process_effect, entity=api.exit_process if WINDOWS else api.exit_group))
    entry = p.function((B32, api.process_effect))
    objects.update(p.graph.objects)
    objects.update({t.cid: t for t in api.types})
    return _program(tuple(o for o in objects.values() if o.cid not in (entry.cid, target.cid)), {b"image": entry}, target).data


@unittest.skipUnless(X86_64 and (WINDOWS or sys.platform.startswith("linux")), "builds and runs x86-64 programs")
class ManyArgumentTests(unittest.TestCase):
    def test_results_equal_exact_arithmetic(self):
        compiler = os.environ.get("XAXC", str(SEED))
        with tempfile.TemporaryDirectory() as directory:
            def run(case):
                store = Path(directory) / "{}-{}-{}".format(*case)
                store.write_bytes(_store(*case))
                image = f"{store}.exe"
                built = subprocess.run([compiler, "build", store, image, f"{store}.prov"], capture_output=True).returncode
                if built:
                    return f"build {built}"
                os.chmod(image, 0o755)
                return subprocess.run([image], capture_output=True, timeout=20).returncode

            cases = [(s, n, i) for s in SIGNATURES for n in CALLERS for i in (False, True)]
            with ThreadPoolExecutor(4) as pool:
                results = dict(zip(cases, pool.map(run, cases)))
        self.assertEqual({case: r for case, r in results.items() if r != 0}, {})


if __name__ == "__main__":
    unittest.main()
