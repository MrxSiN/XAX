"""The program stores of release 0062 keep the verdicts that their README states (native compiler only).

The compiler under test is ``$XAXC``, else the pinned Linux seed. A seed of a release before 0062 does not have these
rules, so without ``XAXC`` the test is not run until such a seed is pinned."""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

from xax_selfhost_diagnostics import decode_record

BOOTSTRAP = Path(__file__).resolve().parents[1] / "bootstrap"
STORES = BOOTSTRAP / "evolution/native/0062"
VERDICTS = {  # store: the rule that rejects it, or None
    "stack-lifetime-paths-ok": None,
    "stack-lifetime-paths": "MEMORY-LIFETIME-EXPLICIT-END",
    "call-pass-through": "MEMORY-CALL-PASS-THROUGH",
}


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class Verdicts(unittest.TestCase):
    def test_stores(self):
        given = os.environ.get("XAXC")
        pinned = [line.split()[1] for line in (BOOTSTRAP / "RELEASES").read_text().splitlines() if line.startswith("validated ")]
        if not given and int(pinned[-1].split("-")[0]) < 62:
            self.skipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")
        compiler = given or str(BOOTSTRAP / "seed/xaxc-linux-x86_64")
        with tempfile.TemporaryDirectory() as directory:
            for name, rule in VERDICTS.items():
                with self.subTest(store=name):
                    record = Path(directory) / name
                    subprocess.run([compiler, "verify", str(STORES / f"{name}.xax"), str(record)], timeout=600, check=False)
                    data = record.read_bytes()
                    words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
                    self.assertEqual(decode_record(words).rule if words else None, rule)


if __name__ == "__main__":
    unittest.main()
