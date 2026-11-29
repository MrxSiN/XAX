"""Ledger 0018 (ADR-381): the native general backend assembles an image larger than 32 MiB.

Before ledger 0018 the general program kept the image one byte per workspace word in a 32M-word buffer
(``IMAGE_CAP`` = 2^25 bytes) and declined any larger image.  It now packs the buffer eight bytes to a word and
assembles up to 48 MiB.  The program here has about 36 MiB of code: 1,700 functions, each a chain of 1,000
multiply/xor steps over a 64-bit value (constants from a 16-entry pool; the first step xors in the function's index, so every
function is a distinct object, and none is small enough to inline), called in sequence by the process entry, which exits with the
result's low byte.  The pinned seed (the production compiler, whose general backend that ledger changed) builds its
snapshot with ``build``, so no Python assembles anything; the executable must exceed 32 MiB and exit with the status
computed here.

Until 2026-11-29 the test went through ``compile_linux_executable(frontend="xax")``, whose Python host turned the 63 MB
store into one Python integer per byte and parsed every graph: 34 minutes alone and 12.2 GB peak, the suite's
longest test and its largest. Through the seed: 682 s and 5.0 GB peak in all (WSL 2, EXECUTED), most of it Python
constructing the store; the chains' builders are dropped as they are made.
"""

from __future__ import annotations

import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_xax_linux import _exit_entry  # noqa: E402
from xax_compiler import Kind, Operation, bits_type, object_with_refs, x86_64_linux_exec_target  # noqa: E402
from xax_graph_builder import GraphBuilder  # noqa: E402
from xax_linux import linux_api  # noqa: E402

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")
B64 = bits_type(64)
MASK = (1 << 64) - 1
POOL = [(0x9E3779B97F4A7C15 * (k + 1) | 1) & MASK for k in range(16)]
FLIP = 0xFFFF0000FFFF0000
FUNCTIONS, STEPS = 1700, 1000


def _factors(index: int, step: int) -> tuple[int, int]:
    """The step's multiplier and mask; step 0 xors the function's own index in, so no two functions are equal."""
    return POOL[(step + index) % 16], POOL[(3 * step + 7 * index + 5) % 16] ^ (FLIP if step else index)


def _chain(index: int) -> tuple[GraphBuilder, object]:
    graph = GraphBuilder()
    block = graph.block(B64)
    x = block.params[0]
    for step in range(STEPS):
        multiplier, mask = _factors(index, step)
        x = block.op1(Operation.MUL_WRAP, (x, block.const(B64, multiplier)), B64)
        x = block.op1(Operation.BIT_XOR, (x, block.const(B64, mask)), B64)
    block.ret(x)
    return graph, graph.function((B64,), (B64,))


def large_snapshot():
    """The program as a build snapshot store (as ``xax_construct`` wraps one): its package, request, profile, policy."""
    from xax_build import ArtifactKind, build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy

    api = linux_api()
    objects, functions = {}, []
    for index in range(FUNCTIONS):
        chain, function = _chain(index)
        objects.update(chain.objects)  # the builder itself is dropped here
        functions.append(function)
    graph = GraphBuilder()
    block = graph.block(api.process_effect, api.filesystem_effect)
    x = block.const(B64, 7)
    for function in functions:
        x = block.op1(Operation.CALL_DIRECT, (x,), B64, entity=function)
    low = block.op1(Operation.BIT_AND, (x, block.const(B64, 0xFF)), B64)
    status = block.op1(Operation.INT_TRUNCATE, (low,), bits_type(32))
    entry = _exit_entry(api, graph, block, status)
    objects.update(graph.objects)
    target = x86_64_linux_exec_target()
    module = object_with_refs(Kind.MODULE, (entry,))
    app = package(b"large", (module,), build_entries=((b"app", entry),))
    profile, policy = build_profile(), trust_policy()
    request = build_request(app, b"app", target, profile, requested_artifacts=(ArtifactKind.NATIVE_IMAGE,))
    everything = (*objects.values(), *api.types, target, module, app, profile, policy, request)
    return snapshot_store(resolve_packages(request, everything, policy, b"xax-construct-v1"), everything)


def expected_status() -> int:
    x = 7
    for index in range(FUNCTIONS):
        for step in range(STEPS):
            multiplier, mask = _factors(index, step)
            x = ((x * multiplier) & MASK) ^ mask
    return x & 0xFF


class LargeImageTests(unittest.TestCase):
    @unittest.skipUnless(LINUX_X86_64, "requires a Linux x86-64 host")
    def test_an_image_larger_than_32_mib_is_assembled_natively(self):
        from xax_selfhost_driver import NativeGeneralDriver

        seed = NativeGeneralDriver()  # the pinned seed, checked against its pin
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            snapshot, program = directory / "snapshot.xax", directory / "program"
            snapshot.write_bytes(large_snapshot().canonical_bytes())
            self.assertEqual(seed.build(snapshot, program, directory / "provenance"), 0)
            self.assertGreater(program.stat().st_size, 1 << 25)
            program.chmod(0o755)
            self.assertEqual(subprocess.run([str(program)], check=False, timeout=600).returncode, expected_status())


if __name__ == "__main__":
    unittest.main()
