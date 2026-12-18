"""ADR-130 (OI-36): standard semantic library packages and the uniqcount application; #336 (ADR-464): instances are
native workspace transactions on the committed template stores in ``compiler/stdlib/``."""

from __future__ import annotations

import platform
import sys
import unittest

from xax_compiler import IntCompare, Kind, Operation, XaxError, heap_view_type, verify_object, x86_64_linux_exec_target
from xax_graph_builder import program_store
from xax_selfhost_stdlib import BYTES, MEM, SANDBOX_EXTENT, WORDS, checked_package, hashset_package, hashset_table_extent, random_package, sandbox_package, text_package, topk_package
from xax_structured import B1, B32, B64, Proc

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")
WINDOWS_X64 = sys.platform == "win32" and platform.machine().lower() in ("amd64", "x86_64")


# The package CIDs the retired Python construction (``reference/xax_stdlib.py``) gave every instance the tests and
# ``uniqcount`` build.  A package names its module and exports, so equal package CIDs mean equal instances.  The
# ``xax.text`` CIDs are the native template's since #447 added ``utf8_to_utf16`` and ``utf16_to_utf8`` to its exports.
PYTHON_PACKAGES = {
    (text_package, 64): "55d95aaf2f6061480b63dfa05b38f84001570dc26be653a859fce42e4e4a8f3a",
    (text_package, 128): "352fa0a93d56df73a1fd923becbeb8608ce8642e0cbe6b9c2b3d2941d2311180",
    (text_package, 1114112): "bf03626e9aef6322bc3d049e9244f3f1120f7bd8ed8d6cadb83307ea62e97ce4",
    (text_package, 32): "5b9a882e22b43545cb7c3a1aaebdcdf462f7409dc1bc8f65b1d37994c6f182d3",
    (hashset_package, 8): "6a6faeec9b1077ebe8acf5d92adb52769be60b01b7f4e37ddd654d64b89a3b16",
    (hashset_package, 16): "c768070ea964f7bae34c27f209f584c62b1f9d84b866ab059f79631018023aee",
    (hashset_package, 65536): "77ea0382493bcd8912896f723f882008d4448f9f2f161d28f39b6107e868ac6e",
}


