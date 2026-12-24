"""S10 (ADR-264, ADR-265): the compiler driver is one XAX program that does its own I/O and owns its memory.

The driver reads a program store and a target-package store from files, decides the container, every object's
CID, and every graph's syntax with the XAX decoders, builds the backend's object table, lowers with the XAX x86-64
backend, and writes the image (or the first rejection's diagnostic record) to a file.  Differential: on every
committed store its output equals ``compile_x86_64_views`` (code bytes, or the exact ``Diagnostic``); mutated
stores reject with the bootstrap's container and envelope diagnostics and the graph decoder's; the driver lowers
its own store to its own image (a component fixed point).  S10e (ADR-266): the driver verifies the store semantically
with the XAX typing, store-verifier, CFG, and facts programs over inputs it builds itself
(``xax_selfhost_semantic``): a store ``verify_store`` rejects never yields an image.  S11 (ADR-267): the driver is a
standalone ELF64 executable (its entry is the process entry, argv gives the paths, ``exit_group`` the status); every
run below is a real process, and the executable rebuilds itself through three generations byte for byte.
"""

from __future__ import annotations

import glob
import os
import platform
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_selfhost_diagnostics import decode_record

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")
BOOTSTRAP = Path(__file__).resolve().parents[1] / "bootstrap"


def _entry(reader):
    module = next(item for item in reader.objects() if item.kind == X.Kind.MODULE)
    return next(reader.get(cid) for cid in module.references if reader.get(cid).kind == X.Kind.FUNCTION)


def _reference(data: bytes, target) -> tuple[str, object]:
    """``compile_x86_64_views``'s outcome for the store bytes ``data``."""
    from xax_x86_64_views import compile_x86_64_views

    try:
        reader = X.StoreReader(data)
        return "image", compile_x86_64_views(reader, _entry(reader).cid, target, backend="python").code
    except X.XaxError as error:
        return "rejected", error.diagnostic


def _lists_growable_operations(data: bytes) -> bool:
    """The store holds a target whose supported operations include ``growable.load.bits.le`` or
    ``growable.store.bits.le`` (77, 78; ADR-371)."""
    reader = X.StoreReader(data)
    for item in reader.objects():
        if item.kind == X.Kind.TARGET:
            try:
                operations = getattr(X.decode_native_target(item), "supported_operations", ())
            except X.XaxError:
                continue
            if {77, 78} & set(operations):
                return True
    return False


# The largest store file the frozen driver reads: its 64 MiB view (ADR-319) less 128 reserved bytes, as its own
# diagnostic states. The production driver reads 256 MiB (ADR-370).
FROZEN_DRIVER_FILE_LIMIT = (1 << 26) - 128


def _bootstrap_store_outcome(data: bytes):
    """The bootstrap container parser and object decoder (the XAX decoder unloaded): None, or the first diagnostic in
    the order the driver decides (the container, then each object in store order)."""
    saved = X._NATIVE_DECODER, X._DECODER_ATTEMPTED
    X._NATIVE_DECODER, X._DECODER_ATTEMPTED = None, True
    try:
        reader = X.StoreReader(data)
        for cid in reader.object_cids:
            reader.get(cid)
        return None
    except X.XaxError as error:
        return error.diagnostic
    finally:
        X._NATIVE_DECODER, X._DECODER_ATTEMPTED = saved


