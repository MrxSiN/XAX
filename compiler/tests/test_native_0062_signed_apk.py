"""``xaxc build-signed`` writes a content digest over the whole APK (issue #564).

The module is a signed libxposed JVM module with one native library, so the library's size sets the APK's. Android
checks the digest at install time; the signature alone can be valid over a wrong digest, so both are checked here.
The compiler under test is ``$XAXC``, else the pinned Linux seed. The seeds of releases 0060 and 0061 write a wrong
digest past 4 MiB, so without ``XAXC`` the tests are not run until a seed of release 0062 is pinned.
"""

import os
import platform
import random
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "bootstrap/seed/xaxc-linux-x86_64"
FIRST_RELEASE = 62
MIB = 1 << 20


def pinned_release() -> int:
    lines = (ROOT / "bootstrap/RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


def signed_module(library: bytes):
    """The snapshot of a signed module that carries ``library``, its signing transport and its external inputs."""
    from blake3 import blake3

    from test_xax_build import android_signing_capability
    from test_xax_selfhost_android_jvm import _archive, _manifest, _module
    from xax_apk_signing import encode_private_signing_capability
    from xax_build import decode_snapshot, resolve_packages, snapshot_store

    signer = android_signing_capability()
    transport = encode_private_signing_capability(signer)
    dex = b"dex\n035\x00" + bytes(range(64))
    branding = _archive({"res/values/strings.xml": b"<strings/>", "AndroidManifest.xml": _manifest(), "resources.arsc": b"arsc"})
    inputs = (dex, library, branding, transport)
    reader = _module({"natives": [["Lorg/example/Policy;", "check", "(I)I"]], "fields": [["Lorg/example/State;", "count", "I"]],
                      "dex": [blake3(dex).hexdigest()], "libraries": {"lib/arm64-v8a/libpolicy.so": blake3(library).hexdigest()},
                      "branding": blake3(branding).hexdigest(), "signer": signer.identity_sha256})
    snapshot = decode_snapshot(reader.get(reader.root_cid), reader.get)
    objects = tuple(reader.objects())
    resolution = resolve_packages(reader.get(snapshot.request_root), objects, reader.get(snapshot.trust_policy_root), snapshot.resolver_identity,
                                  external_inputs={blake3(item).digest(): item for item in inputs})
    return snapshot_store(resolution, objects).data, transport, inputs


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class SignedApkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiler = os.environ.get("XAXC") or str(SEED)
        if "XAXC" not in os.environ and pinned_release() < FIRST_RELEASE:
            raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the fix of issue 564")

    def build_signed(self, snapshot, transport, inputs):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            paths = [directory / name for name in ("snapshot", "transport", *(f"input{index}" for index in range(len(inputs))))]
            for path, data in zip(paths, (snapshot, transport, *inputs)):
                path.write_bytes(data)
            artifact = directory / "artifact"
            status = subprocess.run([self.compiler, "build-signed", paths[0], artifact, directory / "provenance", *paths[1:]],
                                    timeout=120).returncode
            return status, artifact.read_bytes() if artifact.exists() else b""

    def test_the_digest_covers_the_whole_apk(self):
        from xax_apk_signing import inspect_apk_v2

        # one chunk; the central directory just before and just after 4 MiB; five chunks; more than 8 MiB
        for size in (4096, 4 * MIB - 20000, 4 * MIB - 17000, 4 * MIB, 5 * MIB + 1, 9 * MIB):
            with self.subTest(library=size):
                status, apk = self.build_signed(*signed_module(random.Random(size).randbytes(size)))
                self.assertEqual(status, 0)
                self.assertGreater(len(apk), size)
                found = inspect_apk_v2(apk)
                self.assertTrue(found.content_digest_valid)
                self.assertTrue(found.signature_valid)
                self.assertTrue(found.certificate_key_matches)

    def test_a_false_length_in_the_transport_is_rejected_at_once(self):
        snapshot, transport, inputs = signed_module(b"library")
        magic = transport.index(struct.pack("<I", 256))  # the modulus is the first field
        for length in (257 + len(transport), 1 << 24, 0xFFFFFFFF):
            with self.subTest(length=length):
                false = transport[:magic] + struct.pack("<I", length) + transport[magic + 4:]
                status, _record = self.build_signed(snapshot, false, inputs[:-1])
                self.assertEqual(status, 1)


if __name__ == "__main__":
    unittest.main()
