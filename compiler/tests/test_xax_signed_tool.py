"""The release signature check as an XAX program (``bootstrap/signature-tool``, ADR-533, issue #354).

The signer is OpenSSH's ``ssh-keygen -Y sign`` with keys made here and thrown away, so it shares no code with the
checker.  The owner's key is not used: the only real signature is the committed one, read with the committed
``allowed_signers``.
"""

from __future__ import annotations

import base64
import platform
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BOOTSTRAP = Path(__file__).resolve().parents[1] / "bootstrap"
TOOL = BOOTSTRAP / "signature-tool"
SIGNERS = BOOTSTRAP / "signing" / "allowed_signers"
SEED = BOOTSTRAP / "seed" / "xaxc-linux-x86_64"
LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")

GOOD, REJECTED, UNSIGNED, FAILED, NOT_AN_EXTENSION = 0, 1, 2, 3, 4
FIRST = b"# a record\nvalidated 0001 evidence=11\n"
RELEASES = FIRST + b"candidate 0002 x=22\nvalidated 0002 evidence=33\n"


@unittest.skipUnless(LINUX_X86_64, "NOT RUN: Linux x86-64 seed")
@unittest.skipUnless(shutil.which("ssh-keygen"), "NOT RUN: no ssh-keygen to sign the fixtures")
class SignedToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.work = work = Path(cls.directory.name)
        subprocess.run([str(SEED), "resolve", str(TOOL / "xax_signed.xax"), str(work / "tool.xax")], check=True)
        subprocess.run([str(SEED), "build", str(work / "tool.xax"), str(work / "xax_signed"), str(work / "provenance")], check=True)
        (work / "xax_signed").chmod(0o755)
        cls.tool = work / "xax_signed"
        for name, kind in (("key", "ed25519"), ("other", "ed25519"), ("rsa", "rsa")):
            subprocess.run(["ssh-keygen", "-q", "-t", kind, "-N", "", "-C", name, "-f", str(work / name)], check=True)
        cls.public = {name: " ".join((work / f"{name}.pub").read_text().split()[:2]) for name in ("key", "other")}
        cls.signers = f"release@xax {cls.public['key']} test only\n".encode()

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def sign(self, message: bytes, key: str = "key", namespace: str = "xax-release", *options: str) -> bytes:
        return subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(self.work / key), "-n", namespace, *options],
                              input=message, capture_output=True, check=True).stdout

    def check(self, releases: bytes | None, signatures: dict, signers: bytes | None = None, held: bytes | None = None) -> int:
        """The tool's exit status for a bootstrap directory holding ``releases`` and ``signatures``; ``held`` is the
        record the consumer already has (third argument)."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "signing").mkdir()
            if releases is not None:
                (root / "RELEASES").write_bytes(releases)
            for name, value in signatures.items():
                (root / "signing" / f"{name}.sig").write_bytes(value)
            signers = self.signers if signers is None else signers
            if signers:
                (root / "signers").write_bytes(signers)
            command = [str(self.tool), str(root), str(root / "signers")]
            if held is not None:
                (root / "held").write_bytes(held)
                command.append(str(root / "held"))
            return subprocess.run(command, capture_output=True, timeout=120, check=False).returncode

    def test_the_latest_release_is_signed(self):
        self.assertEqual(self.check(RELEASES, {"0001": self.sign(FIRST), "0002": self.sign(RELEASES)}), GOOD)
        self.assertEqual(self.check(RELEASES, {"0002": self.sign(RELEASES)}), GOOD)
        # lines after the last validated line (a new candidate) are outside the signed prefix
        self.assertEqual(self.check(RELEASES + b"candidate 0003 x=44\n", {"0002": self.sign(RELEASES)}), GOOD)

    def test_a_consumer_takes_the_record_it_holds_or_a_later_one(self):
        signed = {"0001": self.sign(FIRST), "0002": self.sign(RELEASES)}
        for held in (FIRST, RELEASES, FIRST + b"candidate 0002 x=22\n"):
            self.assertEqual(self.check(RELEASES, signed, held=held), GOOD, held)
        later = RELEASES + b"validated 0003 evidence=44\n"
        self.assertEqual(self.check(later, {"0003": self.sign(later)}, held=RELEASES), GOOD)

    def test_a_consumer_refuses_an_older_or_different_record(self):
        first = {"0001": self.sign(FIRST)}
        # older than the record held, with its own good signature
        self.assertEqual(self.check(FIRST, first, held=RELEASES), NOT_AN_EXTENSION)
        # as long as the record held or longer, but another history
        for held in (RELEASES.replace(b"x=22", b"x=23"), RELEASES.replace(b"evidence=11", b"evidence=12")[:len(FIRST)],
                     b"v", RELEASES + b"\0"):
            expected = GOOD if RELEASES.startswith(held) else NOT_AN_EXTENSION
            self.assertEqual(self.check(RELEASES, {"0002": self.sign(RELEASES)}, held=held), expected, held)

    def test_a_consumer_refuses_an_unsigned_or_altered_record(self):
        first, good = self.sign(FIRST), self.sign(RELEASES)
        self.assertEqual(self.check(RELEASES, {"0001": first}, held=FIRST), UNSIGNED)
        self.assertEqual(self.check(RELEASES, {}, held=FIRST), REJECTED)
        self.assertEqual(self.check(RELEASES.replace(b"x=22", b"x=23"), {"0002": good}, held=FIRST), REJECTED)
        self.assertEqual(self.check(RELEASES, {"0002": self.sign(RELEASES, "other")}, held=FIRST), REJECTED)

    def test_the_whole_held_record_is_compared(self):
        """Every byte counts, lines after the signed one included, up to the size limit."""
        tail = RELEASES + b"candidate 0003 x=44\n"
        signed = {"0002": self.sign(RELEASES)}
        self.assertEqual(self.check(tail, signed, held=tail), GOOD)
        line = b"validated 0001 evidence=11\n"
        long = b"#" * (262144 - len(line) - 1) + b"\n" + line
        for record, signatures in ((tail, signed), (long, {"0001": self.sign(long)})):
            for held in (record[:1], record[:-1], record):
                self.assertEqual(self.check(record, signatures, held=held), GOOD, (len(record), len(held)))
            for at in (0, len(record) - 2, len(record) - 1):
                held = bytearray(record)
                held[at] ^= 1
                self.assertEqual(self.check(record, signatures, held=bytes(held)), NOT_AN_EXTENSION, (len(record), at))
        self.assertEqual(self.check(long, {"0001": self.sign(long)}, held=long + b"\n"), FAILED)

    def test_an_empty_or_unreadable_held_record_is_refused(self):
        signed = {"0002": self.sign(RELEASES)}
        self.assertEqual(self.check(RELEASES, signed, held=b""), FAILED)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "signing").mkdir()
            (root / "RELEASES").write_bytes(RELEASES)
            (root / "signing" / "0002.sig").write_bytes(signed["0002"])
            (root / "signers").write_bytes(self.signers)
            run = lambda *extra: subprocess.run([str(self.tool), str(root), str(root / "signers"), *extra],
                                                capture_output=True, timeout=120, check=False).returncode
            self.assertEqual(run(), GOOD)
            self.assertEqual(run(str(root / "absent")), FAILED)
            self.assertEqual(run("x" * 4000), FAILED)
            self.assertEqual(run("x" * 130000), FAILED)
            self.assertEqual(run(str(root)), FAILED)
            self.assertEqual(run(str(root / "signers"), "more"), FAILED)

    def test_the_latest_release_is_not_signed_yet(self):
        self.assertEqual(self.check(RELEASES, {"0001": self.sign(FIRST)}), UNSIGNED)

    def test_no_signature_at_all_is_rejected(self):
        self.assertEqual(self.check(RELEASES, {}), REJECTED)
        self.assertEqual(self.check(b"# nothing validated\n", {"0001": self.sign(FIRST)}), REJECTED)
        self.assertEqual(self.check(RELEASES, {"0003": self.sign(RELEASES)}), REJECTED)

    def test_a_changed_record_is_rejected(self):
        good, first = self.sign(RELEASES), self.sign(FIRST)
        for changed in (RELEASES.replace(b"x=22", b"x=23"), RELEASES.replace(b"# a", b"# b"),
                        RELEASES.replace(b"evidence=33", b"evidence=34"), b"\n" + RELEASES,
                        RELEASES.replace(b"candidate 0002 x=22\n", b"")):
            self.assertEqual(self.check(changed, {"0002": good}), REJECTED, changed)
        # the latest release is unsigned, and the signed one before it was changed
        self.assertEqual(self.check(RELEASES.replace(b"evidence=11", b"evidence=12"), {"0001": first}), REJECTED)
        # a second line for a signed release, appended: the prefix through it is not what was signed
        self.assertEqual(self.check(RELEASES + b"candidate 0001 x=55\nvalidated 0001 evidence=11\n", {"0001": first, "0002": good}), REJECTED)
        # an older release's signature under the newer name
        self.assertEqual(self.check(RELEASES, {"0002": first}), REJECTED)

    def test_the_wrong_signer_is_rejected(self):
        self.assertEqual(self.check(RELEASES, {"0002": self.sign(RELEASES, "other")}), REJECTED)
        self.assertEqual(self.check(RELEASES, {"0002": self.sign(RELEASES, "rsa")}), REJECTED)
        self.assertEqual(self.check(RELEASES, {"0002": self.sign(RELEASES, "key", "file")}), REJECTED)
        self.assertEqual(self.check(RELEASES, {"0002": self.sign(RELEASES, "key", "xax-release", "-O", "hashalg=sha256")}), REJECTED)
        # a bad newest signature is not passed over for an older good one
        self.assertEqual(self.check(RELEASES, {"0001": self.sign(FIRST), "0002": self.sign(RELEASES, "other")}), REJECTED)

    def test_the_signers_file(self):
        good = {"0002": self.sign(RELEASES)}
        key, other = self.public["key"], self.public["other"]
        for signers, status in (
                (f"release@xax {key}\n", GOOD), (f"release@xax {key}", GOOD),
                (f"# keys\n\nrelease@xax {other} old\nrelease@xax {key} new\n", GOOD),
                (f"release@xax {other}\n", REJECTED), (f"someone@xax {key}\n", REJECTED),
                (f"release@xax namespaces=\"xax-release\" {key}\n", REJECTED), (f"# release@xax {key}\n", REJECTED),
                (f"release@xax {key}A\n", REJECTED), (f"release@xax {key[:-1]}\n", REJECTED), ("\n", REJECTED)):
            self.assertEqual(self.check(RELEASES, good, signers.encode()), status, signers)
        self.assertEqual(self.check(RELEASES, good, b""), FAILED)  # no file
        self.assertEqual(self.check(RELEASES, good, b"#" * 65537), FAILED)

    def test_a_malformed_signature_is_rejected(self):
        good = self.sign(RELEASES)
        blob = base64.b64decode("".join(good.decode().split("\n")[1:-2]))

        def armor(data: bytes) -> bytes:
            text = base64.b64encode(data).decode()
            rows = "".join(text[i:i + 70] + "\n" for i in range(0, len(text), 70))
            return f"-----BEGIN SSH SIGNATURE-----\n{rows}-----END SSH SIGNATURE-----\n".encode()

        self.assertEqual(armor(blob), good)
        for bad in (b"", b"\n", b"x" * 100, good[:-1], good + b"\n", good + good, good.replace(b"\n", b"\r\n"),
                    good.replace(b"BEGIN", b"BEGUN"), good.replace(b"END SSH", b"END PGP"), good.replace(b"\n-----END", b"-----END"),
                    good.replace(b"==", b"A="),
                    good.replace(b"==", b"==="), armor(blob[:-1]), armor(blob + b"\0"), armor(blob[:117]), b"#" * 4096):
            self.assertEqual(self.check(RELEASES, {"0002": bad}), REJECTED, bad[:60])
        self.assertEqual(self.check(RELEASES, {"0002": b"#" * 4097}), FAILED)
        # S + L: the same signature in a non-canonical form
        order = 2**252 + 27742317777372353535851937790883648493
        s = int.from_bytes(blob[-32:], "little") + order
        self.assertEqual(self.check(RELEASES, {"0002": armor(blob[:-32] + s.to_bytes(32, "little"))}), REJECTED)
        # one changed bit in every byte of the decoded signature
        for at in range(len(blob)):
            changed = bytearray(blob)
            changed[at] ^= 1 << (at % 8)
            self.assertEqual(self.check(RELEASES, {"0002": armor(bytes(changed))}), REJECTED, at)

    def test_random_changes_never_pass(self):
        rng = random.Random(354)
        good = self.sign(RELEASES)
        for trial in range(400):
            releases, signature = bytearray(RELEASES), bytearray(good)
            target = releases if trial % 2 else signature
            for _ in range(rng.randint(1, 3)):
                kind, at = rng.randrange(3), rng.randrange(len(target))
                if kind == 0:
                    target[at] = rng.randrange(256)
                elif kind == 1:
                    del target[at]
                else:
                    target.insert(at, rng.randrange(256))
            if bytes(releases) == RELEASES and bytes(signature) == good:
                continue
            status = self.check(bytes(releases), {"0002": bytes(signature)})
            if status == GOOD:  # only when every change to the record is after the signed line
                self.assertTrue(bytes(releases).startswith(RELEASES) and bytes(signature) == good, (trial, bytes(releases), bytes(signature)))
            else:
                self.assertIn(status, (REJECTED, FAILED), trial)

    def test_malformed_records(self):
        signature = self.sign(FIRST)
        for releases in (RELEASES[:-1], FIRST + b"validated\n", FIRST + b"validated0003 x\n", FIRST + b"validatex 0003 x\n",
                         FIRST + b"validated 0003\n", FIRST + b"validated ../0001 x\n", FIRST + b"validated  x\n",
                         FIRST + b"validated " + b"9" * 33 + b" x\n"):
            self.assertEqual(self.check(releases, {"0001": signature}), REJECTED, releases[-30:])
        for releases in (None, b""):
            self.assertEqual(self.check(releases, {"0001": signature}), FAILED)

    def test_lengths(self):
        """SHA-512 padding boundaries, records longer than the driver's own verifier hashes, and the size limit."""
        line = b"validated 0001 evidence=11\n"
        for size in (111, 112, 127, 128, 129, 239, 240, 4096, 65536, 65537, 262144, 262145):
            releases = b"#" * (size - len(line) - 1) + b"\n" + line
            self.assertEqual(len(releases), size)
            status = FAILED if size > 262144 else GOOD
            self.assertEqual(self.check(releases, {"0001": self.sign(releases)}), status, size)
        # a long record leaves the hash buffer used far past the verifier's words; the verdict must not depend on it
        releases = b"#" * (262144 - len(line) - 1) + b"\n" + line
        self.assertEqual(self.check(releases, {"0001": self.sign(releases, "other")}), REJECTED)
        self.assertEqual(self.check(b"!" + releases[1:], {"0001": self.sign(releases)}), REJECTED)

    def test_the_committed_signature(self):
        """0059 is the signature the owner made (ADR-491); the committed record has releases after it."""
        releases = (BOOTSTRAP / "RELEASES").read_bytes()
        signature = (BOOTSTRAP / "signing" / "0059.sig").read_bytes()
        signers = SIGNERS.read_bytes()
        end = releases.index(b"\n", releases.index(b"\nvalidated 0059 ") + 1) + 1
        self.assertEqual(self.check(releases[:end], {"0059": signature}, signers), GOOD)
        self.assertEqual(self.check(releases[:end].replace(b"0059", b"0058", 1), {"0059": signature}, signers), REJECTED)
        last = [row.split()[1].decode() for row in releases.split(b"\n") if row.startswith(b"validated ")][-1]
        done = subprocess.run([str(self.tool), str(BOOTSTRAP), str(SIGNERS)], capture_output=True, timeout=120, check=False)
        self.assertEqual(done.returncode, GOOD if (BOOTSTRAP / "signing" / f"{last}.sig").exists() else UNSIGNED)

    def test_a_producer_signature_of_an_artifact(self):
        """ADR-555, the ``SECURITY.md`` recipe on a built artifact: only the unchanged artifact with the producer's
        signature passes."""
        artifact = self.tool.read_bytes()
        (self.work / "producers").write_text(f"producer {self.public['key']}\n")

        def verify(data: bytes, signature: bytes | None) -> int:
            if signature is not None:
                (self.work / "artifact.sig").write_bytes(signature)
            else:
                (self.work / "artifact.sig").unlink(missing_ok=True)
            return subprocess.run(["ssh-keygen", "-q", "-Y", "verify", "-f", str(self.work / "producers"), "-I", "producer",
                                   "-n", "xax-product", "-s", str(self.work / "artifact.sig")],
                                  input=data, capture_output=True, check=False).returncode

        good = self.sign(artifact, namespace="xax-product")
        self.assertEqual(verify(artifact, good), 0)
        for data, signature in ((artifact + b"\0", good), (artifact[:-1], good), (artifact, None),
                                (artifact, self.sign(artifact, "other", "xax-product")),
                                (artifact, self.sign(artifact))):  # the release namespace
            self.assertNotEqual(verify(data, signature), 0)

    def rotate(self, change=None) -> subprocess.CompletedProcess:
        """``rotate.sh signed`` in a copy of the files it reads, after ``change(bootstrap)``."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("RELEASES", "POLICY", "evolution/LEDGER", "seed/rotate.sh", "seed/xaxc-linux-x86_64",
                         "seed/rotate-tool/xax_rotate.xax", "windows/xaxc-windows-x86_64.exe", "signature-tool/xax_signed.xax",
                         "signing/allowed_signers", *(f"signing/{path.name}" for path in (BOOTSTRAP / "signing").glob("*.sig"))):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(BOOTSTRAP / name, root / name)
            if change:
                change(root)
            return subprocess.run(["sh", str(root / "seed" / "rotate.sh"), "signed"], capture_output=True, text=True, timeout=600, check=False)

    def test_rotate_sh(self):
        """The committed tree: 0 or 2 (said aloud), and a clear failure for a changed record or seed."""
        done = self.rotate()
        self.assertIn(done.returncode, (GOOD, UNSIGNED), done.stderr)
        self.assertIn("NOT SIGNED YET" if done.returncode else "signature verifies", done.stderr)

        def record(root):
            path = root / "RELEASES"
            path.write_bytes(path.read_bytes().replace(b"validated 0059 evidence=", b"validated 0059 evidence=0"))

        def seed(root):
            with (root / "seed" / "xaxc-linux-x86_64").open("ab") as handle:
                handle.write(b"\0")

        def candidate(root):
            seed(root)
            with (root / "RELEASES").open("ab") as handle:
                handle.write(b"candidate 9999 ledger=x\n")

        for change, message in ((record, "release signature check FAILED"), (seed, "not the pinned release")):
            done = self.rotate(change)
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn(message, done.stderr)
        done = self.rotate(candidate)
        self.assertIn(done.returncode, (GOOD, UNSIGNED), done.stderr)
        self.assertIn("a candidate is open", done.stderr)


if __name__ == "__main__":
    unittest.main()