@unittest.skipUnless(LINUX_X86_64, "UNAVAILABLE: the driver image runs on Linux x86-64 only")
class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from xax_selfhost_driver import NativeDriver, load_driver_program, target_package
        from xax_x86_64_views import compile_x86_64_views

        reader, function = load_driver_program()
        cls.driver_reader, cls.driver_function = reader, function
        cls.exec_target = X.x86_64_views_exec_target()
        cls.image = compile_x86_64_views(reader, function.cid, cls.exec_target, backend="xax")
        cls.driver = NativeDriver(cls.image)
        cls.directory = tempfile.mkdtemp()
        cls.targets = {}
        for name, target in (("v1", X.x86_64_views_target()), ("exec", cls.exec_target)):
            path = os.path.join(cls.directory, f"{name}.xax")
            Path(path).write_bytes(target_package(target))
            cls.targets[name] = path

    def run_driver(self, data: bytes, target: str = "v1"):
        store = os.path.join(self.directory, "store.xax")
        output = os.path.join(self.directory, "out.bin")
        Path(store).write_bytes(data)
        if os.path.exists(output):
            os.unlink(output)
        status = self.driver.run(store, self.targets[target], output)
        produced = Path(output).read_bytes() if os.path.exists(output) else None
        if status == 0:
            return "image", produced
        if status == 1:
            return "rejected", decode_record([int.from_bytes(produced[k:k + 8], "little") for k in range(0, len(produced), 8)])
        return {2: "declined", 3: "failed"}[status], produced

    def test_the_driver_image_is_the_bootstrap_generators(self):
        from xax_x86_64_views import compile_x86_64_views

        self.assertEqual(self.image, compile_x86_64_views(self.driver_reader, self.driver_function.cid, self.exec_target, backend="python"))

    def test_every_committed_store(self):
        target = X.x86_64_views_target()
        outcomes = set()
        for path in sorted(glob.glob(str(BOOTSTRAP / "*.xax"))):
            data = Path(path).read_bytes()
            with self.subTest(store=Path(path).name):
                outcome = self.run_driver(data)
                if _lists_growable_operations(data):
                    # ADR-371: these stores hold targets listing operations 77 and 78. This driver, frozen before
                    # them, rejects the list as not canonical, or (the general driver store) a graph value tag its
                    # decoder predates, or the xax-host-v1 foreign ABI it predates (ledger 0029), whichever it
                    # reaches first; since ledger 0043 the general driver store's object order reaches the ABI first,
                    # and since ledger 0044 (64-bit workspace offsets) a checked access with a 64-bit offset may come first.
                    self.assertEqual(outcome[0], "rejected")
                    if len(data) > FROZEN_DRIVER_FILE_LIMIT:  # checked before anything is decoded
                        self.assertEqual(outcome[1].rule, "DRIVER-FILE-CAPACITY")
                        self.assertEqual(outcome[1].expected, FROZEN_DRIVER_FILE_LIMIT)
                        continue
                    self.assertIn(outcome[1].rule, ("TARGET-OPERATIONS-CANONICAL", "GRAPH-VALUE-TAG", "FOREIGN-CALL-ABI", "MEMORY-CHECKED-OFFSET-BITS"))
                    if outcome[1].rule == "FOREIGN-CALL-ABI":
                        self.assertEqual(outcome[1].actual, "xax-host-v1")
                    continue  # no reference outcome needed: its Python compile of these stores is the test's costliest part
                expected = _reference(data, target)
                self.assertEqual(outcome, expected)
                outcomes.add(expected[0])
        self.assertEqual(outcomes, {"image", "rejected"})

    def test_the_driver_rebuilds_itself_as_processes(self):
        """S11 self-build loop: gen1 (the XAX backend's executable) lowers the driver store to gen2, gen2 to gen3;
        each is a process with no Python inside, and gen1 = gen2 = gen3 = ``views_executable`` of the bootstrap
        generator's image."""
        from xax_selfhost_driver import STORE_PATH
        from xax_x86_64_views import views_executable

        generation = Path(self.driver.path)
        executables = [generation.read_bytes()]
        for name in ("gen2", "gen3"):
            output = Path(self.directory) / name
            status = subprocess.run([str(generation), str(STORE_PATH), self.targets["exec"], str(output)], check=False).returncode
            self.assertEqual(status, 0, name)
            os.chmod(output, 0o755)
            executables.append(output.read_bytes())
            generation = output
        self.assertEqual(executables[0], views_executable(self.image))
        self.assertEqual(executables[1], executables[0])
        self.assertEqual(executables[2], executables[0])

    def test_the_process_needs_three_paths(self):
        for arguments in ([], ["one"], ["one", "two"], ["a", "b", "c", "d"], ["x" * 4096, "b", "c"]):
            with self.subTest(count=len(arguments)):
                self.assertEqual(subprocess.run([str(self.driver.path), *arguments], check=False).returncode, 3)

    def test_container_and_object_rejections_are_the_bootstraps(self):
        rng = random.Random(10)
        base = (BOOTSTRAP / "xax_riscv64_encoder.xax").read_bytes()
        kinds = set()
        for trial in range(120):
            data = bytearray(base)
            change = trial % 4
            if change == 0:
                data = data[:rng.randrange(len(data))]
            elif change == 1:
                data[rng.randrange(len(data))] ^= 1 << rng.randrange(8)
            elif change == 2:
                at = rng.randrange(len(data))
                data[at:at] = bytes((rng.randrange(256),))
            else:
                data[rng.randrange(len(data))] = rng.randrange(256)
            expected = _bootstrap_store_outcome(bytes(data))
            if expected is None:
                continue
            with self.subTest(trial=trial):
                self.assertEqual(self.run_driver(bytes(data)), ("rejected", expected))
                kinds.add(expected.code)
        self.assertGreaterEqual(len(kinds), 4, kinds)

    def test_a_forged_object_cid(self):
        """An envelope whose stored CID is wrong (the container re-digested so only the object check fails)."""
        reader = X.StoreReader((BOOTSTRAP / "xax_blake3_hash.xax").read_bytes())
        victim = reader.object_cids[3]
        offset, _length = reader._index[victim]
        data = bytearray(reader.data)
        cid_at = data.index(victim, offset)
        data[cid_at + 31] ^= 1
        digest_end = len(data) - 32 - 4
        from blake3 import blake3

        data[digest_end:digest_end + 32] = blake3(bytes(data[:digest_end])).digest()
        expected = _bootstrap_store_outcome(bytes(data))
        self.assertIsNotNone(expected)
        self.assertEqual(self.run_driver(bytes(data)), ("rejected", expected))

    def test_graph_syntax_rejections_are_the_graph_decoders(self):
        from xax_compiler import _native_graph_decoder

        reader = X.StoreReader((BOOTSTRAP / "xax_cfg_analysis.xax").read_bytes())
        graph = next(item for item in reader.objects() if item.kind == X.Kind.GRAPH_FRAGMENT)
        decoder = _native_graph_decoder()
        for cut in (1, 2, 7, len(graph.body) // 2):
            broken = X.SemanticObject.create(X.Kind.GRAPH_FRAGMENT, graph.body[:-cut], graph.references)
            objects = [item for item in reader.objects() if item.cid != graph.cid] + [broken]
            data = X.write_store(reader.root_cid, objects)
            status, _words, _diagnostic = decoder.decode_with_diagnostic(broken.body, len(broken.references), broken.cid)
            self.assertEqual(status, 1)
            # S15b.1 (ADR-288): the first rejection in ``verify_store``'s order: the decoder's, or the missing reference
            # of the function still naming the old graph when that function comes first.
            X._PARSED_GRAPHS.clear()
            with self.assertRaises(X.XaxError) as raised:
                X.verify_store(X.StoreReader(data))
            with self.subTest(cut=cut):
                self.assertEqual(self.run_driver(data), ("rejected", raised.exception.diagnostic))

    def test_semantic_rejections(self):
        """Random function stores and their semantic mutations (``test_xax_selfhost_verify``): where ``verify_store``
        accepts, the driver's outcome is ``compile_x86_64_views``'s; where it rejects, the driver writes the same
        diagnostic (S15b.1, ADR-288: object and store rejections, in ``verify_store``'s order), or its own verification
        record for the graph and typing checks not yet rendered (``XAX.DRIVER.VERIFY``), and no image."""
        from test_xax_selfhost_verify import MUTATIONS, _store

        rng = random.Random(266)
        rules, accepted, exact = set(), 0, 0
        for trial in range(160):
            mutation = MUTATIONS[trial % len(MUTATIONS)]
            reader = _store(rng, mutation)
            if reader is None:
                continue
            X._PARSED_GRAPHS.clear()
            try:
                X.verify_store(reader)
                diagnostic = None
            except X.XaxError as error:
                diagnostic = error.diagnostic
            with self.subTest(trial=trial, mutation=mutation):
                outcome = self.run_driver(reader.data)
                if diagnostic is None:
                    self.assertEqual(outcome, _reference(reader.data, X.x86_64_views_target()))
                    accepted += 1
                elif outcome[0] == "rejected" and outcome[1].code == "XAX.DRIVER.VERIFY":
                    rules.add(outcome[1].rule)
                elif outcome[0] == "rejected":
                    self.assertEqual(outcome[1], diagnostic)
                    exact += 1
                else:
                    self.assertEqual(outcome[0], "declined")  # no claim; never an image
        self.assertGreaterEqual(accepted, 40)
        self.assertGreaterEqual(exact, 30)
        self.assertLessEqual(rules, {"DRIVER-VERIFY-USE"})  # S15b.3c: invalid uses

    def test_type_and_graph_rejections(self):
        """An operation whose operand or result types are wrong, and a constant node naming a malformed constant:
        ``verify_store`` rejects each.  The operation's rejection is the bootstrap's own (S15b.3a, ADR-292).  The
        constant's diagnostic is raised inside the graph's parse, at its node: the driver declines it (S15b.3c), and never
        reports it out of ``verify_store``'s order."""
        from xax_compiler import Operation, SemanticObject, bits_type, object_with_refs, write_store
        from xax_graph_builder import GraphBuilder

        b8, b32 = bits_type(8), bits_type(32)

        def store(build, parameters, results, extra=()):
            graph = GraphBuilder()
            graph.track(b8, b32)
            entry = graph.block(*parameters)
            entry.ret(build(entry))
            function = graph.function(parameters, results)
            module = object_with_refs(X.Kind.MODULE, [function])
            root = object_with_refs(X.Kind.PROGRAM_ROOT, [module])
            return write_store(root.cid, list({item.cid: item for item in (*graph.objects.values(), *extra, function, module, root)}.values()))

        cases = [(store(lambda e: e.op1(Operation.ADD_WRAP, e.params, b32), (b32, b8), (b32,)), "exact"),
                 (store(lambda e: e.op1(Operation.ADD_WRAP, e.params, b8), (b32, b32), (b8,)), "exact")]
        for body in (b"\x00\x02\x01\xff", b"\x00\x01\x01\x00", b"\x00\x01"):
            bad = SemanticObject.create(X.Kind.CONSTANT, body, [b8.cid])
            build = lambda e, bad=bad: e.op1(Operation.ADD_WRAP, (e.params[0], e.op1(Operation.CONSTANT, (), b8, entity=bad)), b8)
            cases.append((store(build, (b8,), (b8,), (bad, b8)), None))
        for data, rule in cases:
            with self.subTest(rule=rule):
                X._PARSED_GRAPHS.clear()
                with self.assertRaises(X.XaxError) as raised:
                    X.verify_store(X.StoreReader(data))
                outcome = self.run_driver(data)
                if rule is None:
                    self.assertIn(outcome, (("rejected", raised.exception.diagnostic), ("declined", None)))
                else:
                    self.assertEqual(outcome, ("rejected", raised.exception.diagnostic))

    def test_target_profile_rejection(self):
        from xax_selfhost_driver import target_package

        target = X.x86_64_linux_exec_target()
        path = os.path.join(self.directory, "other.xax")
        Path(path).write_bytes(target_package(target))
        self.targets["other"] = path
        data = (BOOTSTRAP / "xax_cfg_analysis.xax").read_bytes()
        self.assertEqual(self.run_driver(data, "other"), _reference(data, target))

    def test_an_unreadable_input_fails(self):
        output = os.path.join(self.directory, "missing-out.bin")
        self.assertEqual(self.driver.run(os.path.join(self.directory, "no-such-store.xax"), self.targets["v1"], output), 3)


if __name__ == "__main__":
    unittest.main()
