"""A rejection fixture for each foreign edge of ``docs/TRUST_BOUNDARY.md`` that had none (row 22 of XAX#358).

Each store of ``fixtures/foreign_edges`` is one change to a BBC request store (the README there lists them). The
compiler under test is ``$XAXC``, else the pinned Linux seed."""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

from xax_selfhost_diagnostics import decode_record

COMPILER = Path(__file__).resolve().parents[1]
FIXTURES = COMPILER / "tests/fixtures/foreign_edges"
EDGES = {  # store: (the request store its batch edits, the rule that rejects it)
    "jni-environment-read": ("bbc-android-arm64-jni", "MEMORY-PROVENANCE-PROVEN"),
    "jni-reference-forged": ("bbc-android-arm64-jni", "GRAPH-CALL-CONTRACT"),
    "jni-effect-dropped": ("bbc-android-arm64-jni", "RESOURCE-LINEAR-CONTINUATION"),
    "io-arguments-swapped": ("bbc-windows-x86_64-io", "INDIRECT-CALL-BOUNDED-CONTRACT"),
    "io-pointer-forged": ("bbc-windows-x86_64-io", "GRAPH-CALL-CONTRACT"),
    "io-android-arguments-swapped": ("bbc-android-arm64-io", "INDIRECT-CALL-BOUNDED-CONTRACT"),
    "io-android-pointer-forged": ("bbc-android-arm64-io", "GRAPH-CALL-CONTRACT"),
    "jio-host-as-method": ("bbc-android-arm64-jio", "GRAPH-CALL-CONTRACT"),
    "jio-effect-dropped": ("bbc-android-arm64-jio", "RESOURCE-LINEAR-CONTINUATION"),
}


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class ForeignEdgeRejections(unittest.TestCase):
    compiler = os.environ.get("XAXC", str(COMPILER / "bootstrap/seed/xaxc-linux-x86_64"))

    def rule(self, store: Path, record: Path) -> str:
        record.unlink(missing_ok=True)
        status = subprocess.run([self.compiler, "verify", str(store), str(record)], timeout=600).returncode
        self.assertEqual(status, 1)
        data = record.read_bytes()
        return decode_record([int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]).rule

    def test_stores(self):
        with tempfile.TemporaryDirectory() as directory:
            made, record = Path(directory) / "made.xax", Path(directory) / "record"
            for name, (base, rule) in EDGES.items():
                with self.subTest(store=name):
                    status = subprocess.run([self.compiler, "edit", str(COMPILER / f"integration/bfx/{base}.xax"),
                                             str(FIXTURES / f"{name}.batch"), str(made)], timeout=600).returncode
                    self.assertEqual(status, 0)
                    self.assertEqual(made.read_bytes(), (FIXTURES / f"{name}.xax").read_bytes())
                    self.assertEqual(self.rule(made, record), rule)

    def test_an_abi_the_compiler_does_not_admit(self):
        with tempfile.TemporaryDirectory() as directory:
            store = COMPILER / "bootstrap/evolution/native/0060/failure-unwinding-abi.xax"
            self.assertEqual(self.rule(store, Path(directory) / "record"), "FOREIGN-CALL-ABI")


if __name__ == "__main__":
    unittest.main()
