"""The closure record's capability section (ADR-494, ADR-507): the committed tool on its own build.

The expected lines come from the reference decoders, not from the tool.
"""

import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from xax_compiler import Kind, StoreReader, _decode_effect_type, _is_effect, decode_foreign_function

COMPILER = Path(__file__).resolve().parents[1]
TOOL = COMPILER / "bootstrap" / "closure-tool" / "xax_closure.xax"
SEED = str(COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
DOMAINS = ("memory", "io", "syscall", "device", "filesystem", "network", "time", "random", "privileged", "unsafe", "atomic")


def capability_lines(store):
    """``capability`` for each foreign declaration and ``indirect`` for each call contract, in CID order."""
    held = {item.cid: item for item in store.objects()}
    lines = []
    for cid, item in sorted(held.items()):
        if item.kind == Kind.TARGET and b"foreign-function-v1" in item.body:
            declared = decode_foreign_function(item)
            word, interface = "capability", declared.inputs + declared.outputs
        elif item.kind == Kind.CALL_CONTRACT:
            word, interface = "indirect", item.references
        else:
            continue
        found = {_decode_effect_type(held[t]).domain for t in interface if _is_effect(held[t])}
        names = ",".join(name for number, name in enumerate(DOMAINS, 1) if number in found) or "-"
        lines.append(f"{word} {cid.hex()} {names}")
    return lines


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ClosureToolTests(unittest.TestCase):
    def test_capability_section_of_its_own_build(self):
        directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, directory)
        snapshot, tool, provenance, record = (directory / name for name in ("snapshot.xax", "tool", "provenance", "record"))
        subprocess.run([SEED, "resolve", TOOL, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, tool, provenance], check=True)
        tool.chmod(0o755)
        subprocess.run([tool, snapshot, tool, provenance, record], check=True, timeout=60)
        lines = record.read_text(encoding="ascii").split("\n")
        self.assertEqual((lines[0], lines[-2]), ("xax-closure-v2", "end"))
        expected = capability_lines(StoreReader(snapshot.read_bytes()))
        self.assertTrue(expected)
        self.assertEqual(lines[lines.index("capabilities") + 1:-2], expected)


if __name__ == "__main__":
    unittest.main()
