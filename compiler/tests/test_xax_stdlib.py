"""ADR-130 (OI-36): standard semantic library packages and the uniqcount application; #336 (ADR-464): instances are
native workspace transactions on the committed template stores in ``compiler/stdlib/``."""

from __future__ import annotations

import platform
import sys
import unittest

from xax_compiler import Kind, Operation, XaxError, heap_view_type, verify_object, x86_64_linux_exec_target
from xax_graph_builder import program_store
from xax_selfhost_stdlib import BYTES, MEM, SANDBOX_EXTENT, WORDS, hashset_package, hashset_table_extent, sandbox_package, text_package
from xax_structured import B32, B64, Proc

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")


# The package CIDs the retired Python construction (``reference/xax_stdlib.py``) gave every instance the tests and
# ``uniqcount`` build.  A package names its module and exports, so equal package CIDs mean equal instances.
PYTHON_PACKAGES = {
    (text_package, 64): "3801715bd9ebc63cda194eb062c617be6922eea6f449e880a17b7c0e5ffc7241",
    (text_package, 128): "7e328cc78b43df72ecb8f52889c08cc8b880f8620e9da67372974d9137250c05",
    (text_package, 1114112): "ba35423d22fcd0d3455e3293dfac3dc5103bdd1cf8b819778e2c1f191f4fa61c",
    (text_package, 32): "a0967a5b6f07d851701c5dc87477672e829cc1a6f20241cf7daff615faf52480",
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
        self.assertEqual(sorted(first.functions), ["find_digits", "format_u64", "parse_u64", "skip_spaces"])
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


if __name__ == "__main__":
    unittest.main()
