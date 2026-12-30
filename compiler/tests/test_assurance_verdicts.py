"""The verdicts tool of `compiler/assurance` (ADR-555): what it accepts, rejects, cannot read and leaves out. It needs
the Lean toolchain that `lean-toolchain` pins, already installed: without it every case is NOT RUN, and nothing is
downloaded. The translator's own cases are `XaxModel/TranslateExamples.lean`, checked by the same build."""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ASSURANCE = REPO / "compiler" / "assurance"
PIN = (ASSURANCE / "lean-toolchain").read_text().strip()
ELAN = shutil.which("elan") or shutil.which("elan", path=str(Path.home() / ".elan" / "bin"))
# listing does not install; running `lake` under a missing pin would
INSTALLED = ELAN is not None and PIN in subprocess.run([ELAN, "toolchain", "list"], capture_output=True, text=True).stdout.split()

ACCEPTED = REPO / "compiler" / "stdlib" / "xax.text.xax"
REJECTED = REPO / "compiler" / "tests" / "fixtures" / "declared_rejections" / "e003_MEMORY-WRITE-PERMISSION.xax"
UNKNOWN_OPERATION = REPO / "compiler" / "bootstrap" / "evolution" / "native" / "0060" / "checked-reject-unknown-96.xax"
PARTLY_OUTSIDE = REPO / "compiler" / "benchmarks" / "r6_xwc" / "xwc-gen1.xax"
# accepted callers, and callers of functions outside the subset
CALLS = REPO / "compiler" / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"


@unittest.skipUnless(INSTALLED, f"NOT RUN: the Lean toolchain {PIN} is not installed")
class VerdictsTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.scratch.cleanup)
        project = Path(cls.scratch.name) / "assurance"
        shutil.copytree(ASSURANCE, project, ignore=shutil.ignore_patterns(".lake"))
        build = subprocess.run([str(Path(ELAN).with_name("lake")), "build", "XaxModel", "verdicts"], cwd=project,
                               capture_output=True, text=True, timeout=900)
        if build.returncode:
            raise AssertionError(build.stdout + build.stderr)
        cls.tool = project / ".lake" / "build" / "bin" / "verdicts"

    def run_tool(self, *stores):
        done = subprocess.run([str(self.tool), *map(str, stores)], capture_output=True, text=True, timeout=600)
        return done.returncode, done.stdout

    def test_accepted(self):
        code, out = self.run_tool(ACCEPTED)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"accepted [1-9]\d* \([1-9]\d* of them load or store, \d+ call\), rejected 0, .*; unread 0")

    def test_a_rejected_function_fails_among_accepted_stores(self):
        code, out = self.run_tool(ACCEPTED, REJECTED)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"(?m)^rejected MEMORY-WRITE-PERMISSION [0-9a-f]{64} ")

    def test_a_function_that_cannot_be_read_fails(self):
        code, out = self.run_tool(ACCEPTED, UNKNOWN_OPERATION)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"(?m)^unread function operation 96: [0-9a-f]{64} ")

    def test_a_store_that_cannot_be_read_fails(self):
        cut = Path(self.scratch.name) / "cut.xax"
        cut.write_bytes(ACCEPTED.read_bytes()[:200])
        code, out = self.run_tool(ACCEPTED, cut)
        self.assertEqual(code, 1, out)
        self.assertIn("unread store", out)
        self.assertNotEqual(self.run_tool(cut.with_name("absent.xax"))[0], 0)
        self.assertEqual(self.run_tool()[0], 2)

    def test_functions_outside_the_subset_are_counted_per_reason(self):
        code, out = self.run_tool(PARTLY_OUTSIDE)
        self.assertEqual(code, 0, out)
        counted = [int(n) for n in re.findall(r"(?m)^outside (\d+) .+$", out)]
        total = int(re.search(r"outside the subset (\d+),", out).group(1))
        self.assertGreater(total, 0, out)
        self.assertEqual(sum(counted), total, out)

    def test_a_caller_counts_as_accepted_only_with_all_its_callees(self):
        code, out = self.run_tool(CALLS)
        self.assertEqual(code, 0, out)
        total, accepted, calling, rejected, outside, depending = map(int, re.search(
            r"functions (\d+): accepted (\d+) \(\d+ of them load or store, (\d+) call\), rejected (\d+), "
            r"outside the subset (\d+), depending on a function outside the subset (\d+);", out).groups())
        self.assertGreater(calling, 0, out)
        self.assertGreater(depending, 0, out)
        self.assertEqual(accepted + rejected + outside + depending, total, out)


if __name__ == "__main__":
    unittest.main()