class StandardLibraryTests(unittest.TestCase):
    def test_native_instances_are_the_python_instances(self):
        """#336: each instance the native transaction makes is byte-identical to the one Python built."""
        for (family, parameter), cid in PYTHON_PACKAGES.items():
            with self.subTest(family=family.__name__, parameter=parameter):
                library = family(parameter)
                self.assertEqual(library.package.cid.hex(), cid)
                objects = {item.cid: item for item in library.objects}
                self.assertEqual({item.cid for item in library.objects}, set(objects))
                for item in library.objects:
                    verify_object(item, objects.__getitem__)

    def test_packages_are_canonical_deterministic_and_instantiated(self):
        first, second = text_package(64), text_package(64)
        self.assertEqual(first.manifest(), second.manifest())
        self.assertNotEqual(first["format_u64"].cid, text_package(128)["format_u64"].cid)
        self.assertEqual(sorted(first.functions), ["find_digits", "format_u64", "parse_u64", "skip_spaces", "utf16_to_utf8", "utf8_to_utf16"])
        sets = hashset_package(8)
        objects = {item.cid: item for item in sets.objects}
        self.assertEqual(sets.package.kind, Kind.PACKAGE)
        for item in sets.objects:
            verify_object(item, objects.__getitem__)
        for bad in (0, 6, 1 << 29):
            with self.assertRaises(ValueError):
                hashset_package(bad)
        with self.assertRaises(ValueError):
            text_package(1 << 32)

    def test_call_with_another_instance_view_rejects(self):
        """An instance's view type is part of its interface: capacity 8 is not capacity 16."""
        small, large = hashset_package(8), hashset_package(16)
        view = heap_view_type(hashset_table_extent(16))
        proc = Proc((("key", B64), ("p", WORDS), ("v", view), ("m", MEM)))
        result, *views = proc.op(Operation.CALL_DIRECT, (proc["key"], proc["p"], proc["v"], proc["m"]), (B32, WORDS, view, MEM), entity=small["insert"])
        proc.ret(result, *views)
        entry = proc.function((B32, WORDS, view, MEM))
        with self.assertRaises(XaxError) as raised:
            program_store(entry, x86_64_linux_exec_target(), (*proc.graph.objects.values(), *small.objects, *large.objects))
        self.assertEqual(raised.exception.diagnostic.rule, "GRAPH-CALL-CONTRACT")

    def test_unused_exports_are_absent_from_the_application_store(self):
        from benchmarks.uniqcount import build_uniqcount

        program = build_uniqcount()
        stored = {item.cid for item in program.reader.objects()}
        text_in, text_out, sets = program.libraries
        self.assertNotIn(sets["contains"].cid, stored)
        self.assertNotIn(text_in["skip_spaces"].cid, stored)
        self.assertNotIn(text_out["parse_u64"].cid, stored)
        self.assertTrue(all(library.package.cid not in stored for library in program.libraries))
        self.assertTrue({sets["insert"].cid, text_in["find_digits"].cid, text_in["parse_u64"].cid, text_out["format_u64"].cid} <= stored)

    @unittest.skipUnless(LINUX_X86_64, "requires a Linux x86-64 host")
    def test_uniqcount_executes_against_reference(self):
        from benchmarks.uniqcount import CAPACITY, TABLE, build_uniqcount, reference_uniqcount
        from xax_linux import compile_linux_executable, run_linux_executable

        program = build_uniqcount()
        executable = compile_linux_executable(program.reader, program.entry.cid, program.target.cid)
        cases = (b"", b"1 2 3 2 1\n", b"a0b0c18446744073709551616 x 5,5;007 7", b"9" * 30, b"1" * (CAPACITY + 1), b" ".join(b"%d" % index for index in range(1, TABLE + 2)))
        for data in cases:
            completed = run_linux_executable(executable.data, stdin=data)
            self.assertEqual((completed.returncode, completed.stdout), reference_uniqcount(data), data[:40])

    def test_sandbox_instances(self):
        """#355 (ADR-465): an instance differs from another only in its filter's slot constants."""
        one, two = sandbox_package((1,)), sandbox_package((3, 1))
        self.assertEqual(two.parameters, {"allow": (1, 3, 231)})
        self.assertNotEqual(one["enter"].cid, two["enter"].cid)
        self.assertEqual(two.manifest(), sandbox_package((1, 3)).manifest())
        with self.assertRaises(ValueError):
            sandbox_package(range(64))

    @unittest.skipUnless(LINUX_X86_64, "requires a Linux x86-64 host")
    def test_sandbox_denies_calls_outside_its_set(self):
        """After ``enter``, close(99) fails with EPERM (exit 1) unless close is allowed (EBADF, exit 9)."""
        from xax_linux import compile_linux_executable, linux_api, run_linux_executable

        api, view = linux_api(), heap_view_type(SANDBOX_EXTENT)
        for allow, code in (((1,), 1), ((1, 3), 9)):
            with self.subTest(allow=allow):
                sandbox = sandbox_package(allow)
                proc = Proc((("proc", api.process_effect), ("fs", api.filesystem_effect), ("m", MEM)))
                raw, owner, effect = proc.op(Operation.CALL_FOREIGN, (proc.const(SANDBOX_EXTENT, B64), proc["m"]), (api.bytes_rw, api.heap_owner, MEM), entity=api.mmap_anonymous)
                p, v, m = proc.op(Operation.HEAP_VIEW, (raw, owner, effect), (BYTES, view, MEM), attributes=(SANDBOX_EXTENT, 1))
                status, p, v, m, proc["proc"] = proc.op(Operation.CALL_DIRECT, (p, v, m, proc["proc"]), (B64, BYTES, view, MEM, api.process_effect), entity=sandbox["enter"])
                result, proc["fs"] = proc.op(Operation.CALL_FOREIGN, (proc.const(99), proc["fs"]), (B64, api.filesystem_effect), entity=api.close)
                errno = proc.op1(Operation.INT_TRUNCATE, (proc.bin(Operation.SUB_WRAP, proc.const(0, B64), result, B64),), B32)
                exit_code = proc.bin(Operation.ADD_WRAP, errno, proc.op1(Operation.INT_TRUNCATE, (status,), B32))
                _unmapped, m = proc.op(Operation.CALL_FOREIGN, (p, v, m), (B64, MEM), entity=api.munmap_view(BYTES, SANDBOX_EXTENT))
                process = proc.op1(Operation.CALL_FOREIGN, (exit_code, proc["proc"]), api.process_effect, entity=api.exit_group)
                proc.ret(exit_code, process, proc["fs"], m)
                entry = proc.function((B32, api.process_effect, api.filesystem_effect, MEM))
                reader = program_store(entry, x86_64_linux_exec_target(), (*api.types, *proc.graph.objects.values(), *sandbox.objects))
                executable = compile_linux_executable(reader, entry.cid, x86_64_linux_exec_target().cid)
                self.assertEqual(run_linux_executable(executable.data).returncode, code)

    @unittest.skipUnless(LINUX_X86_64, "requires a Linux x86-64 host")
    def test_random_fill_and_zeroize(self):
        """#351: ``fill`` returns the extent and two runs differ; after ``zeroize`` every byte is 0."""
        from xax_linux import compile_linux_executable, linux_api, run_linux_executable

        extent = 32
        api, view, random = linux_api(), heap_view_type(extent), random_package(extent)
        proc = Proc((("proc", api.process_effect), ("fs", api.filesystem_effect), ("m", MEM)))
        raw, owner, effect = proc.op(Operation.CALL_FOREIGN, (proc.const(extent, B64), proc["m"]), (api.bytes_rw, api.heap_owner, MEM), entity=api.mmap_anonymous)
        p, v, m = proc.op(Operation.HEAP_VIEW, (raw, owner, effect), (BYTES, view, MEM), attributes=(extent, 1))
        count, p, v, m, proc["proc"] = proc.op(Operation.CALL_DIRECT, (p, v, m, proc["proc"]), (B64, BYTES, view, MEM, api.process_effect), entity=random["fill"])
        for step in ("filled", "zeroized"):
            _n, proc["fs"], m = proc.op(Operation.CALL_FOREIGN, (proc.const(1), proc.op1(Operation.POINTER_CAST, (p,), api.bytes_read), proc.const(extent, B64), proc["fs"], m), (B64, api.filesystem_effect, MEM), entity=api.write)
            if step == "filled":
                p, v, m = proc.op(Operation.CALL_DIRECT, (p, v, m), (BYTES, view, MEM), entity=random["zeroize"])
        exit_code = proc.op1(Operation.INT_TRUNCATE, (proc.bin(Operation.SUB_WRAP, count, proc.const(extent, B64), B64),), B32)
        _unmapped, m = proc.op(Operation.CALL_FOREIGN, (p, v, m), (B64, MEM), entity=api.munmap_view(BYTES, extent))
        process = proc.op1(Operation.CALL_FOREIGN, (exit_code, proc["proc"]), api.process_effect, entity=api.exit_group)
        proc.ret(exit_code, process, proc["fs"], m)
        entry = proc.function((B32, api.process_effect, api.filesystem_effect, MEM))
        reader = program_store(entry, x86_64_linux_exec_target(), (*api.types, *proc.graph.objects.values(), *random.objects))
        executable = compile_linux_executable(reader, entry.cid, x86_64_linux_exec_target().cid)
        runs = [run_linux_executable(executable.data) for _ in range(2)]
        for run in runs:
            self.assertEqual((run.returncode, len(run.stdout), run.stdout[extent:]), (0, 2 * extent, bytes(extent)))
        self.assertNotEqual(runs[0].stdout[:extent], runs[1].stdout[:extent])
        with self.assertRaisesRegex(ValueError, "RANDOM-EXTENT"):
            random_package(257)

    def test_checked_arithmetic_against_the_model(self):
        """#349: every function on every pair of 22 edge and random values, in the area's oracle (ADR-405 (4): the
        native reference executor where it runs, benchmarks/oracle_stdlib_checked_evidence.json)."""
        from pathlib import Path

        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_native_oracle import oracle_execute

        reader, library = checked_store()
        for name, model in CHECKED_MODEL.items():
            with self.subTest(name=name):
                for a in CHECKED_VALUES:
                    for b in CHECKED_VALUES:
                        self.assertEqual(oracle_execute(reader, library[name].cid, (a, b)), model(a, b), (name, a, b))

    @unittest.skipUnless(LINUX_X86_64, "requires a Linux x86-64 host")
    def test_checked_arithmetic_native(self):
        """#349: the x86-64 build agrees with the model, one program per function over 36 pairs: it exits 0 only when
        the folded results all match."""
        from xax_linux import compile_linux_executable, linux_api, run_linux_executable

        api, library = linux_api(), checked_package()
        for name, model in CHECKED_MODEL.items():
            proc = Proc((("proc", api.process_effect), ("fs", api.filesystem_effect), ("m", MEM)))
            proc.let("sum", B64, proc.const(0, B64))
            expected = 0
            for a in CHECKED_VALUES[::4]:
                for b in CHECKED_VALUES[1::4]:
                    want = model(a, b)
                    got = proc.op(Operation.CALL_DIRECT, (proc.const(a, B64), proc.const(b, B64)), (B64,) * len(want), entity=library[name])
                    for value, result in zip(got, want):
                        proc["sum"] = proc.bin(Operation.ADD_WRAP, proc.bin(Operation.MUL_WRAP, proc["sum"], proc.const(31, B64), B64), value, B64)
                        expected = (expected * 31 + result) % (1 << 64)
            proc.let("code", B32, proc.const(1))
            proc.if_(proc.cmp(IntCompare.EQ, proc["sum"], proc.const(expected, B64), B64), lambda q: q.__setitem__("code", q.const(0)))
            process = proc.op1(Operation.CALL_FOREIGN, (proc["code"], proc["proc"]), api.process_effect, entity=api.exit_group)
            proc.ret(proc["code"], process, proc["fs"], proc["m"])
            entry = proc.function((B32, api.process_effect, api.filesystem_effect, MEM))
            reader = program_store(entry, x86_64_linux_exec_target(), (*api.types, *proc.graph.objects.values(), *library.objects))
            with self.subTest(name=name):
                executable = compile_linux_executable(reader, entry.cid, x86_64_linux_exec_target().cid)
                self.assertEqual(run_linux_executable(executable.data).returncode, 0)

    def test_text_utf16_models(self):
        """#447: the models agree with Python's codecs on valid text, so the harness checks the instance against them."""
        for text in ("", "XAX", "\u00e9\u20ac\U0001f600\U0010ffff"):
            self.assertEqual(wtf8_to_utf16_model(text.encode(), 64)[1], text.encode("utf-16-le"))
            self.assertEqual(utf16_to_wtf8_model(text.encode("utf-16-le"), 64)[1], text.encode())

    @unittest.skipUnless(WINDOWS_X64, "requires a Windows x86-64 host")
    def test_text_utf16_conversion_native(self):
        """#447: utf8_to_utf16 and utf16_to_utf8 against the models, in a program the seed compiles and Windows runs."""
        import subprocess
        import tempfile
        from pathlib import Path

        from xax_pe import emit_pe_executable
        from xax_x86_64 import compile_native_bound_target

        reader, entry, target = utf16_harness()
        pe = emit_pe_executable(compile_native_bound_target(reader, entry.cid, target))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "xax_utf16.exe"
            path.write_bytes(pe)
            self.assertEqual(subprocess.run([str(path)], capture_output=True, timeout=60).returncode, 0)

    @unittest.skipUnless(WINDOWS_X64, "requires a Windows x86-64 host")
    def test_create_file_w_with_a_non_ansi_name(self):
        """#447: a UTF-8 name outside every ANSI code page, converted natively, names the file CreateFileW creates."""
        import subprocess
        import tempfile
        from pathlib import Path

        from xax_pe import emit_pe_executable
        from xax_x86_64 import compile_native_bound_target

        reader, entry, target = create_file_w_program()
        pe = emit_pe_executable(compile_native_bound_target(reader, entry.cid, target))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "xax_wide.exe"
            path.write_bytes(pe)
            self.assertEqual(subprocess.run([str(path)], cwd=directory, capture_output=True, timeout=60).returncode, 0)
            self.assertIn(WIDE_NAME, [item.name for item in Path(directory).iterdir()])

    def test_topk_selection(self):
        """#337 (ADR-466): the build parameters choose the implementation; what none admits is refused."""
        self.assertTrue(topk_package(1, 48).name.endswith(".heap"))
        self.assertTrue(topk_package(1024, 48, "size").name.endswith(".insertion"))
        self.assertEqual(topk_package(8, 48, "size").package.cid, topk_package(8, 48, "size").package.cid)
        for bad, rule in (((0, 48), "TOPK-K"), ((4, 44), "TOPK-EXTENT"), ((4, 48, "fast"), "TOPK-OBJECTIVE")):
            with self.assertRaisesRegex(ValueError, rule):
                topk_package(*bad)

    @unittest.skipUnless(LINUX_X86_64, "requires a Linux x86-64 host")
    def test_topk_against_the_model(self):
        """#337: both implementations against the contract: exhaustive for n <= 6 over {0, 1, 2, 2^64-1} and k in 1..7,
        then seeded random runs; the trap on n > extent/8 is the same in both; an off-by-one instance fails."""
        import itertools
        import random
        import struct

        values = (0, 1, 2, (1 << 64) - 1)
        exhaustive = [list(case) for n in range(7) for case in itertools.product(values, repeat=n)]
        for implementation in ("insertion", "heap"):
            for k in range(1, 8):
                with self.subTest(implementation=implementation, k=k):
                    self.assertEqual(*_run_topk(_topk_library(implementation, k, 48), k, 48, exhaustive))
        rng = random.Random(337)
        for implementation, k in itertools.product(("insertion", "heap"), (1, 8, 64)):
            cases = [[rng.choice((rng.getrandbits(64), rng.getrandbits(3))) for _ in range(rng.randrange(301))] for _ in range(100)]
            with self.subTest(implementation=implementation, k=k, random=True):
                self.assertEqual(*_run_topk(_topk_library(implementation, k, 2400), k, 2400, cases))
        traps = {implementation: _run_topk(_topk_library(implementation, 4, 48), 4, 48, [[1] * 7], raw=True) for implementation in ("insertion", "heap")}
        self.assertNotEqual(traps["insertion"].returncode, 0)
        self.assertEqual(traps["insertion"].stdout, b"")
        self.assertEqual((traps["heap"].returncode, traps["heap"].stdout), (traps["insertion"].returncode, b""))
        mutant = _topk_library("heap", 4, 48, k_node=3)
        got, want = _run_topk(mutant, 4, 48, exhaustive)
        self.assertNotEqual(got, want)


