"""S13a (ADR-281): the general driver builds a canonical build request and writes its provenance.

``build <snapshot store> <artifact> <provenance>`` makes, in one Linux process with no Python inside, what
``xax_build.build(reader, request_root)`` makes for the snapshot's request: it verifies the store (S10e), reads the
snapshot (its request, its trust policy, its external inputs), the request (package, build entry, target, profile,
requested artifacts), and the package's build entry, lowers that entry for the request's Linux x86-64 target with the
general backend program, hashes the artifact with the S2 hash, and writes the canonical provenance object (its CID
re-derived with the S2 hash).  Differential: the artifact bytes and the provenance object's envelope equal
``build(..., compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1)``'s, and every rejection ``build`` makes on these
paths is the driver's, with the exact diagnostic.  S15e.1 (ADR-308): a RISC-V raw image target is lowered by the XAX
RISC-V backend program; S15e.2 (ADR-315): a Linux AArch64 ELF profile by the XAX AArch64 program; S15e.6h.3 (ADR-356): an
unsigned APK on an Android shared-object target by the XAX Android program; S15e.6i.1 (ADR-357): a signed one, through
``build-signed`` and the XAX APK signer; S15e.6i.2 (ADR-358): a libxposed JVM module (an APK on a JVM target) by the
Android program's libxposed JVM profile, given its input files.
"""

from __future__ import annotations

import base64
import bisect
import dataclasses
import hashlib
import json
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
from unittest import mock

import xax_compiler as X
from xax_artifact import XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1
from xax_build import (
    ArtifactKind, BuildCache, BuildForm, decode_package, DependencyRequirement, _build_form, build, build_profile, build_request, decode_provenance,
    decode_snapshot, package, resolve_packages, snapshot_store, trust_policy,
)
from xax_selfhost_diagnostics import decode_record
from xax_spirv import compile_spirv_kernel, reference_dispatch, run_spirv_kernel, vulkan_device

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")
ROW = 12  # report words per function (ADR-462)
B32 = X.bits_type(32)
FIXTURES_0061 = Path(__file__).resolve().parents[1] / "bootstrap/evolution/native/0061"
CONTROL_FLOW, WINDOW_LOOP = FIXTURES_0061 / "wasm-control-flow.xax", FIXTURES_0061 / "spirv-window.xax"
SET_TEST = FIXTURES_0061.parent / "0062/wasm-set-test.xax"  # `x == constant` chains (ADR-543)


def _request_root(reader) -> bytes:
    """The request ``build`` is asked for: the snapshot's (the driver takes no other); a root that is no snapshot
    names none."""
    root = reader.get(reader.root_cid)
    if root.kind == X.Kind.BUILD and _build_form(root) == BuildForm.SNAPSHOT:
        return decode_snapshot(root, reader.get).request_root
    return bytes(32)


def _expected(reader, external_inputs=None):
    from xax_ed25519 import signature_verifier

    try:
        result = build(reader, _request_root(reader), compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1, external_inputs=external_inputs,
                       signature_verifier=signature_verifier)
    except X.XaxError as error:
        return "rejected", error.diagnostic
    return "image", result.artifact, result.provenance.envelope()


def _program(objects, entries, target, *, artifacts=(ArtifactKind.NATIVE_IMAGE,), entry=b"image", policy=None, packages=(),
             dependencies=(), external_inputs=None, signatures=(), verifier=None):
    """A snapshot store: ``entries`` (name -> function) packaged with every function in one module, built for
    ``target``."""
    module = X.object_with_refs(X.Kind.MODULE, tuple(entries.values()))
    app = package(b"app", (module,), build_entries=tuple(entries.items()), dependencies=dependencies)
    profile, policy = build_profile(), policy or trust_policy()
    request = build_request(app, entry, target, profile, requested_artifacts=artifacts)
    everything = (*objects, *entries.values(), module, app, *packages, target, profile, policy, request)
    resolution = resolve_packages(request, everything, policy, b"resolver-v1", signatures=signatures, signature_verifier=verifier,
                                  external_inputs=external_inputs)
    return snapshot_store(resolution, (*everything, *signatures))


def _status_with(compute, extra):
    """``test_xax_linux._status_program`` built for the general driver, with ``extra`` objects its ``compute``
    names: a snapshot whose process entry exits with the pure callee's value."""
    from test_xax_linux import _exit_entry
    from xax_graph_builder import GraphBuilder, program_store
    from xax_linux import linux_api

    api = linux_api()
    pure = GraphBuilder()
    body = pure.block()
    body.ret(compute(body))
    value = pure.function((), (B32,))
    graph = GraphBuilder()
    block = graph.block(api.process_effect, api.filesystem_effect)
    computed = block.op1(X.Operation.CALL_DIRECT, (), B32, entity=value)
    status = block.op1(X.Operation.BIT_AND, (computed, block.const(B32, 0xFF)), B32)
    entry = _exit_entry(api, graph, block, status)
    target = X.x86_64_linux_exec_target()
    reader = program_store(entry, target, (*extra, *pure.objects.values(), *graph.objects.values(), *api.types))
    objects, entry = _parts(reader)
    return _program(objects, {b"image": entry}, target)


def _parts(reader):
    """A Linux test program's objects (no module or root) and its root entry."""
    module = next(item for item in reader.objects() if item.kind == X.Kind.MODULE)
    entry = next(reader.get(cid) for cid in module.references if reader.get(cid).kind == X.Kind.FUNCTION)
    objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT))
    return objects, entry


