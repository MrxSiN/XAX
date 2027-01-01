"""A rejection fixture for each foreign edge of ``docs/TRUST_BOUNDARY.md`` that had none (row 22 of XAX#358).

Each store of ``fixtures/foreign_edges`` is one change to a BBC request store (the README there lists them). The
compiler under test is ``$XAXC``, else the pinned Linux seed."""

from __future__ import annotations

import os
import platform
import re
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

    def test_the_fixtures_that_the_trust_boundary_names(self):
        """Row 22: each edge of the table in docs/TRUST_BOUNDARY.md names rejection fixtures, and every name is a file
        that a test runs: declared_rejections (test_xax_selfhost_verify_exact), foreign_edges (here), native/0060
        (here and test_xax_foreign_boundary_verdicts), native/0062 entry-* (test_entry_signatures), CAP-IMPORT."""
        text = (COMPILER.parent / "docs/TRUST_BOUNDARY.md").read_text(encoding="utf-8")
        rows = [line.split("|")[1:-1] for line in text.split("## 2. Edges")[1].split("## 3.")[0].splitlines() if line.startswith("| ")]
        edges = {row[0].strip(): (row[1], row[-1]) for row in rows[1:] if "not a foreign edge" not in row[-1]}
        self.assertEqual(len(edges), 9)
        roots = {"declared_rejections/": "tests/fixtures/declared_rejections", "native/0060/": "bootstrap/evolution/native/0060",
                 "native/0062/": "bootstrap/evolution/native/0062", "foreign_edges/": "tests/fixtures/foreign_edges"}
        for edge, (checks, cell) in edges.items():
            with self.subTest(edge=edge):
                found, directory = 0, None
                for name in re.findall(r"`([^`]+)`|\b([a-z]\d{3}(?:-[a-z]\d{3})?|[a-z]+-\*)", cell):
                    name = name[0] or name[1]
                    root = next((key for key in roots if name.startswith(key)), None)
                    if root:
                        directory, name = COMPILER / roots[root], name[len(root):]
                    if name.startswith("test_"):  # a test file expects a record code that the row names
                        codes = re.findall(r"`((?:CAP|BOARD|RESOURCE)-[A-Z-]+)`", checks + cell)
                        source = (COMPILER / "tests" / name).read_text(encoding="utf-8")
                        self.assertTrue(any(code in source for code in codes), (name, codes))
                        found += 1
                    elif directory and name and name != "CAP-IMPORT" and not name[0].isupper():
                        first, _, last = name.partition("-")
                        span = [name]
                        if re.fullmatch(r"[a-z]\d{3}", first) and re.fullmatch(r"[a-z]\d{3}", last):
                            span = [f"{first[0]}{number:03}" for number in range(int(first[1:]), int(last[1:]) + 1)]
                        for item in span:
                            pattern = item if "*" in item else item + ("_*" if re.fullmatch(r"[a-z]\d{3}", item) else "")
                            self.assertTrue(list(directory.glob(pattern + ".xax")), f"{edge}: {item}")
                            found += 1
                self.assertTrue(found, edge)

    def test_an_abi_the_compiler_does_not_admit(self):
        with tempfile.TemporaryDirectory() as directory:
            store = COMPILER / "bootstrap/evolution/native/0060/failure-unwinding-abi.xax"
            self.assertEqual(self.rule(store, Path(directory) / "record"), "FOREIGN-CALL-ABI")


if __name__ == "__main__":
    unittest.main()
