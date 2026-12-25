"""The committed foreign-boundary stores keep their verdicts under the pinned seed (#358 row 22, ADR-514).

Each ``foreign-*`` store of ``bootstrap/evolution/native/0060`` passes a code pointer to or from code the verifier does
not see. A ``machine-only`` one passes a plain function and is accepted; every other passes a function that takes a
linear resource and is rejected.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from xax_selfhost_diagnostics import decode_record


class ForeignBoundaryVerdictTests(unittest.TestCase):
    def test_committed_stores(self):
        import xax_native
        from xax_native import bootstrap_dir

        if xax_native.native_host() is not None:
            self.skipTest(f"UNAVAILABLE: {xax_native.native_host()}")
        seed = bootstrap_dir() / ("windows/xaxc-windows-x86_64.exe" if sys.platform == "win32" else "seed/xaxc-linux-x86_64")
        stores = sorted((bootstrap_dir() / "evolution/native/0060").glob("foreign-*.xax"))
        self.assertEqual(len(stores), 16)
        with tempfile.TemporaryDirectory() as directory:
            record = Path(directory) / "record.bin"
            for store in stores:
                with self.subTest(store=store.name):
                    status = subprocess.run([str(seed), "verify", str(store), str(record)], capture_output=True, timeout=600).returncode
                    if "machine-only" in store.name:
                        self.assertEqual(status, 0)
                        continue
                    self.assertEqual(status, 1)
                    data = record.read_bytes()
                    words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
                    self.assertEqual(decode_record(words).rule, "FOREIGN-CALL-CODE-POINTER")


if __name__ == "__main__":
    unittest.main()