def _android_snapshot(*, ui_semantics=None, xposed=False, activity="xax.generated.XaxActivity", drop_export=False):
    """An Android APK request's snapshot: the Activity UI fixture, optionally with the libxposed module profile."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import xax_libxposed as L
    from benchmarks.bench_android_libxposed_managed import _managed_callbacks
    from benchmarks.bench_android_managed_bridge import ui_activity_fixture
    from xax_manifest import AndroidManifestSpec, android_manifest_semantics

    ui = ui_activity_fixture()
    carriers = [ui_semantics or ui["ui_semantics"],
                android_manifest_semantics(AndroidManifestSpec("xax.generated", activity, min_sdk=28, target_sdk=35))]
    functions = [ui["activity_callback"], ui["listener_callback"]]
    exports = [ui["activity_export"], ui["listener_export"]]
    extra = list(ui["reader"].objects())
    if xposed:
        managed = _managed_callbacks()
        carriers += [L.libxposed_module_semantics(L.LibxposedModuleDescription(
                         min_api_version=102, target_api_version=102, java_entries=("xax.generated.XaxModule",), scopes=("com.example.target",))),
                     managed["managed"],
                     L.libxposed_hook_adapter_semantics(L.LibxposedHookAdapterDescription(java_class_name="xax.generated.XaxHooker",
                                                                                          inspected_argument_index=None)),
                     L.libxposed_hook_installation_semantics(L.LibxposedHookInstallationDescription(
                         target_class_name="android.app.Activity", target_method_name="onResume", hooker_class_name="xax.generated.XaxHooker"))]
        functions += list(managed["callbacks"])
        exports += list(managed["exports"])
        extra += [*managed["types"], *managed["graphs"]]
    if drop_export:
        exports = exports[1:]
    module = X.object_with_refs(X.Kind.MODULE, (*functions, *exports, *carriers))
    app = package(b"android-app", (module,), build_entries=((b"apk", ui["activity_callback"]),))
    target, profile, policy = X.android_arm64_shared_target(), build_profile(), trust_policy()
    request = build_request(app, b"apk", target, profile, requested_artifacts=(ArtifactKind.ANDROID_UNSIGNED_APK,))
    objects = tuple({item.cid: item for item in (*extra, *functions, *exports, *carriers, module, app, target, profile, policy, request)}.values())
    resolution = resolve_packages(request, objects, policy, b"android-resolver-v1")
    return snapshot_store(resolution, objects)


def _locked_method(serialize):
    """ADR-516 over the reference's method writer, for a library class with linear memory: ``entry`` (the only export
    of these cases) is ``synchronized``, and the generated ``f<index>`` and ``xax$...`` methods are private."""
    def write(method, pool):
        if method.name == "entry":
            method = dataclasses.replace(method, access=method.access | 0x0020)  # ACC_SYNCHRONIZED
        elif method.name.startswith("xax$") or re.fullmatch(r"f\d+", method.name):
            method = dataclasses.replace(method, access=0x000A)  # private static
        return serialize(method, pool)

    return write


def _spirv_expected(program):
    """``build``'s outcome with the Python reference's SPIR-V writer."""
    import xax_selfhost_general_spirv as SPV

    reference = SPV.spirv_module
    with mock.patch.object(SPV, "spirv_module", lambda r, f, t, frontend="auto": reference(r, f, t, frontend="python")):
        return _expected(program)


def _spirv_trials():
    """The seeded SPIR-V corpus as build requests: ``(trial, name, reader, kernel, target, program)``."""
    from spirv_corpus import spirv_case

    rng = random.Random(321)
    for trial in range(int(os.environ.get("XAX_SPIRV_TRIALS", "24"))):
        reader, kernel, target, name = spirv_case(rng)
        objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != target.cid)
        try:
            program = _program(objects, {b"image": kernel}, target)
        except (X.XaxError, ValueError):
            continue
        yield trial, name, reader, kernel, target, program


# ADR-515: the driver's modules are structured, the Python reference's are not.  SHA-256 of release 0060's module for
# each of the first 24 trials that builds; record again only with ``test_spirv_modules_execute`` run and passing.
SPIRV_SHA256 = {
    0: "1e4985cb9c436e86dc709d8561f49d7a2d694a253fb9a71c9500115ddf731ce1",
    3: "18eb5eeaf6104fca05849312ac3ce04a1fea8cd19738022283e64ef699983900",
    4: "d54d0dabc071595ad7638643458cee7f509b5ce4793ed41685373884a0967c9b",
    6: "0b1d7fefbb2d0251c42c9ab0fe53fec4a42c83a9b6249a0aec14569228c8c9e3",
    7: "aff5ea4cb03f879676a5f2d0ae9cd826eca7030afaa4e62b26da798e460be7a6",
    8: "9a7f99ade8bdb522d41933188f7bec2f32b16eff390c478f1653d20b0f6c1108",
    10: "9d3cc3a135e6f55ce63853392a317c7102c1d1de3f63bab9aed23117cbb51de9",
    14: "9a7f99ade8bdb522d41933188f7bec2f32b16eff390c478f1653d20b0f6c1108",
    15: "234101a5e334b7ada9160c63162f1c1d8ccd04617e83ec233676accdeea3eeb5",
    17: "d6691fa5e9b0e381bee468490ed25965ac301b1c0460d8facc3b98df195aadc8",
    18: "bb77212158b35f253253e2612133ca99dfc8bccf9e376df0cf7538edb935ef34",
    21: "e8fb58e7a768f58ec23cac82f21221c5a9ebe03d67db73dac0923aa906293e66",
    22: "335be3a141db9bee153990e327085830ee5255c904b6d4ec6a5c838aef761fff",
    23: "e9e9df44b333a7f27e50ee61fe9e3eef5ad619a3942cac1d6d7d67b9931183df",
}


# ADR-525: the driver's Wasm modules hold structured blocks and loops, the Python reference's a dispatch loop, so they are
# compared by what they do: per exported function and argument, the result or trap, every host call with its arguments,
# and the SHA-256 of memory at each of them.  Strings convert to every Wasm number type.  JavaScript because only a
# script can instantiate a module in Node, the host ``run_wasm_isolated`` already uses.
_WASM_TRACE = """
const crypto = require("crypto");
const show = r => Object.is(r, -0) ? "-0" : String(r);
const trace = text => {
  const module = new WebAssembly.Module(Buffer.from(text, "base64")), out = [];
  const shape = [WebAssembly.Module.imports(module), WebAssembly.Module.exports(module)];
  const names = shape[1].filter(e => e.kind === "function").map(e => e.name);
  const values = ["0", "1", "7", "255", "4294967295", "2147483648", "3"];
  for (const name of names) for (let k = 0; k < 16; k++) {
    let instance;
    const log = [], memory = () => instance.exports.memory
      ? crypto.createHash("sha256").update(new Uint8Array(instance.exports.memory.buffer)).digest("hex") : "";
    const host = {};
    for (const i of shape[0]) (host[i.module] ??= {})[i.name] = (...a) => { log.push([i.name, a.map(show), memory()]); return 3; };
    instance = new WebAssembly.Instance(module, host);
    const f = instance.exports[name];
    const args = Array.from({length: f.length}, (_, i) => i ? values[k * (i + 1) % 7] : k < 9 ? String(k) : values[k - 9]);
    let result;
    try { result = show(f(...args)); } catch (e) { result = `${e.name}: ${e.message}`; }
    out.push([name, args, result, log, memory()]);
  }
  return JSON.stringify([shape, out]);
};
console.log(JSON.stringify(JSON.parse(require("fs").readFileSync(0)).map(([a, b]) => [trace(a), trace(b)])));
"""


def _assert_same_wasm(test, pairs):
    """Each ``(case, driver's module, reference's module)`` behaves the same in Node."""
    data = json.dumps([[base64.b64encode(module).decode() for module in pair[1:]] for pair in pairs])
    done = subprocess.run([shutil.which("node"), "-e", _WASM_TRACE], input=data, capture_output=True, text=True, timeout=120)
    test.assertEqual(done.returncode, 0, done.stderr[-2000:])
    for (case, *_), (ours, theirs) in zip(pairs, json.loads(done.stdout), strict=True):
        with test.subTest(case=case):
            test.assertEqual(ours, theirs)


def _pe_code(image):
    """A PE image's instructions without filler (NOPs, and ``int3`` before constant tables). An address in the code is
    the number of the instruction it reaches; any other is its section and the offset there."""
    header = struct.unpack_from("<I", image, 60)[0]
    count, optional = struct.unpack_from("<H", image, header + 6)[0], struct.unpack_from("<H", image, header + 20)[0]
    base = struct.unpack_from("<Q", image, header + 48)[0]
    sections = [struct.unpack_from("<II", image, header + 24 + optional + 40 * k + 8) for k in range(count)]
    with tempfile.NamedTemporaryFile(suffix=".exe") as file:
        file.write(image)
        file.flush()
        listing = subprocess.run(["objdump", "-d", "-z", "-M", "intel", "--no-show-raw-insn", file.name], capture_output=True, text=True, check=True).stdout
    lines = [(int(at, 16), re.sub(r"\s*<.*?>", "", text)) for at, text in re.findall(r"^\s*([0-9a-f]+):\t(.*)$", listing, re.M)]
    kept = [(at, text) for at, text in lines if not re.match(r"nop|int3|xchg +ax,ax|data16|cs nop", text)]
    starts = [at for at, _ in kept]

    def place(match):
        rva = int(match[0], 16) - base
        for number, (size, start) in enumerate(sections):
            if start <= rva < start + size:
                return f"i{bisect.bisect_left(starts, rva + base)}" if number == 0 else f"s{number}+{rva - start:x}"
        return match[0]

    return [re.sub(r"\b(0x)?1[48][0-9a-f]{7}\b", place, re.sub(r"\[rip[^\]]*\]", "[rip]", text)) for _, text in kept]


def _page_parts(page):
    """A page's module and the page around it."""
    text = max(re.findall(rb"[A-Za-z0-9+/=]{16,}", page), key=len)
    return base64.b64decode(text, validate=True), page.replace(text, b"")


