"""``xax.parse.records`` and ``xax.parse.uints`` (ADR-553): run natively over a hostile corpus, against an independent model.

The compiler is ``$XAXC``, else the pinned Linux seed.
"""

import itertools
import os
import platform
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from xax_compiler import Kind, StoreReader

COMPILER = Path(__file__).resolve().parents[1]
STDLIB = COMPILER / "stdlib"
SEED = os.path.abspath(os.environ.get("XAXC") or COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
REQUEST = COMPILER / "bootstrap" / "evolution" / "request-tool" / "xax_request.xax"
REJECT = 2**64 - 1
EXTENT = 1 << 24  # the parser's input view
NUMBER = rb"(?:0|[1-9][0-9]*)"


def records(data):
    """The accepted entries of a record list, or None: tag | length << 8 | data offset << 32 for each record."""
    if not data:
        return None
    entries, at = [], 1
    for _ in range(data[0]):
        if len(data) - at < 3:
            return None
        tag, length = struct.unpack_from("<BH", data, at)
        if not (1 <= tag <= 3 and length <= 64 and length <= len(data) - at - 3):
            return None
        entries.append(tag | length << 8 | (at + 3) << 32)
        at += 3 + length
    return entries if at == len(data) else None


def uints(data):
    """The values of a list of unsigned decimals, or None."""
    if not re.fullmatch(rb"\[(?:%s(?:,%s)*)?\]" % (NUMBER, NUMBER), data):
        return None
    values = [int(v) for v in data[1:-1].split(b",")] if len(data) > 2 else []
    return values if len(values) <= 64 and all(v < 2**64 for v in values) else None


# The accepted language, case by case: the entries of the input, or None for a refusal.
STATED = {
    "records": (
        (b"", None),  # empty
        (b"\x00", []),
        (b"\x01\x01\x00\x00", [1 | 4 << 32]),
        (b"\x01\x03\x40\x00" + bytes(64), [3 | 64 << 8 | 4 << 32]),  # the longest record
        (b"\x01\x01\x41\x00" + bytes(65), None),  # oversized
        (b"\x01\x01\xff\xff", None),  # a length far past the input
        (b"\x01\x01\x02\x00a", None),  # truncated data
        (b"\x01\x01\x00", None),  # truncated header
        (b"\x02\x01\x00\x00", None),  # fewer records than the count
        (b"\x00\x00", None),  # a byte after the last record
        (b"\x01\x00\x00\x00", None),  # tag 0
        (b"\x01\x04\x00\x00", None),  # tag 4
    ),
    "uints": (
        (b"", None),  # empty
        (b"[]", []),
        (b"[0,10]", [0, 10]),
        (b"[18446744073709551615]", [2**64 - 1]),
        (b"[18446744073709551616]", None),  # overflow
        (b"[00]", None),  # overlong
        (b"[01]", None),
        (b"[0000000000000000000000001]", None),
        (b"[" + b",".join([b"1"] * 64) + b"]", [1] * 64),
        (b"[" + b",".join([b"1"] * 65) + b"]", None),  # oversized
        (b"[1", None),  # truncated
        (b"[1,]", None),
        (b"[1]]", None),
        (b"[ 1]", None),
        (b"[-1]", None),
    ),
}


def mutations(valid, alphabet, count, seed):
    """Seeded changes of valid inputs: cut, extend, replace, insert, remove, repeat."""
    r = random.Random(seed)
    for _ in range(count):
        data = bytearray(r.choice(valid))
        for _ in range(r.choice((1, 1, 1, 2, 3))):
            at = r.randrange(len(data) + 1)
            kind = r.randrange(6)
            if kind == 0:
                del data[at:]
            elif kind == 1:
                data += bytes(r.choice(alphabet) for _ in range(r.randrange(1, 4)))
            elif kind == 2 and at < len(data):
                data[at] = r.choice(alphabet)
            elif kind == 3:
                data.insert(at, r.choice(alphabet))
            elif kind == 4:
                del data[at : at + 1]
            else:
                data[at:at] = data[at : at + r.randrange(1, 8)]
        yield bytes(data)


def records_corpus():
    r = random.Random(1)

    def encode(lengths, tags=None, count=None):
        tags = tags or [r.randrange(1, 4) for _ in lengths]
        body = b"".join(struct.pack("<BH", t, n) + r.randbytes(n) for t, n in zip(tags, lengths))
        return bytes([len(lengths) if count is None else count]) + body

    # every string of at most 6 bytes over the bytes that mean something
    for size in range(7):
        yield from map(bytes, itertools.product((0, 1, 2, 3, 4, 64, 65, 255), repeat=size))
    valid = [encode([]), encode([0]), encode([64]), encode([1, 2, 3]), encode([0] * 255), encode([64] * 255), encode([5, 0, 64, 7])]
    yield from valid
    # each limit and one past it, with the bytes really present
    for length in (63, 64, 65, 255, 256, 320, 65535):
        yield encode([length])
        yield encode([3, length, 3])
    for tag in range(256):
        yield encode([2], tags=[tag])
    for count in range(256):
        yield encode([1, 1], count=count)
    for data in valid[1:4] + valid[-1:]:
        for cut in range(len(data)):
            yield data[:cut]
        yield data + b"\x00"
    yield from mutations(valid[:4] + valid[-1:], (0, 1, 2, 3, 4, 63, 64, 65, 128, 255), 20000, 2)


def uints_corpus():
    r = random.Random(3)
    for size in range(7):
        yield from map(bytes, itertools.product(b"[],019 -", repeat=size))
    top = 2**64 - 1
    edges = [0, 1, 9, 10, 99, 10**18, 10**19, top // 10, top // 10 + 1, top - 5, top - 1, top, top + 1, top + 5, top + 6,
             top // 10 * 10, (top // 10 + 1) * 10, 10**20 - 1, 10**20, 2**64 + 10**19, 2**128]
    for value in edges:
        yield b"[%d]" % value
        yield b"[1,%d,2]" % value
    for count in (1, 2, 63, 64, 65, 66, 200):
        yield b"[" + b",".join([b"7"] * count) + b"]"
        yield b"[" + b",".join([b"%d" % top] * count) + b"]"
    valid = [b"[]", b"[0]", b"[12,0,345]", b"[%d,1]" % top, b"[" + b",".join(b"%d" % r.getrandbits(r.randrange(1, 65)) for _ in range(64)) + b"]"]
    yield from valid
    for data in valid[1:4]:
        for cut in range(len(data)):
            yield data[:cut]
        yield data + b"]"
    yield from mutations(valid, b"[],0123456789 \t\n+-.e\x00\xff", 20000, 4)


def corpus_file(cases, trailer):
    """The harness's input: each case followed by 4 bytes that a parser reading past its input would take in."""
    out = bytearray()
    for case in cases:
        out += struct.pack("<I", len(case)) + case + trailer
    out += b"\xff\xff\xff\xff"
    assert len(out) <= EXTENT
    return bytes(out)


def expected(cases, model):
    out = bytearray()
    for case in cases:
        entries = model(case)
        out += struct.pack("<Q", REJECT) if entries is None else struct.pack("<%dQ" % (len(entries) + 1), len(entries), *entries)
    return bytes(out)


PARSERS = {
    # name: model, corpus, padding after each case, mutant batches the corpus must expose
    "records": (records, records_corpus, b"\x00\x01\x00\x00", ("trailing", "long")),
    "uints": (uints, uints_corpus, b"1]0]", ("overflow", "leading_zero")),
}


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ParserTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)

    def image(self, store):
        snapshot, image = self.directory / "snapshot.xax", self.directory / f"{store.stem}.bin"
        subprocess.run([SEED, "verify", store, self.directory / "record"], check=True)
        subprocess.run([SEED, "resolve", store, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, image, self.directory / "provenance"], check=True)
        image.chmod(0o755)
        return image

    def run_image(self, store, data):
        source = self.directory / "corpus"
        source.write_bytes(data)
        with source.open("rb") as stdin:
            return subprocess.run([self.image(store)], stdin=stdin, capture_output=True, timeout=300)

    def check(self, name):
        model, make, trailer, mutants = PARSERS[name]
        stem = f"xax.parse.{name}"
        harness = STDLIB / f"{stem}.harness.xax"
        made = self.directory / "made.xax"
        subprocess.run([SEED, "edit", REQUEST, STDLIB / f"{stem}.batch", made], check=True)
        self.assertEqual(made.read_bytes(), harness.read_bytes())
        for case, entries in STATED[name]:
            self.assertEqual(model(case), entries, case)
        cases = [case for case, _ in STATED[name]] + list(make())
        verdicts = [model(case) is not None for case in cases]
        self.assertGreater(sum(verdicts), 100)
        self.assertGreater(len(verdicts) - sum(verdicts), 10000)
        data, want = corpus_file(cases, trailer), expected(cases, model)
        run = self.run_image(harness, data)
        self.assertEqual(run.returncode, 0)  # 1: a range outside the input view was not refused
        self.assertEqual(len(run.stdout), len(want))
        self.assertTrue(run.stdout == want, "the parser and the model differ")  # the exact accept and reject sets
        for mutant in mutants:
            with self.subTest(mutant):
                store = self.directory / f"{mutant}.xax"
                subprocess.run([SEED, "edit", harness, STDLIB / f"{stem}.{mutant}.batch", store], check=True)
                run = self.run_image(store, data)
                self.assertFalse(run.returncode == 0 and run.stdout == want)

    def test_records(self):
        self.check("records")

    def test_uints(self):
        self.check("uints")

    def test_exports_are_the_harness_functions(self):
        for name in PARSERS:
            library, harness = ({item.cid for item in StoreReader((STDLIB / f"xax.parse.{name}{kind}.xax").read_bytes()).objects()
                                 if item.kind == Kind.FUNCTION} for kind in ("", ".harness"))
            self.assertEqual(len(library), 1)
            self.assertLess(library, harness)
            subprocess.run([SEED, "verify", STDLIB / f"xax.parse.{name}.xax", self.directory / "record"], check=True)


if __name__ == "__main__":
    unittest.main()