def checked_store():
    """(reader, library): the checked-arithmetic package in a store of its own, the corpus both oracles agree on."""
    from xax_compiler import StoreReader, write_store

    library = checked_package()
    return StoreReader(write_store(library.package.cid, library.objects)), library


def _signed(value):
    return value - (1 << 64) if value >> 63 else value


def _flag(exact, low, high):
    return (int(not low <= exact <= high),)


U64, S64 = (0, (1 << 64) - 1), (-(1 << 63), (1 << 63) - 1)
CHECKED_MODEL = {
    "add_overflows_u64": lambda a, b: _flag(a + b, *U64),
    "sub_overflows_u64": lambda a, b: _flag(a - b, *U64),
    "mul_overflows_u64": lambda a, b: _flag(a * b, *U64),
    "add_overflows_s64": lambda a, b: _flag(_signed(a) + _signed(b), *S64),
    "sub_overflows_s64": lambda a, b: _flag(_signed(a) - _signed(b), *S64),
    "add_sat_u64": lambda a, b: (min(a + b, U64[1]),),
    "sub_sat_u64": lambda a, b: (max(a - b, 0),),
    "add_sat_s64": lambda a, b: (min(max(_signed(a) + _signed(b), S64[0]), S64[1]) % (1 << 64),),
    "sub_sat_s64": lambda a, b: (min(max(_signed(a) - _signed(b), S64[0]), S64[1]) % (1 << 64),),
}
CHECKED_VALUES = (0, 1, 2, 3, 0xFFFFFFFF, 1 << 32, (1 << 63) - 1, 1 << 63, (1 << 63) + 1, (1 << 64) - 2, (1 << 64) - 1,
                  *(__import__("random").Random(349).getrandbits(64) for _ in range(11)))