@unittest.skipUnless(LINUX_X86_64, "UNAVAILABLE: the driver image runs on Linux x86-64 only")
class GeneralBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from xax_selfhost_driver import NativeGeneralDriver

        cls.driver = NativeGeneralDriver()
        cls.driver.timeout = 600  # a driver that does not end fails the test
        cls.directory = tempfile.mkdtemp()

    def run_build(self, data: bytes):
        snapshot, artifact, provenance = (os.path.join(self.directory, name) for name in ("snapshot.xax", "artifact.bin", "provenance.bin"))
        Path(snapshot).write_bytes(data)
        for path in (artifact, provenance):
            if os.path.exists(path):
                os.unlink(path)
        status = self.driver.build(snapshot, artifact, provenance)
        produced = Path(artifact).read_bytes() if os.path.exists(artifact) else None
        if status == 0:
            return "image", produced, Path(provenance).read_bytes()
        self.assertFalse(os.path.exists(provenance))
        if status == 1:
            return "rejected", decode_record([int.from_bytes(produced[k:k + 8], "little") for k in range(0, len(produced), 8)])
        self.assertIsNone(produced)
        return {2: "declined", 3: "failed"}[status], None

    def assertBuild(self, reader):
        """The driver's outcome equals ``build``'s; an image's provenance is a valid canonical object."""
        outcome = self.run_build(reader.data)
        self.assertEqual(outcome, _expected(reader))
        if outcome[0] == "image":
            record = X.decode_object(outcome[2], "provenance")
            view = decode_provenance(record, X.store_resolver(reader))
            self.assertEqual(view.compiler_identity, XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1)
            result = build(reader, view.request_root, compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1)
            cache = BuildCache()
            cache.put(result)
            self.assertEqual(cache.get(result.key, reader), outcome[1])  # the provenance authenticates the artifact
        return outcome

    def test_linux_executables(self):
        """Static and dynamic executables, each the bootstrap's bytes with its provenance."""
        from benchmarks.jsonmin import build_jsonmin
        from test_xax_linux import _crc_program, _status_program

        reader, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        programs = {"status": (reader, target), "crc": _crc_program(X.x86_64_linux_dynamic_exec_target())[::2]}
        jsonmin = build_jsonmin()
        programs["jsonmin"] = (jsonmin.reader, jsonmin.target)
        for name, (program, target) in programs.items():
            with self.subTest(name):
                objects, entry = _parts(program)
                self.assertEqual(self.assertBuild(_program(objects, {b"image": entry}, target))[0], "image")

    def test_the_artifact_runs(self):
        from test_xax_linux import _status_program
        from xax_linux import run_linux_executable

        reader, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        objects, entry = _parts(reader)
        kind, artifact, _provenance = self.run_build(_program(objects, {b"image": entry}, target).data)
        self.assertEqual(kind, "image")
        self.assertEqual(run_linux_executable(artifact).returncode, 7)

    def build_report(self, reader):
        """``build-report`` of ``reader``: the artifact and the report's little-endian words (skipped before #331)."""
        snapshot, artifact, provenance, report = (os.path.join(self.directory, name) for name in ("snapshot.xax", "artifact.bin", "provenance.bin",
                                                                                                  "report.bin"))
        Path(snapshot).write_bytes(reader.data)
        if os.path.exists(report):
            os.unlink(report)
        status = self.driver._process("build-report", snapshot, artifact, provenance, report)
        if status != 0 and not os.path.exists(report):
            self.skipTest("NOT RUN: this compiler predates build-report (#331); the 0055 seed runs it")
        self.assertEqual(status, 0)
        image = Path(artifact).read_bytes()
        self.assertEqual(("image", image, Path(provenance).read_bytes()), _expected(reader))  # the report changes nothing
        data = Path(report).read_bytes()
        words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
        version, size, sections = words[0:3]
        self.assertEqual((version, size, sections), (5, len(image), 8))
        end = 20 + ROW * words[19]
        self.assertEqual(len(words), end + 1 + 5 * words[end])  # the import sites (#355)
        sizes = dict(zip(words[3:19:2], words[4:19:2]))
        self.assertEqual(sorted(sizes), list(range(1, 9)))
        self.assertEqual(sum(sizes.values()), len(image))  # to the byte
        return image, words, sizes

    def test_size_report(self):
        """#331 (ADR-456, ADR-457, ADR-458): ``build-report`` is ``build`` plus a size report file of little-endian
        words: the version (5), the file size, the section count (8) and the sections (id, bytes), which sum to the
        file size: 1 headers, 2 code, 3 alignment padding, 4 adapters, 5 unattributed, 6 data, 7 relocations, 8
        imports and exports.  Then the function count and each function of the image in order: its CID as four words
        (each word's big-endian bytes, in order), its file offset, its code bytes, its frame bytes, the bound checks
        emitted in it, and its stack words (#334, ``test_stack_bound``).  Functions the backend makes itself are rows
        too; no store object has their CID.  Then the import sites (#355, ``test_import_sites``)."""
        from benchmarks.jsonmin import build_jsonmin

        jsonmin = build_jsonmin()
        objects, entry = _parts(jsonmin.reader)
        reader = _program(objects, {b"image": entry}, jsonmin.target)
        image, words, sizes = self.build_report(reader)
        self.assertEqual((sizes[5], sizes[6], sizes[7], sizes[8]), (0, 0, 0, 0))  # a static ELF: nothing past the code
        members = words[19]
        rows = [words[20 + ROW * k:20 + ROW * (k + 1)] for k in range(members)]
        self.assertEqual(words[20 + ROW * members], 0)  # a static image imports nothing
        functions = {item.cid for item in reader.objects() if item.kind == X.Kind.FUNCTION}
        self.assertGreater(members, 1)
        cids = [b"".join(word.to_bytes(8, "big") for word in row[:4]) for row in rows]
        self.assertEqual(len(set(cids)), members)
        self.assertLessEqual(functions, set(cids))  # with the functions the backend makes (no store object names them)
        end = sizes[1]
        for row in rows:
            self.assertGreaterEqual(row[4], end)  # in order, without overlap
            end = row[4] + row[5]
        self.assertEqual(rows[0][4], sizes[1])
        self.assertEqual(sum(row[5] for row in rows), sizes[2])
        self.assertLessEqual(end, sizes[1] + sizes[2] + sizes[3])
        import re

        for row in rows:
            code = image[row[4]:row[4] + row[5]]
            reserve = code.find(b"\x48\x81\xec", 0, 32)  # sub rsp, imm32 after the saved registers' pushes
            self.assertEqual(row[6], int.from_bytes(code[reserve + 3:reserve + 7], "little") if reserve >= 0 else 0)
            # a bound check ends in ``ja`` to the function's ``ud2`` trap stub
            traps = [match.end() + int.from_bytes(match.group(1), "little", signed=True) for match in re.finditer(rb"\x0f\x87(....)", code, re.S)]
            self.assertEqual(row[7], sum(code[target:target + 2] == b"\x0f\x0b" for target in traps))
        self.assertGreater(sum(row[6] for row in rows), 0)
        self.assertGreater(sum(row[7] for row in rows), 0)

    def stack_rows(self, reader):
        """The report's rows of ``reader``'s build, each checked for its own stack bytes: the frame, eight per
        register its prologue pushes, and the return address."""
        image, words, _sizes = self.build_report(reader)
        rows = [words[20 + ROW * k:20 + ROW * (k + 1)] for k in range(words[19])]
        for k, row in enumerate(rows):
            at, pushes = row[4], 0
            while image[at] in range(0x50, 0x58) or (image[at] == 0x41 and image[at + 1] in range(0x50, 0x58)):
                at, pushes = at + 1 + (image[at] == 0x41), pushes + 1
            self.assertEqual(row[8], row[6] + 8 * pushes + 8)
            self.assertIn(row[9], (1, 2, 3, 4))
            self.assertEqual(row[10] == 0, row[9] != 1)
            self.assertLess(row[11], len(rows))
        return image, rows

    @staticmethod
    def entry_row(image, rows):
        entry = int.from_bytes(image[24:32], "little") - 0x400000  # the static image's load address
        return next(k for k, row in enumerate(rows) if row[4] == entry)

    def test_stack_bound(self):
        """#334 (ADR-462): report version 4 adds four words to each row: the function's own stack bytes (exact: its
        frame, eight per pushed callee-saved register, and the return address), the class of its stack bound (1 a
        proven upper bound, 2 unknown: it reaches recursion, 3 unknown: it reaches ``call.indirect``, 4 unknown: it
        reaches a foreign call), the bound (0 when unknown; the most stack from its entry over the direct-call graph),
        and the row whose function is the reason (itself for a proven bound).  A run with the entry's bound plus room
        for the arguments as its stack limit exits as it does without the limit."""
        import resource
        import subprocess

        from benchmarks.jsonmin import build_jsonmin

        jsonmin = build_jsonmin()  # its parser is a recursion group (ADR-125)
        objects, entry = _parts(jsonmin.reader)
        image, rows = self.stack_rows(_program(objects, {b"image": entry}, jsonmin.target))
        self.assertEqual({row[9] for row in rows}, {1, 2})
        self.assertEqual(rows[self.entry_row(image, rows)][9], 2)
        starts = {row[4]: k for k, row in enumerate(rows)}
        calls = 0
        for k, row in enumerate(rows):
            self.assertGreaterEqual(row[10], row[8] if row[9] == 1 else 0)
            code = image[row[4]:row[4] + row[5]]
            for at in range(len(code) - 4):  # a direct call to a row's start: the caller's bound covers the callee's
                callee = starts.get(row[4] + at + 5 + int.from_bytes(code[at + 1:at + 5], "little", signed=True)) if code[at] == 0xE8 else None
                if callee is None:
                    continue
                calls += 1
                if rows[callee][9] != 1:
                    self.assertNotEqual(row[9], 1)
                elif row[9] == 1:
                    self.assertGreaterEqual(row[10], row[8] + rows[callee][10])
        self.assertGreater(calls, 0)
        from test_xax_linux import _status_program

        reader, _entry, target, _ = _status_program(lambda b: b.const(B32, 7))
        objects, entry = _parts(reader)
        image, rows = self.stack_rows(_program(objects, {b"image": entry}, target))
        self.assertEqual([row[9] for row in rows], [1] * len(rows))
        k = self.entry_row(image, rows)
        self.assertGreaterEqual(rows[k][10], rows[k][8])  # the pure callee may be inlined
        if not LINUX_X86_64:
            return
        path = os.path.join(self.directory, "status")
        Path(path).write_bytes(image)
        os.chmod(path, 0o755)
        limit = rows[k][10] + 64 * 1024  # the kernel's argument, environment and auxiliary vector pages
        held = subprocess.run([path], env={}, preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_STACK, (limit, limit)))
        self.assertEqual(held.returncode, 7)

    def test_stack_bound_unknown(self):
        """#334: recursion, ``call.indirect`` and a foreign call make the bound unknown, with the reason's row, in the
        function that has them and in every function that reaches it."""
        from test_xax_linux import _crc_program
        from test_xax_recursion import factorial_group

        group, group_objects = factorial_group()
        member = X.group_member_function(group, 0)
        reader = _status_with(lambda body: body.op1(X.Operation.CALL_DIRECT, (body.const(B32, 5),), B32, entity=member), (*group_objects, member))
        image, rows = self.stack_rows(reader)
        k = self.entry_row(image, rows)
        self.assertEqual(rows[k][9], 2)
        self.assertEqual(rows[rows[k][11]][9:12:2], [2, rows[k][11]])  # the culprit's own row names itself
        self.assertEqual({row[9] for row in rows} - {1}, {2})

        contract = X.call_contract((B32, B32), (B32,), may_return=True, may_trap=False)
        pointer = X.call_interface_pointer_type((B32, B32), (B32,))
        callee_graph = X.graph_fragment([X.Block((B32, B32), (X.Node(X.Operation.ADD_WRAP, (X.ValueRef.parameter(0, 0), X.ValueRef.parameter(0, 1)), (B32,)),),
                                                 X.Terminator.return_((X.ValueRef.node_result(0, 0),)))])
        callee = X.function(callee_graph, (B32, B32), (B32,))

        def indirect(body):
            address = body.op1(X.Operation.FUNCTION_ADDRESS, (), pointer, entity=callee)
            return body.op1(X.Operation.CALL_INDIRECT, (address, body.const(B32, 20), body.const(B32, 22)), B32, entity=contract)

        image, rows = self.stack_rows(_status_with(indirect, (contract, X.call_interface_type((B32, B32), (B32,)), pointer, callee_graph, callee)))
        k = self.entry_row(image, rows)
        culprit = rows[k][11]
        self.assertEqual((rows[k][9], rows[culprit][9], rows[culprit][11]), (3, 3, culprit))
        self.assertNotEqual(culprit, k)  # the pure callee makes the indirect call; the entry only reaches it

        objects, entry = _parts(_crc_program(X.x86_64_linux_dynamic_exec_target())[0])
        _image, rows = self.stack_rows(_program(objects, {b"image": entry}, X.x86_64_linux_dynamic_exec_target()))
        self.assertIn(4, {row[9] for row in rows})

    def test_import_sites(self):
        """#355 (ADR-463): report version 5 ends with the image's import sites: their count, then per site the row of
        the function that makes the call and the CID (four words, as a row's) of the ``foreign-function-v1`` object it
        calls, which is the contract the call is trusted under.  System calls are lowered inline and are not sites."""
        from test_xax_linux import _crc_program

        target = X.x86_64_linux_dynamic_exec_target()
        reader, entry, _ = _crc_program(target)
        objects, root = _parts(reader)
        _image, words, _sizes = self.build_report(_program(objects, {b"image": root}, target))
        end = 20 + ROW * words[19]
        cid = lambda ws: b"".join(word.to_bytes(8, "big") for word in ws)
        rows = [cid(words[20 + ROW * k:24 + ROW * k]) for k in range(words[19])]
        sites = [(rows[words[end + 1 + 5 * j]], cid(words[end + 2 + 5 * j:end + 6 + 5 * j])) for j in range(words[end])]
        crc32 = next(item for item in reader.objects() if item.kind == X.Kind.TARGET and b"crc32" in item.body)
        self.assertIn(b"foreign-function-v1", crc32.body)
        self.assertEqual(sites, [(entry.cid, crc32.cid)])

    def test_size_report_containers(self):
        """#331 step 4 (ADR-458): a Windows PE's import section and an APK's entries are their own sections, and
        both reports still sum to the file size."""
        from test_xax_pe import hosted_fixture

        reader, _entry, target = hosted_fixture()
        objects, entry = _parts(reader)
        _image, words, sizes = self.build_report(_program(tuple(item for item in objects if item.cid != target.cid), {b"image": entry}, target))
        self.assertGreater(sizes[8], 0)  # .idata
        self.assertEqual(sizes[5], 0)
        self.assertGreater(words[19], 0)
        image, words, sizes = self.build_report(_android_snapshot())
        self.assertEqual(image[:4], b"PK\x03\x04")
        self.assertGreater(sizes[1], 0)  # the ZIP headers and central directory
        self.assertGreater(sizes[2], 0)  # classes.dex and the shared object
        self.assertEqual(sizes[5], 0)
        self.assertEqual(words[19], 0)  # the arm64 backend records no functions yet

    def test_the_request_names_the_entry(self):
        """Several build entries, a dependency package, and feature and configuration bindings: the request's entry is
        built."""
        from test_xax_build import fixture

        target = X.x86_64_linux_exec_target()
        objects, _app, request, _profile, policy = fixture(target=target, dependency=DependencyRequirement.logical(b"library"),
                                                           feature_schema=True)
        library_module = X.object_with_refs(X.Kind.MODULE, (X.bits_type(32),))
        everything = (*objects, library_module, package(b"library", (library_module,)))
        reader = snapshot_store(resolve_packages(request, everything, policy, b"resolver-v1"), everything)
        self.assertEqual(self.assertBuild(reader)[0], "image")
        from test_xax_linux import _status_program

        first, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 3))
        second, _entry, _target, _ = _status_program(lambda b: b.const(X.bits_type(32), 5))
        (one, a), (two, b) = _parts(first), _parts(second)
        for name in (b"a", b"b"):
            with self.subTest(name):
                reader = _program((*one, *two), {b"a": a, b"b": b}, target, entry=name)
                self.assertEqual(self.assertBuild(reader)[0], "image")

    def test_the_root_must_be_a_snapshot(self):
        from test_xax_linux import _status_program

        program, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        kind, diagnostic = self.assertBuild(program)
        self.assertEqual((kind, diagnostic.rule, diagnostic.actual), ("rejected", "BUILD-KIND", "PROGRAM_ROOT"))
        objects, entry = _parts(program)
        snapshot = _program(objects, {b"image": entry}, target)
        request = snapshot.get(_request_root(snapshot))
        reachable, pending = {}, [request.cid]
        while pending:
            item = snapshot.get(pending.pop())
            if item.cid not in reachable:
                reachable[item.cid] = item
                pending.extend(item.references)
        reader = X.StoreReader.from_objects(request.cid, reachable.values())
        kind, diagnostic = self.assertBuild(reader)
        self.assertEqual((kind, diagnostic.rule, diagnostic.actual), ("rejected", "BUILD-SNAPSHOT-ROOT", "REQUEST"))

    def test_external_inputs_and_signatures(self):
        """Without the input files ``build`` rejects; a signature whose algorithm is not Ed25519 is never trusted."""
        from blake3 import blake3
        from test_xax_build import fake_signature
        from test_xax_linux import _status_program

        program, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        objects, entry = _parts(program)
        inputs = {blake3(value).digest(): value for value in (b"one", b"two")}
        kind, diagnostic = self.assertBuild(_program(objects, {b"image": entry}, target, external_inputs=inputs))
        self.assertEqual((kind, diagnostic.rule), ("rejected", "BUILD-EXTERNAL-COMPLETE"))
        policy = trust_policy(require_package_signatures=True, accepted_algorithms=(b"test-blake3",), accepted_signers=(b"test-key",))
        module = X.object_with_refs(X.Kind.MODULE, (entry,))
        app = package(b"app", (module,), build_entries=((b"image", entry),))
        kind, diagnostic = self.assertBuild(_program(objects, {b"image": entry}, target, policy=policy, signatures=(fake_signature(app),),
                                                     verifier=lambda *_: True))
        self.assertEqual((kind, diagnostic.rule), ("rejected", "TRUST-SIGNATURE-REQUIRED"))

    def test_requested_artifacts(self):
        """A Linux profile makes a native image only; the container is made, and its rejections come, first."""
        from test_xax_linux import _crc_program, _status_program

        program, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        objects, entry = _parts(program)
        for artifacts in ((ArtifactKind.ACCELERATOR_DEPLOYMENT,), (ArtifactKind.NATIVE_IMAGE, ArtifactKind.JVM_LIBRARY_JAR)):
            with self.subTest(artifacts):
                kind, diagnostic = self.assertBuild(_program(objects, {b"image": entry}, target, artifacts=artifacts))
                self.assertEqual((kind, diagnostic.rule), ("rejected", "BUILD-ARTIFACT-SUPPORTED"))
        reader, _entry, target = _crc_program(X.x86_64_linux_exec_target())
        objects, entry = _parts(reader)
        kind, diagnostic = self.assertBuild(_program(objects, {b"image": entry}, target, artifacts=(ArtifactKind.JVM_LIBRARY_JAR,)))
        self.assertEqual((kind, diagnostic.rule), ("rejected", "SYSV-C-REQUIRES-DYNAMIC-PROFILE"))

    def test_riscv_images(self):
        """S15e.1 (ADR-308): a RISC-V raw image target is lowered by the XAX RISC-V backend program; the artifact
        (the code words, little-endian) and its provenance are the bootstrap's, and the requested artifacts are
        checked before lowering, with ``build``'s three-name expectation."""
        from xax_graph_builder import GraphBuilder
        from test_xax_linux import _status_program
        from test_xax_riscv64 import aggregate_program

        b64 = X.bits_type(64)
        graph = GraphBuilder()
        block = graph.block(b64, b64)
        x, y = block.params
        block.ret(block.op1(X.Operation.MUL_WRAP, (block.op1(X.Operation.ADD_WRAP, (x, y), b64), block.const(b64, 7)), b64))
        function, objects = graph.function((b64, b64), (b64,)), (*graph.objects.values(), b64)
        for target in (X.riscv64_baremetal_target(), X.riscv64_views_target()):
            with self.subTest(target.cid.hex()):
                self.assertEqual(self.assertBuild(_program(objects, {b"image": function}, target))[0], "image")
        entry, aggregate_objects, _reference = aggregate_program()
        self.assertEqual(self.assertBuild(_program(aggregate_objects, {b"image": entry}, X.riscv64_views_target()))[0], "image")
        for artifacts in ((ArtifactKind.ACCELERATOR_DEPLOYMENT,), (ArtifactKind.NATIVE_IMAGE, ArtifactKind.JVM_LIBRARY_JAR)):
            with self.subTest(artifacts):
                kind, diagnostic = self.assertBuild(_program(objects, {b"image": function}, X.riscv64_baremetal_target(), artifacts=artifacts))
                self.assertEqual((kind, diagnostic.rule), ("rejected", "BUILD-ARTIFACT-SUPPORTED"))
        program, _entry, _target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        linux_objects, linux_entry = _parts(program)
        self.assertEqual(self.assertBuild(_program(linux_objects, {b"image": linux_entry}, X.riscv64_baremetal_target()))[0], "rejected")

    def test_linux_aarch64_executables(self):
        """S15e.2 (ADR-315): a Linux AArch64 ELF profile is lowered by the XAX AArch64 program; static and dynamic
        executables are the bootstrap's bytes with their provenance, a request for another artifact is
        ``BUILD-ARTIFACT-SUPPORTED`` after the container."""
        from test_xax_linux_aarch64 import _status_program, _write_program

        programs = {
            "status": _status_program(lambda b: b.const(X.bits_type(32), 7))[::2],
            "dynamic status": _status_program(lambda b: b.const(X.bits_type(32), 9), dynamic=True)[::2],
            "write": _write_program(b"hello\n")[::2],
        }
        for name, (program, target) in programs.items():
            with self.subTest(name):
                objects, entry = _parts(program)
                self.assertEqual(self.assertBuild(_program(objects, {b"image": entry}, target))[0], "image")
        program, target = programs["status"]
        objects, entry = _parts(program)
        kind, diagnostic = self.assertBuild(_program(objects, {b"image": entry}, target, artifacts=(ArtifactKind.JVM_LIBRARY_JAR,)))
        self.assertEqual((kind, diagnostic.rule), ("rejected", "BUILD-ARTIFACT-SUPPORTED"))

    def test_linux_aarch64_artifact_runs(self):
        from test_xax_linux_aarch64 import _status_program
        from xax_linux_aarch64 import aarch64_runner, run_linux_aarch64_executable

        if aarch64_runner() is None:
            self.skipTest("requires an AArch64 Linux host or qemu-aarch64")
        program, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        objects, entry = _parts(program)
        kind, artifact, _provenance = self.run_build(_program(objects, {b"image": entry}, target).data)
        self.assertEqual(kind, "image")
        self.assertEqual(run_linux_aarch64_executable(artifact).returncode, 7)

    def test_windows_pe_executables(self):
        """S15e.3 (ADR-317): the Windows PE32+ profile is lowered by the XAX general x86-64 program: the executable is
        the bootstrap's bytes with its provenance, apart from the filler before short loops (ADR-527); a Linux process
        entry is the bootstrap's rejection."""
        from test_xax_linux import _status_program
        from test_xax_pe import hosted_fixture, thread_callback_fixture
        from xax_pe import compile_pe_executable

        for name, fixture in (("hosted", hosted_fixture), ("thread", thread_callback_fixture)):
            with self.subTest(name):
                reader, _entry, target = fixture()
                objects, entry = _parts(reader)
                program = _program(tuple(item for item in objects if item.cid != target.cid), {b"image": entry}, target)
                outcome = self.assertBuild(program)
                self.assertEqual(outcome[0], "image")
                expected = compile_pe_executable(reader, entry.cid, target, frontend="python")
                if name == "hosted":  # ADR-527: the driver places the short loop, the bootstrap does not
                    code = _pe_code(outcome[1])
                    self.assertGreater(len(code), 100)
                    self.assertEqual(code, _pe_code(expected))
                else:
                    self.assertEqual(outcome[1], expected)
        program, _entry, _target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        objects, entry = _parts(program)
        self.assertEqual(self.assertBuild(_program(objects, {b"image": entry}, X.x86_64_windows_pe_target()))[0], "rejected")

    def test_windows_dlls(self):
        """S15e.3b (ADR-320): a Windows DLL request on the PE profile is built by the XAX general program from the
        request (exports, forwards, DllMain and their rejections): the artifact and provenance are ``build``'s with the
        bootstrap's own DLL path, and every rejection its diagnostic."""
        import random
        from unittest import mock

        import xax_pe
        from dll_corpus import dll_case

        rng = random.Random(319)
        seen = set()
        for trial in range(int(os.environ.get("XAX_DLL_TRIALS", "40"))):
            reader, what = dll_case(rng)
            with mock.patch.object(xax_pe, "compile_pe_dll", lambda r, c, t, reference, frontend="auto": reference()):
                expected = _expected(reader)
            with self.subTest(trial=trial, case=what):
                outcome = self.run_build(reader.data)
                self.assertEqual(outcome, expected)
                seen.add(outcome[0] if outcome[0] == "image" else outcome[1].rule)
        self.assertIn("image", seen)
        self.assertGreater(len(seen), 5, seen)

    def test_accelerator_deployments(self):
        """S15e.7a (ADR-321): an accelerator deployment (architecture 4, format 3) is the XAX general program's: the
        packet and provenance are ``build``'s with the bootstrap's own path, and every rejection its diagnostic."""
        import random
        from unittest import mock

        import xax_selfhost_general_accel as A
        from accel_corpus import accel_case

        reference = A.accelerator_artifact
        rng = random.Random(320)
        seen = set()
        for trial in range(int(os.environ.get("XAX_ACCEL_TRIALS", "24"))):
            reader, change = accel_case(rng)
            with mock.patch.object(A, "accelerator_artifact", lambda r, f, t, frontend="auto": reference(r, f, t, frontend="python")):
                expected = _expected(reader)
            with self.subTest(trial=trial, change=change):
                outcome = self.run_build(reader.data)
                self.assertEqual(outcome, expected)
                seen.add(outcome[0] if outcome[0] == "image" else outcome[1].rule)
        self.assertIn("image", seen)
        self.assertGreater(len(seen), 4, seen)

    def test_spirv_modules(self):
        """S15e.7b (ADR-321): a SPIR-V compute module is the XAX general program's: every rejection is ``build``'s
        diagnostic with ``compile_spirv_kernel``, every module is the recorded one (ADR-515), and the provenance is
        ``build``'s for that module."""
        import xax_selfhost_general_spirv as SPV

        seen = set()
        for trial, name, _reader, _kernel, _target, program in _spirv_trials():
            expected = _spirv_expected(program)
            with self.subTest(trial=trial, kernel=name):
                outcome = self.run_build(program.data)
                if expected[0] == "image":
                    self.assertEqual(outcome[0], "image", outcome)
                    if trial < 24:
                        self.assertEqual(hashlib.sha256(outcome[1]).hexdigest(), SPIRV_SHA256.get(trial))
                    else:  # no recorded module: only ``test_spirv_modules_execute`` checks it
                        self.assertTrue(vulkan_device(), "a trial past the recorded ones needs a Vulkan device")
                    with mock.patch.object(SPV, "spirv_module", lambda *_args, **_kwargs: outcome[1]):
                        expected = _expected(program)
                self.assertEqual(outcome, expected)
                seen.add(outcome[0] if outcome[0] == "image" else outcome[1].rule)
        self.assertIn("image", seen)
        self.assertGreater(len(seen), 2, seen)

    @unittest.skipUnless(vulkan_device(), "requires a Vulkan device (e.g. Mesa llvmpipe) and the vulkan Python bindings")
    def test_spirv_modules_execute(self):
        """ADR-515, ADR-526: each module of the driver gives, on the device, the reference executor's buffers and status
        word (all, one less and none of the elements launched)."""
        window = X.StoreReader(WINDOW_LOOP.read_bytes())  # a loop over a part of a view: the driver writes it twice
        kernel, target = (next(item for item in window.objects() if item.kind == kind) for kind in (X.Kind.FUNCTION, X.Kind.TARGET))
        for trial, name, reader, kernel, target, program in (*_spirv_trials(), (-1, "window", window, kernel, target, window)):
            if _spirv_expected(program)[0] != "image":
                continue  # a rejection: ``test_spirv_modules`` compares it
            with self.subTest(trial=trial, kernel=name):
                outcome = self.run_build(program.data)
                self.assertEqual(outcome[0], "image", outcome)
                compiled = dataclasses.replace(compile_spirv_kernel(reader, kernel.cid, target.cid), module=outcome[1])
                rng = random.Random(trial)
                elements = min(binding.extent for binding in compiled.bindings) // 4
                for count in (elements, elements - 1, 0):
                    if name == "collatz":  # step counts stay small
                        values = lambda: rng.randrange(1, 50_000)
                    else:
                        values = lambda: rng.choice((0, 1, 0x80000000, 0xFFFFFFFF, rng.randrange(100), rng.getrandbits(32)))
                    buffers = [b"".join(values().to_bytes(4, "little") for _ in range(binding.extent // 4)) for binding in compiled.bindings]
                    launch = run_spirv_kernel(compiled, buffers, count)
                    self.assertEqual((launch.buffers, launch.status), reference_dispatch(reader, kernel.cid, buffers, count), count)

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_browser_pages(self):
        """S15e.4 (ADR-322): a browser page is the XAX general program's: the page around the module is
        ``emit_browser_page``'s, the module behaves as ``compile_wasm_bound_target``'s (ADR-525), the provenance is
        ``build``'s for that page, and every rejection its diagnostic."""
        import random
        from unittest import mock

        import xax_selfhost_general_wasm as WASM
        from wasm_corpus import wasm_case

        reference = WASM.browser_page
        rng = random.Random(322)
        seen, pairs = set(), []
        for trial in range(int(os.environ.get("XAX_WASM_TRIALS", "24"))):
            reader, entry, target, name = wasm_case(rng)
            objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != target.cid)
            try:
                program = _program(objects, {b"image": entry}, target)
            except (X.XaxError, ValueError):
                continue
            with mock.patch.object(WASM, "browser_page", lambda r, f, t, frontend="auto": reference(r, f, t, frontend="python")):
                expected = _expected(program)
            with self.subTest(trial=trial, page=name):
                outcome = self.run_build(program.data)
                if expected[0] == "image":
                    self.assertEqual(outcome[0], "image", outcome)
                    (ours, around), (theirs, expected_around) = _page_parts(outcome[1]), _page_parts(expected[1])
                    self.assertEqual(around, expected_around)
                    pairs.append(((trial, name), ours, theirs))
                    with mock.patch.object(WASM, "browser_page", lambda *_args, **_kwargs: outcome[1]):
                        expected = _expected(program)
                self.assertEqual(outcome, expected)
                seen.add(outcome[0] if outcome[0] == "image" else outcome[1].rule)
        _assert_same_wasm(self, pairs)
        self.assertIn("image", seen)
        self.assertGreater(len(seen), 2, seen)

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_raw_images(self):
        """S15f (ADR-324, ADR-325): raw Wasm modules (WASI, plain and legacy core modules), Windows load images and
        bare-metal AArch64 images are the XAX programs': the artifact and provenance are ``build``'s with the bootstrap's
        backends (a Wasm module behaves as the bootstrap's, ADR-525), and every rejection its diagnostic."""
        import random
        from unittest import mock

        import xax_selfhost_aarch64_general as A64
        import xax_selfhost_general_wasm as WASM
        import xax_selfhost_x86_64_general as GEN
        from aarch64_raw_corpus import aarch64_raw_case
        from wasm_corpus import wasm_case
        from x86_raw_corpus import x86_raw_case

        module, raw, bare = WASM.wasm_module, GEN.x86_64_raw_image, A64.aarch64_raw_image
        rng = random.Random(324)
        seen, pairs = set(), []
        cases = [wasm_case(rng, kind) for kind in ("wasi", "plain", "legacy") for _ in range(int(os.environ.get("XAX_RAW_TRIALS", "6")))]
        cases += [x86_raw_case(rng) for _ in range(int(os.environ.get("XAX_RAW_TRIALS", "6")) * 2)]
        cases += [aarch64_raw_case(rng, kind) for kind in ("legacy", "eligible", "general", "random") for _ in range(int(os.environ.get("XAX_RAW_TRIALS", "6")))]
        programs = [("control-flow", X.StoreReader(CONTROL_FLOW.read_bytes())),  # loops, traps and irreducible graphs
                    ("set-test", X.StoreReader(SET_TEST.read_bytes()))]
        for reader, entry, target, name in cases:
            objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != target.cid)
            try:
                programs.append((name, _program(objects, {b"image": entry}, target)))
            except (X.XaxError, ValueError):
                continue
        for trial, (name, program) in enumerate(programs):
            with mock.patch.object(WASM, "wasm_module", lambda r, f, t, frontend="auto": module(r, f, t, frontend="python")), \
                 mock.patch.object(GEN, "x86_64_raw_image", lambda r, f, t, frontend="auto": raw(r, f, t, frontend="python")), \
                 mock.patch.object(A64, "aarch64_raw_image", lambda r, f, t, frontend="auto": bare(r, f, t, frontend="python")):
                expected = _expected(program)
            with self.subTest(trial=trial, case=name):
                outcome = self.run_build(program.data)
                if expected[0] == "image" and expected[1][:4] == b"\0asm":
                    self.assertEqual(outcome[0], "image", outcome)
                    if name == "set-test":
                        self.assertIn(b"\x49\x71", outcome[1])  # i32.lt_u i32.and: the chain became a set test (ADR-543)
                    pairs.append(((trial, name), outcome[1], expected[1]))
                    with mock.patch.object(WASM, "wasm_module", lambda *_args, **_kwargs: outcome[1]):
                        expected = _expected(program)
                self.assertEqual(outcome, expected)
                seen.add(outcome[0] if outcome[0] == "image" else outcome[1].rule)
        self.assertTrue(pairs)
        _assert_same_wasm(self, pairs)
        self.assertIn("image", seen)

    def test_jvm_jars(self):
        """S15e.5 (ADR-333): JVM library and executable JARs are the XAX JVM program's: the artifact and provenance are
        ``build``'s with the bootstrap's backend (for a library with linear memory, with ADR-516's access flags), and
        every rejection its diagnostic (the requested artifacts, the process entry); a program the JVM program declines
        is declined by the driver."""
        import xax_jvm
        import xax_selfhost_jvm as JVM
        from test_xax_jvm import _hello_program, _random_function

        jar = JVM.jvm_jar
        target = X.jvm_classfile_target()
        rng = random.Random(333)
        cases = []
        for trial in range(int(os.environ.get("XAX_RAW_TRIALS", "6"))):
            entry, graph = _random_function(rng, rng.choice((8, 32, 47, 64)))
            artifacts = (ArtifactKind.JVM_LIBRARY_JAR,) if trial % 3 else (ArtifactKind.JVM_EXECUTABLE_JAR,)
            cases.append((f"random {trial}", tuple(graph.objects.values()), entry, artifacts))
        entry, objects = _hello_program(7)
        cases.append(("hello", objects, entry, (ArtifactKind.JVM_EXECUTABLE_JAR,)))
        cases.append(("hello library", objects, entry, (ArtifactKind.JVM_LIBRARY_JAR,)))
        cases.append(("native image", objects, entry, (ArtifactKind.NATIVE_IMAGE,)))
        cases.append(("two jars", objects, entry, (ArtifactKind.JVM_LIBRARY_JAR, ArtifactKind.JVM_EXECUTABLE_JAR)))
        # S15e.5g-S15e.5i (ADR-337, ADR-338): the memory and general profiles and the threaded launcher.
        import test_xax_jvm_general as general
        import test_xax_jvm_memory as memory

        targets = {}
        objects, function, _expected_value = memory._program(random.Random(memory.SEED))
        cases.append(("memory", (*memory.API.types, *objects, memory.B8, memory.B32, memory.B64, memory.F32, memory.F64, memory.VIEW), function,
                      (ArtifactKind.JVM_LIBRARY_JAR,)))
        targets["memory"] = X.jvm_classfile_memory_target()
        for name, (function, objects) in (("stack frames", general._recursive_stack_program()), ("atomics", general._atomic_program(64)),
                                          ("indirect", general._indirect_program()), ("links", general._link_program())):
            cases.append((name, objects, function, (ArtifactKind.JVM_LIBRARY_JAR,)))
            targets[name] = X.jvm_classfile_general_target()
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from benchmarks.jsonmin import build_jsonmin

        jsonmin = build_jsonmin("jvm")
        cases.append(("jsonmin", tuple(item for item in jsonmin.reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT)), jsonmin.entry,
                      (ArtifactKind.JVM_EXECUTABLE_JAR,)))
        targets["jsonmin"] = jsonmin.target
        seen = set()
        for name, objects, entry, artifacts in cases:
            program = _program(tuple(item for item in objects if item.cid != entry.cid and item.cid != targets.get(name, target).cid), {b"image": entry},
                               targets.get(name, target), artifacts=artifacts)
            writer = xax_jvm._serialize_method
            if name in ("memory", "stack frames", "atomics", "links"):  # the libraries with linear memory (ADR-516)
                writer = _locked_method(writer)
            with mock.patch.object(JVM, "jvm_jar", lambda r, f, t, process_entry=False, frontend="auto": jar(r, f, t, process_entry=process_entry,
                                                                                                         frontend="python")), \
                 mock.patch.object(xax_jvm, "_serialize_method", writer):
                expected = _expected(program)
            with self.subTest(case=name):
                outcome = self.run_build(program.data)
                self.assertEqual(outcome, expected)
                seen.add(outcome[0] if outcome[0] == "image" else outcome[1].rule)
        self.assertEqual(seen, {"image", "JVM-PROCESS-ENTRY-CONTRACT", "BUILD-ARTIFACT-SUPPORTED"})

    def run_signed(self, data: bytes, transport: bytes, inputs=()):
        """``build-signed`` (S15e.6i.1): the transport file, then the external input files."""
        snapshot, artifact, provenance, carrier = (os.path.join(self.directory, name) for name in ("snapshot.xax", "artifact.bin", "provenance.bin",
                                                                                                    "transport.bin"))
        Path(snapshot).write_bytes(data)
        Path(carrier).write_bytes(transport)
        paths = []
        for index, value in enumerate(inputs):
            paths.append(os.path.join(self.directory, f"input{index}.bin"))
            Path(paths[-1]).write_bytes(value)
        for path in (artifact, provenance):
            if os.path.exists(path):
                os.unlink(path)
        status = self.driver.build_signed(snapshot, artifact, provenance, carrier, *paths)
        produced = Path(artifact).read_bytes() if os.path.exists(artifact) else None
        if status == 0:
            return "image", produced, Path(provenance).read_bytes()
        if status == 1:
            return "rejected", decode_record([int.from_bytes(produced[k:k + 8], "little") for k in range(0, len(produced), 8)])
        return {2: "declined", 3: "failed"}[status], None

    def test_signed_apks(self):
        """S15e.6i.1 (ADR-357): ``build-signed`` is ``build`` with one SIGN effect, the package's SIGN capability with the
        transport as its value: the signed APK and its provenance, and ``build``'s effect and signing rejections (the
        grant, the declared signing material, no effect, the signer's identity, an invalid transport)."""
        from blake3 import blake3

        from benchmarks.bench_android_managed_bridge import ui_activity_fixture
        from test_xax_build import android_signing_capability
        from xax_apk_signing import encode_private_signing_capability, inspect_apk_v2
        from xax_build import BuildCapability, BuildCapabilityKind, BuildEffect, BuildMode, CapabilityGrant
        from xax_manifest import AndroidManifestSpec, android_manifest_semantics

        signer = android_signing_capability()
        transport = encode_private_signing_capability(signer)
        inputs = {blake3(transport).digest(): transport}

        def snapshot(*, scope=None, grant=True, declare=True, mode=BuildMode.HERMETIC_REPRODUCIBLE, signed=True):
            ui = ui_activity_fixture()
            capability = BuildCapability(BuildCapabilityKind.SIGN, bytes.fromhex(signer.identity_sha256) if scope is None else scope)
            manifest = android_manifest_semantics(AndroidManifestSpec("xax.generated", "xax.generated.XaxActivity", min_sdk=28, target_sdk=35,
                                                                      version_code=1, launcher=True))
            carriers = [ui["ui_semantics"], manifest]
            functions = [ui["activity_callback"], ui["listener_callback"]]
            exports = [ui["activity_export"], ui["listener_export"]]
            module = X.object_with_refs(X.Kind.MODULE, (*functions, *exports, *carriers))
            app = package(b"android-app", (module,), build_entries=((b"apk", ui["activity_callback"]),), capabilities=(capability,))
            profile = build_profile(mode, grants=(CapabilityGrant(b"android-app", capability),) if grant else ())
            target, policy = X.android_arm64_shared_target(), trust_policy()
            kind = ArtifactKind.ANDROID_SIGNED_APK if signed else ArtifactKind.ANDROID_UNSIGNED_APK
            request = build_request(app, b"apk", target, profile, requested_artifacts=(kind,))
            objects = tuple({item.cid: item for item in (*ui["reader"].objects(), *functions, *exports, *carriers, module, app, target, profile, policy,
                                                         request)}.values())
            resolution = resolve_packages(request, objects, policy, b"android-resolver-v1", external_inputs=inputs if declare else None)
            return snapshot_store(resolution, objects), capability

        def expected(reader, capability, value, given):
            try:
                result = build(reader, _request_root(reader), compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1, external_inputs=given,
                               effects=(BuildEffect(b"android-app", capability, value),))
            except X.XaxError as error:
                return "rejected", error.diagnostic
            return "image", result.artifact, result.provenance.envelope()

        garbage = transport[:-1]
        cases = {
            "signed": (snapshot(), transport, inputs),
            "signed, ambient profile": (snapshot(mode=BuildMode.AMBIENT, declare=False), transport, {}),
            "unsigned request": (snapshot(signed=False), transport, inputs),
            "not granted": (snapshot(grant=False), transport, inputs),
            "material not declared": (snapshot(declare=False), transport, {}),
            "other signer": (snapshot(scope=bytes(32)), transport, inputs),
            "short scope": (snapshot(scope=b"\1\2"), transport, inputs),
            "invalid transport": (snapshot(mode=BuildMode.AMBIENT, declare=False), garbage, {}),
        }
        seen = set()
        for name, ((reader, capability), value, given) in cases.items():
            with self.subTest(case=name):
                outcome = self.run_signed(reader.data, value, tuple(given.values()))
                self.assertEqual(outcome, expected(reader, capability, value, given))
                seen.add(outcome[0] if outcome[0] == "image" else outcome[1].rule)
                if name == "signed":
                    self.assertTrue(inspect_apk_v2(outcome[1]).signature_valid)
        self.assertEqual(seen, {"image", "BUILD-CAPABILITY-ISOLATED", "BUILD-SIGNING-MATERIAL-DECLARED", "ANDROID-APK-SIGNER-IDENTITY",
                                "ANDROID-APK-SIGNING-CAPABILITY"})
        # ``build`` of a signed request without the effect: no SIGN effect.
        reader, _capability = snapshot()
        outcome = self.run_build_inputs(reader.data, tuple(inputs.values()))
        self.assertEqual(outcome[0], "rejected")
        self.assertEqual(outcome[1], _expected(reader, inputs)[1])
        self.assertEqual(outcome[1].rule, "ANDROID-APK-SIGNING-CAPABILITY")

    def test_libxposed_jvm_modules(self):
        """S15e.6i.2b (ADR-358): an APK on a JVM target is a libxposed JVM module: the driver keeps its input files' bytes
        and the Android program's libxposed JVM profile builds it; unsigned and signed (``build-signed``), and a declared
        input left out (``BUILD-EXTERNAL-COMPLETE``), each equal to ``build``'s."""
        from blake3 import blake3

        from test_xax_build import android_signing_capability
        from test_xax_selfhost_android_jvm import _archive, _manifest, _module
        from xax_apk_signing import encode_private_signing_capability, inspect_apk_v2
        from xax_build import BuildCapability, BuildCapabilityKind, BuildEffect, decode_request, decode_snapshot

        dex = b"dex\n035\x00" + bytes(range(64))
        library = bytes(range(256)) * 9
        branding = _archive({"res/values/strings.xml": b"<strings/>", "AndroidManifest.xml": _manifest(), "resources.arsc": b"arsc"})
        inputs = {blake3(item).digest(): item for item in (dex, library, branding)}
        signer = android_signing_capability()
        transport = encode_private_signing_capability(signer)

        def snapshot(signed: bool):
            android = {"natives": [["Lorg/example/Policy;", "check", "(I)I"]], "fields": [["Lorg/example/State;", "count", "I"]],
                       "dex": [blake3(dex).hexdigest()], "libraries": {"lib/arm64-v8a/libpolicy.so": blake3(library).hexdigest()},
                       "branding": blake3(branding).hexdigest()}
            if signed:
                android["signer"] = signer.identity_sha256
            reader = _module(android)
            root = decode_snapshot(reader.get(reader.root_cid), reader.get)
            request = reader.get(root.request_root)
            closure = dict(inputs)
            if signed:
                closure[blake3(transport).digest()] = transport
            objects = tuple(reader.objects())
            resolution = resolve_packages(request, objects, reader.get(root.trust_policy_root), root.resolver_identity, external_inputs=closure)
            return snapshot_store(resolution, objects), request, closure

        def expected(reader, request, closure, signed):
            effects = ()
            if signed:
                view = decode_package(reader.get(decode_request(request, reader.get).package_root), reader.get)
                effects = (BuildEffect(view.logical_identity, BuildCapability(BuildCapabilityKind.SIGN, bytes.fromhex(signer.identity_sha256)), transport),)
            try:
                result = build(reader, request.cid, compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1, external_inputs=closure, effects=effects)
            except X.XaxError as error:
                return "rejected", error.diagnostic
            return "image", result.artifact, result.provenance.envelope()

        reader, request, closure = snapshot(False)
        outcome = self.run_build_inputs(reader.data, tuple(closure.values()))
        self.assertEqual(outcome[0], "image")
        self.assertEqual(outcome[1], expected(reader, request, closure, False)[1])
        reader, request, closure = snapshot(True)
        outcome = self.run_signed(reader.data, transport, tuple(closure.values()))
        self.assertEqual(outcome, expected(reader, request, closure, True))
        self.assertTrue(inspect_apk_v2(outcome[1]).signature_valid)
        missing = {digest: data for digest, data in closure.items() if data != library}
        self.assertEqual(self.run_signed(reader.data, transport, tuple(missing.values())), expected(reader, request, missing, True))

    def test_libxposed_jvm_records(self):
        """S15e.6i.3 (ADR-359): the driver builds libxposed JVM modules whose records hold UTF-8 text, values of other kinds
        and floats, with deflated, bzip2 and LZMA branding archives and a library past 20 MB, each equal to ``build``'s."""
        import json
        import random
        import zipfile

        from blake3 import blake3

        from test_xax_selfhost_android_jvm import _manifest
        from test_xax_selfhost_android_records import BASE, _reader, _zip
        from xax_build import decode_snapshot

        manifest = _manifest()
        library = random.Random(359).randbytes(21 << 20)
        cases = []
        for method in (zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
            branding = _zip({"AndroidManifest.xml": manifest, "res/values/strings.xml": b"<resources/>" * 40}, method=method)
            record = {**BASE, "package": "org.exämple.mödule", "module_class": "org.exämple.Mödüle", "version_code": 5.0 if method == 8 else True,
                      "version_name": {"x": [None, 1.5]}, "natives": [["Lorg/é/Pölicy;", "chéck", "(I)I"]], "scopes": "s",
                      "fields": [["Lorg/é/Stäte;", "n", "I"]], "branding": blake3(branding).hexdigest()}
            if method == zipfile.ZIP_DEFLATED:
                record["version_code"] = 3
                record["libraries"] = [["lib/arm64-v8a/libpölicy.so", blake3(library).hexdigest()]]
            cases.append((json.dumps(record, ensure_ascii=False).encode(), [branding] + ([library] if method == zipfile.ZIP_DEFLATED else [])))
        for payload, files in cases:
            with self.subTest(size=len(payload)):
                made = _reader(payload, v2=True)
                root = decode_snapshot(made.get(made.root_cid), made.get)
                request = made.get(root.request_root)
                closure = {blake3(item).digest(): item for item in files}
                objects = tuple(made.objects())
                resolution = resolve_packages(request, objects, made.get(root.trust_policy_root), root.resolver_identity, external_inputs=closure)
                reader = snapshot_store(resolution, objects)
                outcome = self.run_build_inputs(reader.data, tuple(closure.values()))
                self.assertEqual(outcome[0], "image")
                result = build(reader, request.cid, compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1, external_inputs=closure)
                self.assertEqual(outcome[1], result.artifact)

    def run_build_inputs(self, data: bytes, inputs):
        snapshot, artifact, provenance = (os.path.join(self.directory, name) for name in ("snapshot.xax", "artifact.bin", "provenance.bin"))
        Path(snapshot).write_bytes(data)
        paths = []
        for index, value in enumerate(inputs):
            paths.append(os.path.join(self.directory, f"input{index}.bin"))
            Path(paths[-1]).write_bytes(value)
        for path in (artifact, provenance):
            if os.path.exists(path):
                os.unlink(path)
        status = self.driver.build(snapshot, artifact, provenance, *paths)
        produced = Path(artifact).read_bytes() if os.path.exists(artifact) else None
        if status == 1:
            return "rejected", decode_record([int.from_bytes(produced[k:k + 8], "little") for k in range(0, len(produced), 8)])
        return {0: "image", 2: "declined", 3: "failed"}[status], produced

    def test_android_apks(self):
        """S15e.6h.3 (ADR-356): an unsigned APK on an Android shared-object target is the XAX Android program's: the
        artifact and provenance are ``build``'s, for the Activity UIs, the components and the libxposed module profiles;
        the activity-identity and missing-export rejections are the program's, with ``build``'s diagnostics."""
        from xax_android import android_activity_method_ui_semantics

        cases = {
            "activity": _android_snapshot(),
            "method ui": _android_snapshot(ui_semantics=android_activity_method_ui_semantics()),
            "libxposed hook": _android_snapshot(xposed=True),
        }
        for name, reader in cases.items():
            with self.subTest(case=name):
                self.assertBuild(reader)
        for name, reader in (("activity identity", _android_snapshot(activity="xax.generated.Other")), ("missing export", _android_snapshot(drop_export=True))):
            with self.subTest(case=name):
                self.assertEqual(self.assertBuild(reader)[0], "rejected")

    def test_other_paths_decline(self):
        """Android packages on a target other than an Android one, Windows DLLs on a target other than the PE profile, and targets other than the Linux
        x86-64, Linux AArch64, Windows PE32+ and RISC-V raw profiles are ``build``'s other paths: the driver declines and
        writes nothing."""
        from test_xax_linux import _status_program

        program, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        objects, entry = _parts(program)
        cases = {
            "android": _program(objects, {b"image": entry}, target, artifacts=(ArtifactKind.ANDROID_UNSIGNED_APK,)),
            "dll": _program(objects, {b"image": entry}, target, artifacts=(ArtifactKind.WINDOWS_DLL,)),
            "views": _program(objects, {b"image": entry}, X.x86_64_views_exec_target()),
            "riscv dll": _program(objects, {b"image": entry}, X.riscv64_baremetal_target(), artifacts=(ArtifactKind.WINDOWS_DLL,)),
        }
        for name, reader in cases.items():
            with self.subTest(name):
                self.assertEqual(self.run_build(reader.data), ("declined", None))

    def test_an_invalid_store_never_builds(self):
        """A snapshot ``verify_store`` rejects gives the driver's verification record or a decline, never an
        artifact."""
        from test_xax_linux import _status_program

        program, _entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        objects, entry = _parts(program)
        data = bytearray(_program(objects, {b"image": entry}, target).data)
        seen = set()
        for offset in range(64, len(data) - 64, max(1, len(data) // 40)):
            mutated = bytes(data[:offset]) + bytes(((data[offset] + 1) & 0xFF,)) + bytes(data[offset + 1:])
            try:
                X.verify_store(X.StoreReader(mutated))
                continue
            except (X.XaxError, ValueError):
                pass
            outcome = self.run_build(mutated)
            self.assertIn(outcome[0], ("rejected", "declined"))
            seen.add(outcome[0])
        self.assertIn("rejected", seen)

    def test_commands(self):
        """``lower`` is S12e.2's path; an unknown command or argument count fails."""
        from xax_selfhost_driver import target_package
        from test_xax_linux import _status_program
        from xax_linux import compile_linux_executable

        program, entry, target, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
        store, package_path, output = (os.path.join(self.directory, name) for name in ("store.xax", "target.xax", "out.bin"))
        Path(store).write_bytes(program.data)
        Path(package_path).write_bytes(target_package(target))
        self.assertEqual(self.driver.run(store, package_path, output), 0)
        self.assertEqual(Path(output).read_bytes(), compile_linux_executable(program, entry.cid, target.cid).data)
        self.assertEqual(self.driver._process("compile", store, package_path, output), 3)
        self.assertEqual(self.driver._process(store, package_path, output), 3)


if __name__ == "__main__":
    unittest.main()