SENTINEL = 0xA5A5A5A5A5A5A5A5


def _topk_library(implementation: str, k: int, extent: int, k_node: int | None = None):
    """An instance of one implementation regardless of the selection rule; ``k_node`` writes a wrong k into node 0."""
    import xax_selfhost_stdlib as stdlib

    family = stdlib._TOPK[implementation]
    if k_node is not None:
        family = stdlib._Family(family.name + "", family.parameters, family.template, family.extents,
                                {"topk": ((0, lambda v: k_node), (1, lambda v: v[1] // 8))})
    return stdlib._instance(family, (k, extent))


def _run_topk(library, k: int, extent: int, cases, raw: bool = False):
    """Runs a harness over ``cases`` (each a list of words); returns (output, model output) or the completed process."""
    import struct

    from xax_linux import compile_linux_executable, linux_api, run_linux_executable

    api, target = linux_api(), x86_64_linux_exec_target()
    data = b"".join(struct.pack(f"<{len(case) + 1}Q", len(case), *case) for case in cases)
    blob, vin, vout = (len(data) + 8191) & ~4095, heap_view_type(extent), heap_view_type(8 * k)
    read_words = topk_read_pointer()
    proc = Proc((("proc", api.process_effect), ("fs", api.filesystem_effect), ("m1", MEM), ("m2", MEM), ("m3", MEM), ("m4", MEM)))
    for memory, size, pointer, name in (("m1", blob, BYTES, "b"), ("m2", extent, WORDS, "i"), ("m3", 8 * k, WORDS, "o"), ("m4", 8 * (k + 1), BYTES, "w")):
        raw_pointer, owner, effect = proc.op(Operation.CALL_FOREIGN, (proc.const(size, B64), proc.drop(memory)), (api.bytes_rw, api.heap_owner, MEM), entity=api.mmap_anonymous)
        p, v, m = proc.op(Operation.HEAP_VIEW, (raw_pointer, owner, effect), (pointer, heap_view_type(size), MEM), attributes=(size, 1 if pointer is BYTES else 8))
        for suffix, value, type_ in (("p", p, pointer), ("v", v, heap_view_type(size)), ("m", m, MEM)):
            proc.let(name + suffix, type_, value)
    base = proc.op1(Operation.POINTER_ADDRESS, (proc["bp"],), B64, attributes=(1,))
    proc.let("total", B64, proc.const(0, B64))
    proc.let("go", B1, proc.const(1, B1))

    def read(p):
        window = p.op1(Operation.POINTER_REBASE, (p["bp"], p.bin(Operation.ADD_WRAP, base, p["total"], B64)), BYTES, attributes=(4096,))
        count, p["fs"], p["bm"] = p.op(Operation.CALL_FOREIGN, (p.const(0), window, p.const(4096, B64), p["fs"], p["bm"]), (B64, api.filesystem_effect, MEM), entity=api.read)
        p.if_(p.cmp(IntCompare.EQ, count, 0, B64), lambda q: q.__setitem__("go", q.const(0, B1)), lambda q: q.__setitem__("total", q.bin(Operation.ADD_WRAP, q["total"], count, B64)))

    going = lambda p: p.cmp(IntCompare.NE, p.widen(p["go"]), 0)  # noqa: E731
    proc.while_(going, read)

    def word(p, offset):
        value = p.const(0, B64)
        for index in range(8):
            byte, p["bm"] = p.op(Operation.CHECKED_LOAD_BITS_LE, (p["bp"], p.op1(Operation.INT_TRUNCATE, (p.bin(Operation.ADD_WRAP, offset, index, B64),), B32), p["bm"]), (api.b8, MEM), attributes=(1, 1))
            value = p.bin(Operation.BIT_OR, value, p.bin(Operation.MUL_WRAP, p.widen(byte, B64), 1 << 8 * index, B64), B64)
        return value

    def offset(p, index):
        return p.op1(Operation.INT_TRUNCATE, (p.bin(Operation.MUL_WRAP, index, 8, B64),), B32)

    def loop(p, name, limit, body):
        p.let(name, B64, p.const(0, B64))

        def step(q):
            body(q)
            q[name] = q.bin(Operation.ADD_WRAP, q[name], 1, B64)

        p.while_(lambda q: q.cmp(IntCompare.ULT, q[name], limit, B64), step)

    proc.let("pos", B64, proc.const(0, B64))

    def case(p):
        n = word(p, p["pos"])
        copied = p.const(extent // 8, B64)
        p.let("c", B64, n)
        p.if_(p.cmp(IntCompare.UGT, n, copied, B64), lambda q: q.__setitem__("c", copied))

        def copy(q):
            value = word(q, q.bin(Operation.ADD_WRAP, q["pos"], q.bin(Operation.MUL_WRAP, q.bin(Operation.ADD_WRAP, q["j"], 1, B64), 8, B64), B64))
            q["im"] = q.op1(Operation.CHECKED_STORE_BITS_LE, (q["ip"], offset(q, q["j"]), value, q["im"]), MEM, attributes=(8, 1))

        loop(p, "j", p["c"], copy)
        loop(p, "j2", k, lambda q: q.__setitem__("om", q.op1(Operation.CHECKED_STORE_BITS_LE, (q["op"], offset(q, q["j2"]), q.const(SENTINEL, B64), q["om"]), MEM, attributes=(8, 1))))
        reader = p.op1(Operation.POINTER_CAST, (p["ip"],), read_words)
        m, _reader, p["iv"], p["im"], p["op"], p["ov"], p["om"] = p.op(Operation.CALL_DIRECT, (n, reader, p["iv"], p["im"], p["op"], p["ov"], p["om"]), (B64, read_words, vin, MEM, WORDS, vout, MEM), entity=library["topk"])
        def put(q, at, value):
            for index in range(8):
                byte = q.op1(Operation.INT_TRUNCATE, (q.bin(Operation.UDIV, value, 1 << 8 * index, B64),), api.b8)
                q["wm"] = q.op1(Operation.CHECKED_STORE_BITS_LE, (q["wp"], q.op1(Operation.INT_TRUNCATE, (q.bin(Operation.ADD_WRAP, at, index, B64),), B32), byte, q["wm"]), MEM, attributes=(1, 1))

        put(p, p.const(0, B64), m)

        def out(q):
            value, q["om"] = q.op(Operation.CHECKED_LOAD_BITS_LE, (q["op"], offset(q, q["j3"]), q["om"]), (B64, MEM), attributes=(8, 1))
            put(q, q.bin(Operation.MUL_WRAP, q.bin(Operation.ADD_WRAP, q["j3"], 1, B64), 8, B64), value)

        loop(p, "j3", k, out)
        readable = p.op1(Operation.POINTER_CAST, (p["wp"],), api.bytes_read)
        _count, p["fs"], p["wm"] = p.op(Operation.CALL_FOREIGN, (p.const(1), readable, p.const(8 * (k + 1), B64), p["fs"], p["wm"]), (B64, api.filesystem_effect, MEM), entity=api.write)
        p["pos"] = p.bin(Operation.ADD_WRAP, p["pos"], p.bin(Operation.MUL_WRAP, p.bin(Operation.ADD_WRAP, n, 1, B64), 8, B64), B64)

    proc.while_(lambda p: p.cmp(IntCompare.ULT, p["pos"], p["total"], B64), case)
    for name, pointer, size in (("b", BYTES, blob), ("i", WORDS, extent), ("o", WORDS, 8 * k), ("w", BYTES, 8 * (k + 1))):
        _result, proc[name + "m"] = proc.op(Operation.CALL_FOREIGN, (proc[name + "p"], proc[name + "v"], proc[name + "m"]), (B64, MEM), entity=api.munmap_view(pointer, size))
    code = proc.const(0)
    process = proc.op1(Operation.CALL_FOREIGN, (code, proc["proc"]), api.process_effect, entity=api.exit_group)
    proc.ret(code, process, proc["fs"], proc["bm"], proc["im"], proc["om"], proc["wm"])
    entry = proc.function((B32, api.process_effect, api.filesystem_effect, MEM, MEM, MEM, MEM))
    reader = program_store(entry, target, (*api.types, read_words, *proc.graph.objects.values(), *library.objects))
    executable = compile_linux_executable(reader, entry.cid, target.cid)
    completed = run_linux_executable(executable.data, stdin=data, timeout=600)
    if raw:
        return completed
    want = b"".join(struct.pack(f"<{k + 1}Q", min(len(case), k), *sorted(case, reverse=True)[:k], *[SENTINEL] * (k - min(len(case), k))) for case in cases)
    return (completed.returncode, completed.stdout), (0, want)


def topk_read_pointer():
    from xax_compiler import Permission, pointer_type

    return pointer_type(B64, Permission.READ, 8, space=2)


INVALID, FULL = 0xFFFFFFFF, 0xFFFFFFFE


def wtf8_to_utf16_model(data: bytes, cap: int):
    """#447: UTF-8 extended to lone surrogates (WTF-8, ADR-472) -> UTF-16LE; an encoded surrogate pair is invalid."""
    try:
        text = data.decode("utf-8", "surrogatepass")
    except UnicodeDecodeError:
        return INVALID, b""
    if any("\ud800" <= x <= "\udbff" and "\udc00" <= y <= "\udfff" for x, y in zip(text, text[1:])):
        return INVALID, b""
    out = text.encode("utf-16-le", "surrogatepass")
    return (len(out), out) if len(out) <= cap else (FULL, b"")


def utf16_to_wtf8_model(data: bytes, cap: int):
    """#447: UTF-16LE (an odd byte count is invalid) -> WTF-8: pairs join, a lone surrogate keeps its three bytes."""
    if len(data) % 2:
        return INVALID, b""
    out = data.decode("utf-16-le", "surrogatepass").encode("utf-8", "surrogatepass")
    return (len(out), out) if len(out) <= cap else (FULL, b"")


UTF16_CASES = [
    ("utf8_to_utf16", x, cap) for x, cap in (
        (b"", 64), (b"XAX\x00", 64), ("\u00e9t\u00e9".encode(), 64), ("\u0928\u092e\u0938\u094d\u0924\u0947".encode(), 64),
        ("\U0001f600 \u20ac".encode(), 64), ("\U0010ffff".encode(), 64), (b"\xed\xa0\x80", 64), (b"a\xed\xb0\x80b", 64),
        (b"\xed\xa0\x80\xed\xb0\x80", 64), (b"\xc0\x80", 64), (b"\xe0\x9f\xbf", 64), (b"\xf0\x8f\xbf\xbf", 64),
        (b"\xf4\x90\x80\x80", 64), (b"\xf5\x80\x80\x80", 64), (b"\x80", 64), (b"\xe2\x82", 64), (b"\xe2\x28\xa1", 64),
        (b"abc", 6), (b"abc", 5), ("\U0001f600".encode(), 3), ("\U0001f600".encode(), 4))
] + [
    ("utf16_to_utf8", x, cap) for x, cap in (
        (b"", 64), ("A\u00e9\u20ac\U0001f600".encode("utf-16-le"), 64), (b"\x00\xd8", 64), (b"\x00\xdc\x00\xd8", 64),
        (b"\x00\xd8A\x00", 64), (b"\x3d\xd8\x00\xde", 64), (b"A", 64), ("\u20ac".encode("utf-16-le"), 3),
        ("\u20ac".encode("utf-16-le"), 2), ("\U0010ffff".encode("utf-16-le"), 4))
]


def utf16_harness():
    """#447: a Windows program that runs every UTF16_CASES case through the instance and exits with the number of
    mismatches against the models (result word and output bytes)."""
    from xax_compiler import x86_64_windows_pe_target
    from xax_graph_builder import GraphBuilder
    from xax_platform import win32_kernel32_api

    api, library, view = win32_kernel32_api(), text_package(64), heap_view_type(64)
    free = api.virtual_free_view(view, BYTES)
    graph = GraphBuilder()
    block = graph.block(api.process_effect, MEM, MEM)
    process, *memories = block.params
    views = []
    for memory in memories:
        raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 0), block.const(B64, 64), block.const(B32, 0x3000), block.const(B32, 4), memory),
                                      (api.heap_ptr_rw, api.heap_resource, MEM), entity=api.virtual_alloc)
        views.append(list(block.op(Operation.HEAP_VIEW, (raw, owner, memory), (BYTES, view, MEM), attributes=(64, 16))))
    (sp, so, sm), (dp, do, dm) = views
    wrong = block.const(B32, 0)

    def miss(value, want, width):
        nonlocal wrong
        differs = block.op1(Operation.INT_COMPARE, (value, block.const(width, want)), B1, attributes=(IntCompare.NE,))
        wrong = block.op1(Operation.ADD_WRAP, (wrong, block.op1(Operation.INT_ZERO_EXTEND, (differs,), B32)), B32)

    for name, data, cap in UTF16_CASES:
        result, out = (wtf8_to_utf16_model if name == "utf8_to_utf16" else utf16_to_wtf8_model)(data, cap)
        for index, byte in enumerate(data):
            sm = block.op1(Operation.CHECKED_STORE_BITS_LE, (sp, block.const(B32, index), block.const(api.b8, byte), sm), MEM, attributes=(1, 1))
        got, sp, so, sm, dp, do, dm = block.op(Operation.CALL_DIRECT, (block.const(B32, len(data)), block.const(B32, cap), sp, so, sm, dp, do, dm),
                                               (B32, BYTES, view, MEM, BYTES, view, MEM), entity=library[name])
        miss(got, result, B32)
        for index, byte in enumerate(out):
            value, dm = block.op(Operation.CHECKED_LOAD_BITS_LE, (dp, block.const(B32, index), dm), (api.b8, MEM), attributes=(1, 1))
            miss(value, byte, api.b8)
    for pointer, owner, memory in ((sp, so, sm), (dp, do, dm)):
        _freed, memory = block.op(Operation.CALL_FOREIGN, (pointer, block.const(B64, 0), block.const(B32, 0x8000), owner, memory), (B32, MEM), entity=free)
        memories.append(memory)
    process, = block.op(Operation.CALL_FOREIGN, (wrong, process), (api.process_effect,), entity=api.exit_process)
    block.ret(wrong, process, *memories[-2:])
    entry = graph.function((api.process_effect, MEM, MEM), (B32, api.process_effect, MEM, MEM))
    target = x86_64_windows_pe_target()
    return program_store(entry, target, (*api.types, *api.symbols, free, view, *graph.objects.values(), *library.objects)), entry, target


WIDE_NAME = "xax-\u00fc-\u20ac-\u0928\u092e-\U0001f600.txt"


def create_file_w_program():
    """#447: converts ``WIDE_NAME`` (UTF-8, NUL-terminated) with ``utf8_to_utf16`` and creates that file in the current
    directory with ``CreateFileW``; exits 0 when the conversion and the call succeed."""
    from xax_compiler import foreign_function_symbol, x86_64_windows_pe_target
    from xax_graph_builder import GraphBuilder
    from xax_platform import win32_kernel32_api

    api, library, view = win32_kernel32_api(), text_package(64), heap_view_type(64)
    free = api.virtual_free_view(view, BYTES)
    fs = api.filesystem_effect
    create = foreign_function_symbol(b"kernel32.dll", b"CreateFileW", (BYTES, B32, B32, B64, B32, B32, B64, fs, MEM), (B64, fs, MEM), abi=b"win64-c")
    close = foreign_function_symbol(b"kernel32.dll", b"CloseHandle", (B64, fs), (B32, fs), abi=b"win64-c")
    graph = GraphBuilder()
    block = graph.block(api.process_effect, fs, MEM, MEM)
    process, files, *memories = block.params
    views = []
    for memory in memories:
        raw, owner, memory = block.op(Operation.CALL_FOREIGN, (block.const(B64, 0), block.const(B64, 64), block.const(B32, 0x3000), block.const(B32, 4), memory),
                                      (api.heap_ptr_rw, api.heap_resource, MEM), entity=api.virtual_alloc)
        views.append(list(block.op(Operation.HEAP_VIEW, (raw, owner, memory), (BYTES, view, MEM), attributes=(64, 16))))
    (sp, so, sm), (dp, do, dm) = views
    name = WIDE_NAME.encode() + b"\x00"
    for index, byte in enumerate(name):
        sm = block.op1(Operation.CHECKED_STORE_BITS_LE, (sp, block.const(B32, index), block.const(api.b8, byte), sm), MEM, attributes=(1, 1))
    got, sp, so, sm, dp, do, dm = block.op(Operation.CALL_DIRECT, (block.const(B32, len(name)), block.const(B32, 64), sp, so, sm, dp, do, dm),
                                           (B32, BYTES, view, MEM, BYTES, view, MEM), entity=library["utf8_to_utf16"])
    # GENERIC_WRITE, no sharing, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL
    handle, files, dm = block.op(Operation.CALL_FOREIGN, (dp, block.const(B32, 0x40000000), block.const(B32, 0), block.const(B64, 0), block.const(B32, 2),
                                                          block.const(B32, 0x80), block.const(B64, 0), files, dm), (B64, fs, MEM), entity=create)
    closed, files = block.op(Operation.CALL_FOREIGN, (handle, files), (B32, fs), entity=close)
    wrong = block.op1(Operation.INT_ZERO_EXTEND, (block.op1(Operation.INT_COMPARE, (got, block.const(B32, len(name.decode().encode("utf-16-le")))), B1, attributes=(IntCompare.NE,)),), B32)
    wrong = block.op1(Operation.ADD_WRAP, (wrong, block.op1(Operation.INT_ZERO_EXTEND, (block.op1(Operation.INT_COMPARE, (closed, block.const(B32, 0)), B1, attributes=(IntCompare.EQ,)),), B32)), B32)
    released = []
    for pointer, owner, memory in ((sp, so, sm), (dp, do, dm)):
        _freed, memory = block.op(Operation.CALL_FOREIGN, (pointer, block.const(B64, 0), block.const(B32, 0x8000), owner, memory), (B32, MEM), entity=free)
        released.append(memory)
    process, = block.op(Operation.CALL_FOREIGN, (wrong, process), (api.process_effect,), entity=api.exit_process)
    block.ret(wrong, process, files, *released)
    entry = graph.function((api.process_effect, fs, MEM, MEM), (B32, api.process_effect, fs, MEM, MEM))
    target = x86_64_windows_pe_target()
    return program_store(entry, target, (*api.types, *api.symbols, free, view, create, close, *graph.objects.values(), *library.objects)), entry, target


if __name__ == "__main__":
    unittest.main()
