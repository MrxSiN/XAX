"""S14b (ADR-285): full-compiler generations of the Linux x86-64 production compiler, and their evidence.

The production compiler on Linux x86-64 is the general driver (``xax_compiler_driver_general.xax``).  Its canonical
build request (``xax_selfhost_compiler.compiler_request``) is resolved and built by the compiler itself:

    C0 (the pinned seed, bootstrap/seed/xaxc-linux-x86_64: the compiler the driver store built itself into; ADR-382)
    C_n resolve <request store> -> snapshot store;  C_n build <snapshot> -> C_n+1, provenance P_n+1     (n = 0, 1, 2)

Every step is a process with no Python inside.  Recorded, raw: every executable's and snapshot's digest and size,
which executable produced which, the provenance envelopes, the bootstrap references (the Python resolver's snapshot,
the bootstrap's own compile of the compiler), a positive and negative corpus run by every generation (C0 to C3, with
the bootstrap's outcome where one is defined), a run of C1 with an empty environment, timings and peak RSS.  B levels
are not written here: ``xax_selfhost.bootstrap_status`` derives them from this record.  Runs with
``XAX_REQUIRE_NATIVE=1``.  Run: ``PYTHONPATH=src:reference:tests:.:.. python benchmarks/bench_full_selfhost.py [--write]``.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOOTSTRAP = HERE.parent / "bootstrap"


def blob_id(data: bytes) -> str:
    """The git object id of ``data`` as a blob."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def probe_record(reader) -> bytes:
    """A structural transaction on a driver store that the ledger does not record: one constant (the type and value of
    the function's first constant) inserted before the first node of the driver function's first block that has
    nodes.  C1 applies it to the committed store, so ordinary evolution (B6) is shown on the frozen store even while
    the ledger holds no structural transaction."""
    import xax_compiler as X
    from xax_selfhost_edit import INSERT_NODE, edit_record

    module = next(item for item in reader.objects() if item.kind == X.Kind.MODULE)
    main = next(reader.get(cid) for cid in module.references if reader.get(cid).kind == X.Kind.FUNCTION)
    graph = X._parse_graph(reader.get(main.references[X.Cursor(main.body, "").uleb()]), reader.get)
    constant = next(node for block in graph.blocks for node in block.nodes if node.operation == X.Operation.CONSTANT)
    block = next(index for index, item in enumerate(graph.blocks) if item.nodes)
    value = int.from_bytes(constant.entity.body[2:], "little")
    return edit_record([(INSERT_NODE, main.cid, block, 0, 0, X.Operation.CONSTANT, (), constant.results[0], value, ())])
EVIDENCE = HERE / "full_selfhost_evidence.json"
sys.path.insert(0, str(HERE.parent / "tests"))
sys.path.insert(0, str(HERE.parent))

STATUS = {0: "image", 1: "rejected", 2: "declined", 3: "failed"}
BOOTSTRAP_DIAGNOSTICS: dict[str, list] = {}  # verify cases: the bootstrap's diagnostic key (``_diagnostic_key``)


def sha(data: bytes | None) -> str | None:
    return None if data is None else hashlib.sha256(data).hexdigest()


def run(executable: Path, arguments: list, outputs: list[Path], environment=None) -> dict:
    """One process: its status, the digests of its outputs, wall time, and peak RSS."""
    for path in outputs:
        if path.exists():
            path.unlink()
    start = time.perf_counter()
    process = subprocess.Popen([str(executable), *(str(item) for item in arguments)], env=environment)
    _pid, status, usage = os.wait4(process.pid, 0)
    seconds = time.perf_counter() - start
    code = os.waitstatus_to_exitcode(status)
    produced = [path.read_bytes() if path.exists() else None for path in outputs]
    return {"status": STATUS.get(code, f"signal {-code}" if code < 0 else f"exit {code}"), "outputs": [sha(item) for item in produced],
            "host_s_nonsemantic": round(seconds, 2), "peak_rss_kib_nonsemantic": usage.ru_maxrss, "_data": produced}


def _outcome(result: dict) -> list:
    return [result["status"], *result["outputs"]]


def corpus(directory: Path):
    """``(name, command, input files {name: bytes}, outputs, reference outcome or None)``: positive and negative."""
    import xax_compiler as X
    from test_xax_linux import _crc_program, _status_program
    from test_xax_selfhost_general import B32, _call, _function, _process, _store
    from test_xax_selfhost_general_build import _expected as build_expected, _parts, _program
    from test_xax_selfhost_general_resolve import _library, _request, expected as resolve_expected
    from blake3 import blake3
    from test_xax_build import fake_signature
    from xax_build import ArtifactKind, DependencyRequirement, package, trust_policy
    from xax_linux import compile_linux_executable
    from xax_selfhost_driver import target_package
    from benchmarks.jsonmin import build_jsonmin
    from benchmarks.linux_chains import build_chains_program

    cases = []

    def root_entry(reader):
        module = next(item for item in reader.objects() if item.kind == X.Kind.MODULE)
        return next(cid for cid in module.references if reader.get(cid).kind == X.Kind.FUNCTION)

    def lower(name, reader, entry_cid, target, kind):
        try:
            reference = ["image", sha(compile_linux_executable(reader, entry_cid, target.cid).data)]
        except X.XaxError as error:
            reference = ["rejected", error.diagnostic.code, error.diagnostic.rule]
        cases.append((name, kind, "lower", {"store": reader.data, "target": target_package(target)}, ["out"], reference))

    status, status_entry, linux, _ = _status_program(lambda b: b.const(X.bits_type(32), 7))
    lower("lower status", status, status_entry.cid, linux, "positive")
    crc, crc_entry, dynamic = _crc_program(X.x86_64_linux_dynamic_exec_target())
    lower("lower crc (dynamic)", crc, crc_entry.cid, dynamic, "positive")
    jsonmin = build_jsonmin()
    lower("lower jsonmin", jsonmin.reader, root_entry(jsonmin.reader), jsonmin.target, "positive")
    chains = build_chains_program(links="index")
    lower("lower chains", chains.reader, root_entry(chains.reader), chains.target, "positive")
    static_crc, static_entry, static = _crc_program(X.x86_64_linux_exec_target())
    lower("lower C import, static profile", static_crc, static_entry.cid, static, "negative")
    pair, items = _function((B32,), (B32, B32), lambda g, b: b.ret(b.params[0], b.params[0]))
    arity, arity_entry = _store(_process([_call(pair, (B32,), (B32, B32))]), linux, *items)
    lower("lower ABI arity", arity, arity_entry.cid, linux, "negative")
    contract, contract_entry = _store(_function((B32,), (B32,), lambda g, b: b.ret(b.params[0])), linux, X.bits_type(64))
    lower("lower process entry contract", contract, contract_entry.cid, linux, "negative")
    views = (BOOTSTRAP / "xax_blake3_compress.xax").read_bytes()
    cases.append(("lower a views program", "positive", "lower", {"store": views, "target": target_package(X.x86_64_views_target())}, ["out"], None))

    for path in sorted(BOOTSTRAP.glob("*.xax")):
        data = path.read_bytes()
        try:
            X.verify_store(X.StoreReader(data))
            reference = ["image", sha(b"")]
        except (X.XaxError, ValueError):
            reference = None
        cases.append((f"verify {path.name}", "positive", "verify", {"store": data}, ["out"], reference))
        if len(data) <= 4 << 20:
            cases.append((f"inspect {path.name}", "positive", "inspect", {"store": data}, ["out"], None))
    for offset in range(0, len(status.data), max(1, len(status.data) // 24)):
        mutated = status.data[:offset] + bytes(((status.data[offset] + 1) & 0xFF,)) + status.data[offset + 1:]
        try:
            X.verify_store(X.StoreReader(mutated))
            continue
        except (X.XaxError, ValueError):
            pass
        cases.append((f"verify mutated status store @{offset}", "negative", "verify", {"store": mutated}, ["out"], None))

    # S15b.1-S15b.2 (ADR-288, ADR-289): verification rejections of objects, types, constants, and the store, chosen by
    # the bootstrap's rule alone (deterministic mutations).  Their bootstrap diagnostics are recorded beside the
    # outcomes (``bootstrap_diagnostic``), not as references: ``xax_selfhost.linux_x86_64_status`` derives B1 from how
    # many of them each generation reproduces exactly; a decline or the driver's own record is no claim.
    from test_xax_selfhost_objects import _sample
    from test_xax_selfhost_render import _bases, _mutated

    object_rules = ("ID-REFERENCE-RESOLVED", "ID-ROOTED-STORE", "GRAPH-CHILD-KIND", "SCHEMA-BODY", "FUNCTION-BODY", "CALL-CONTRACT-BODY",
                    "RECURSION-GROUP-BODY", "TARGET-NATIVE-BODY", "SER-ULEB-TERMINATED", "TARGET-PROFILE-SUPPORTED", "BUILD-KIND", "PACKAGE-NAMED-REFERENCE",
                    "BUILD-REQUEST-REFERENCE-KINDS", "SNAPSHOT-HEADER")
    type_rules = ("TYPE-BITS", "TYPE-FORM-SUPPORTED", "TYPE-BODY", "CONST-BITS-WIDTH", "CONST-BODY", "TYPE-FLOAT-FORMAT", "TYPE-POINTER", "GRAPH-REF-INDEX")
    def entity_kind(reader, entity):
        try:
            return reader.get(bytes.fromhex(entity)).kind
        except (KeyError, ValueError, X.XaxError):
            return None  # the store, or a missing object

    rng, seen = random.Random(288), set()
    bases = _bases(rng)
    for trial in range(400):
        objects, root = bases[trial % len(bases)]
        objects, root = _mutated(rng, objects, root)
        try:
            reader = X.StoreReader(X.write_store(root, list(objects.values())))
            X._PARSED_GRAPHS.clear()
            X.verify_store(reader)
            continue
        except X.XaxError as error:
            diagnostic = error.diagnostic
        except (IndexError, KeyError, TypeError, ValueError):
            continue
        if diagnostic.rule in object_rules and diagnostic.rule not in seen and entity_kind(reader, diagnostic.entity) != X.Kind.GRAPH_FRAGMENT:
            seen.add(diagnostic.rule)
            cases.append((f"verify rejected: {diagnostic.rule}", "negative", "verify", {"store": reader.data}, ["out"], None))
            BOOTSTRAP_DIAGNOSTICS[cases[-1][0]] = _diagnostic_key(diagnostic)
    for trial in range(400):
        made, objects = _sample(rng)
        module = X.object_with_refs(X.Kind.MODULE, [made])
        program = X.object_with_refs(X.Kind.PROGRAM_ROOT, [module])
        try:
            reader = X.StoreReader(X.write_store(program.cid, list({item.cid: item for item in (*objects, module, program)}.values())))
            X._PARSED_GRAPHS.clear()
            X.verify_store(reader)
            continue
        except X.XaxError as error:
            diagnostic = error.diagnostic
        except (IndexError, KeyError, TypeError, ValueError):
            continue
        if diagnostic.rule in type_rules and diagnostic.rule not in seen:
            seen.add(diagnostic.rule)
            cases.append((f"verify rejected: {diagnostic.rule}", "negative", "verify", {"store": reader.data}, ["out"], None))
            BOOTSTRAP_DIAGNOSTICS[cases[-1][0]] = _diagnostic_key(diagnostic)

    # Graph rejections (S15b.3): the S10e mutation corpus of function stores (``test_xax_selfhost_verify``), one case per
    # bootstrap rule, recorded the same way.
    from test_xax_selfhost_verify import MUTATIONS, _store as function_store

    graph_rng = random.Random(266)
    for trial in range(160):
        reader = function_store(graph_rng, MUTATIONS[trial % len(MUTATIONS)])
        if reader is None:
            continue
        try:
            X._PARSED_GRAPHS.clear()
            X.verify_store(reader)
            continue
        except X.XaxError as error:
            diagnostic = error.diagnostic
        except (IndexError, KeyError, TypeError, ValueError):
            continue
        if diagnostic.rule not in seen:
            seen.add(diagnostic.rule)
            cases.append((f"verify rejected: {diagnostic.rule}", "negative", "verify", {"store": reader.data}, ["out"], None))
            BOOTSTRAP_DIAGNOSTICS[cases[-1][0]] = _diagnostic_key(diagnostic)

    # S15b.3d (ADR-313): rejections that quote a decoded declaration or a stack-owner entry's block, one case per rule
    # (``tests/fixtures/declared_rejections``).
    for path in sorted((Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "declared_rejections").glob("*.xax")):
        reader = X.StoreReader(path.read_bytes())
        try:
            X._PARSED_GRAPHS.clear()
            X.verify_store(reader)
            continue
        except X.XaxError as error:
            diagnostic = error.diagnostic
        if diagnostic.rule not in seen:
            seen.add(diagnostic.rule)
            cases.append((f"verify rejected: {diagnostic.rule}", "negative", "verify", {"store": reader.data}, ["out"], None))
            BOOTSTRAP_DIAGNOSTICS[cases[-1][0]] = _diagnostic_key(diagnostic)

    # S15b.3e (ADR-318): graphs calling several different resource callees before their own decision
    # (``test_xax_selfhost_verify_exact.resource_callee_program``): accepted ones, and rejections the bootstrap raises in a
    # callee's graph or in the caller.
    from test_xax_selfhost_verify_exact import resource_callee_program

    callee_rng, accepted, rejected = random.Random(318), 0, 0
    for _trial in range(400):
        data, callees = resource_callee_program(callee_rng)
        if callees < 2:
            continue
        try:
            X._PARSED_GRAPHS.clear()
            X.verify_store(X.StoreReader(data))
            diagnostic = None
        except X.XaxError as error:
            diagnostic = error.diagnostic
        if diagnostic is None and accepted < 3:
            accepted += 1
            cases.append((f"verify resource callees: accepted {accepted}", "positive", "verify", {"store": data}, ["out"], ["image", sha(b"")]))
        elif diagnostic is not None and rejected < 4:
            rejected += 1
            cases.append((f"verify resource callees: {diagnostic.rule} {rejected}", "negative", "verify", {"store": data}, ["out"], None))
            BOOTSTRAP_DIAGNOSTICS[cases[-1][0]] = _diagnostic_key(diagnostic)

    def build(name, reader, kind):
        # The reference is the bootstrap's own path (``build`` asks the XAX programs first since S15e.3-S15e.7).
        from unittest import mock

        import xax_pe
        import xax_selfhost_aarch64_general as A64
        import xax_selfhost_general_accel as ACC
        import xax_selfhost_general_spirv as SPV
        import xax_selfhost_general_wasm as WASM
        import xax_selfhost_x86_64_general as GEN

        import xax_selfhost_jvm as JVM

        accel, spirv, dll, page = ACC.accelerator_artifact, SPV.spirv_module, xax_pe.compile_pe_dll, WASM.browser_page
        jar = JVM.jvm_jar
        module, raw, bare, pe = WASM.wasm_module, GEN.x86_64_raw_image, A64.aarch64_raw_image, xax_pe.compile_pe_executable
        with mock.patch.object(ACC, "accelerator_artifact", lambda r, f, t, frontend="auto": accel(r, f, t, frontend="python")), \
             mock.patch.object(SPV, "spirv_module", lambda r, f, t, frontend="auto": spirv(r, f, t, frontend="python")), \
             mock.patch.object(xax_pe, "compile_pe_dll", lambda r, c, t, reference, frontend="auto": reference()), \
             mock.patch.object(WASM, "browser_page", lambda r, f, t, frontend="auto": page(r, f, t, frontend="python")), \
             mock.patch.object(WASM, "wasm_module", lambda r, f, t, frontend="auto": module(r, f, t, frontend="python")), \
             mock.patch.object(GEN, "x86_64_raw_image", lambda r, f, t, frontend="auto": raw(r, f, t, frontend="python")), \
             mock.patch.object(A64, "aarch64_raw_image", lambda r, f, t, frontend="auto": bare(r, f, t, frontend="python")), \
             mock.patch.object(xax_pe, "compile_pe_executable", lambda r, c, t, frontend="auto": pe(r, c, t, frontend="python")), \
             mock.patch.object(JVM, "jvm_jar", lambda r, f, t, process_entry=False, frontend="auto": jar(r, f, t, process_entry=process_entry,
                                                                                                         frontend="python")), \
             mock.patch.dict(os.environ, BOOTSTRAP_PATHS):
            expected = build_expected(reader)
        reference = (["image", sha(expected[1]), sha(expected[2])] if expected[0] == "image" else ["rejected", expected[1].code, expected[1].rule])
        cases.append((name, kind, "build", {"store": reader.data}, ["artifact", "provenance"], reference))

    objects, entry = _parts(status)
    build("build snapshot", _program(objects, {b"image": entry}, linux), "positive")
    build("build: the root is no snapshot", status, "negative")
    build("build: external inputs", _program(objects, {b"image": entry}, linux, external_inputs={blake3(b"x").digest(): b"x"}), "negative")
    module = X.object_with_refs(X.Kind.MODULE, (entry,))
    app = package(b"app", (module,), build_entries=((b"image", entry),))
    policy = trust_policy(require_package_signatures=True, accepted_algorithms=(b"test-blake3",), accepted_signers=(b"test-key",))
    build("build: required signatures", _program(objects, {b"image": entry}, linux, policy=policy, signatures=(fake_signature(app),),
                                                 verifier=lambda *_: True), "negative")
    build("build: an unsupported artifact", _program(objects, {b"image": entry}, linux, artifacts=(ArtifactKind.ACCELERATOR_DEPLOYMENT,)), "negative")
    # S15e.1 (ADR-308): RISC-V raw images, lowered by the XAX RISC-V backend program in the driver.
    from xax_graph_builder import GraphBuilder

    b64 = X.bits_type(64)
    graph = GraphBuilder()
    block = graph.block(b64, b64)
    block.ret(block.op1(X.Operation.MUL_WRAP, (block.op1(X.Operation.ADD_WRAP, block.params, b64), block.const(b64, 7)), b64))
    rv_entry, rv_objects = graph.function((b64, b64), (b64,)), (*graph.objects.values(), b64)
    build("build: a RISC-V raw image", _program(rv_objects, {b"image": rv_entry}, X.riscv64_baremetal_target()), "positive")
    build("build: a RISC-V views image", _program(rv_objects, {b"image": rv_entry}, X.riscv64_views_target()), "positive")
    build("build: a RISC-V unsupported artifact", _program(rv_objects, {b"image": rv_entry}, X.riscv64_baremetal_target(),
                                                           artifacts=(ArtifactKind.ACCELERATOR_DEPLOYMENT,)), "negative")
    build("build: a program the RISC-V profile cannot lower", _program(objects, {b"image": entry}, X.riscv64_baremetal_target()), "negative")
    # S15e.2 (ADR-315, ADR-316): Linux AArch64 ELF executables, lowered by the XAX AArch64 program in the driver.
    from test_xax_linux_aarch64 import _status_program as aarch64_status
    from test_xax_selfhost_aarch64 import frame_programs

    for name, dynamic in (("static", False), ("dynamic", True)):
        a64, _entry, a64_target, _value = aarch64_status(lambda b: b.const(X.bits_type(32), 7), dynamic=dynamic)
        a64_objects, a64_entry = _parts(a64)
        build(f"build: a Linux AArch64 {name} executable", _program(a64_objects, {b"image": a64_entry}, a64_target), "positive")
    frame, _entry, frame_target = next(iter(frame_programs(1, 20261017)))
    frame_objects, frame_entry = _parts(frame)
    build("build: a Linux AArch64 frame-path executable (floats, products, a sum)", _program(frame_objects, {b"image": frame_entry}, frame_target), "positive")
    build("build: a Linux AArch64 unsupported artifact", _program(a64_objects, {b"image": a64_entry}, a64_target, artifacts=(ArtifactKind.JVM_LIBRARY_JAR,)),
          "negative")
    from xax_linux_aarch64 import c_function

    strlen = c_function(b"libc.so.6", b"strlen", (X.bits_type(64),), (X.bits_type(64),))
    c_import, _entry, c_target, _value = aarch64_status(lambda b: b.op1(X.Operation.INT_TRUNCATE, (b.op1(
        X.Operation.CALL_FOREIGN, (b.const(X.bits_type(64), 0),), X.bits_type(64), entity=strlen),), X.bits_type(32)))
    c_objects, c_entry = _parts(c_import)
    build("build: a C import on the static AArch64 profile", _program(c_objects, {b"image": c_entry}, c_target), "negative")
    # S15e.3 (ADR-317): Windows PE32+ executables, lowered by the general x86-64 program in the driver.
    from test_xax_pe import hosted_fixture, thread_callback_fixture

    for name, fixture in (("hosted", hosted_fixture), ("thread callback", thread_callback_fixture)):
        pe, _entry, pe_target = fixture()
        pe_objects, pe_entry = _parts(pe)
        build(f"build: a Windows PE32+ {name} executable", _program(tuple(o for o in pe_objects if o.cid != pe_target.cid), {b"image": pe_entry}, pe_target),
              "positive")
    build("build: a Linux process entry on the Windows PE32+ profile", _program(objects, {b"image": entry}, X.x86_64_windows_pe_target()), "negative")
    # S15e.3b (ADR-320): Windows DLLs; S15e.7 (ADR-321): accelerator deployments and SPIR-V modules, all lowered by the
    # general x86-64 program in the driver (images and rejections from the differential corpora).
    from accel_corpus import accel_case
    from dll_corpus import dll_case
    from spirv_corpus import spirv_case

    target_rng, wanted = random.Random(320), {"dll": 0, "dll rejected": 0, "accelerator": 0, "accelerator rejected": 0}

    while min(wanted.values()) < 2:
        reader, what = dll_case(target_rng)
        key = "dll" if what == "constructed" else "dll rejected"
        if wanted[key] < 2:
            wanted[key] += 1
            build(f"build: a Windows DLL ({what}) {wanted[key]}", reader, "positive" if key == "dll" else "negative")
        reader, change = accel_case(target_rng)
        key = "accelerator" if change == "none" else "accelerator rejected"
        if wanted[key] < 2:
            wanted[key] += 1
            build(f"build: an accelerator deployment ({change}) {wanted[key]}", reader, "positive" if key == "accelerator" else "negative")
    for kernel_name in ("collatz", "mix", "trap"):
        while True:
            reader, kernel, spirv_target, name = spirv_case(target_rng)
            if name == kernel_name:
                break
        spirv_objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != spirv_target.cid)
        build(f"build: a SPIR-V {kernel_name} kernel", _program(spirv_objects, {b"image": kernel}, spirv_target), "positive")
    # S15e.4 (ADR-322): browser pages, lowered by the general x86-64 program in the driver.
    from wasm_corpus import wasm_case

    for page_name in ("fib", "random", "random", "memory", "forged_import"):
        while True:
            reader, page_entry, page_target, name = wasm_case(target_rng)
            if name == page_name:
                break
        page_objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != page_target.cid)
        build(f"build: a browser page ({page_name})", _program(page_objects, {b"image": page_entry}, page_target),
              "positive" if page_name in ("fib", "random") else "negative")
    # S15f (ADR-324): raw Wasm modules and Windows load images, lowered by the general x86-64 program in the driver.
    from x86_raw_corpus import x86_raw_case

    for raw_kind in ("wasi", "plain", "legacy"):
        reader, raw_entry, raw_target, raw_name = wasm_case(target_rng, raw_kind)
        raw_objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != raw_target.cid)
        build(f"build: a {raw_kind} Wasm module ({raw_name})", _program(raw_objects, {b"image": raw_entry}, raw_target),
              "positive" if raw_name == "random" else "negative")
    for _ in range(3):
        reader, raw_entry, raw_target, raw_name = x86_raw_case(target_rng)
        raw_objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != raw_target.cid)
        build(f"build: a Windows load image ({raw_name})", _program(raw_objects, {b"image": raw_entry}, raw_target),
              "negative" if raw_name.endswith("unsupported") else "positive")
    # S15f.4 (ADR-325): bare-metal AArch64 images, lowered by the AArch64 program in the driver.
    from aarch64_raw_corpus import aarch64_raw_case

    for raw_kind in ("legacy", "eligible", "general"):
        reader, raw_entry, raw_target, raw_name = aarch64_raw_case(target_rng, raw_kind)
        raw_objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != raw_target.cid)
        build(f"build: a bare-metal AArch64 image ({raw_name})", _program(raw_objects, {b"image": raw_entry}, raw_target), "positive")
    # S15e.3b (ADR-326): PE32+ functions on the hosted legacy register path, lowered by the general x86-64 program.
    from pe_legacy_corpus import pe_legacy_case

    for fault in (None, None, "abi"):
        reader, pe_entry, pe_target, pe_name = pe_legacy_case(target_rng, fault)
        pe_objects = tuple(item for item in reader.objects() if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and item.cid != pe_target.cid)
        build(f"build: a PE32+ legacy register path program ({pe_name})", _program(pe_objects, {b"image": pe_entry}, pe_target),
              "negative" if fault else "positive")

    def resolve(name, reader, kind):
        expected = resolve_expected(reader)
        reference = ["image", sha(expected[1])] if expected[0] == "store" else ["rejected", expected[1].code, expected[1].rule]
        cases.append((name, kind, "resolve", {"store": reader.data}, ["out"], reference))

    base, base_objects = _library(b"base", 1)
    resolve("resolve with dependencies", _request(objects, entry, linux, dependencies=(DependencyRequirement.exact(base), DependencyRequirement.logical(b"base")),
                                                  extra=(base, *base_objects)), "positive")
    resolve("resolve: a missing logical identity", _request(objects, entry, linux, dependencies=(DependencyRequirement.logical(b"absent"),)), "negative")

    # S15c (ADR-299 to ADR-302): grants, external input files, Ed25519 signatures, capacities.
    import xax_ed25519 as ED
    from test_xax_selfhost_s15c import _Fixture, build_expected as build_with, resolve_expected as resolve_with
    from xax_build import BuildCapability, BuildCapabilityKind, CapabilityGrant, signature

    fixture = _Fixture()
    read = BuildCapability(BuildCapabilityKind.READ_OBJECT)

    def resolve_inputs(name, reader, kind, values=()):
        expected = resolve_with(reader, values)
        reference = ["image", sha(expected[1])] if expected[0] == "store" else ["rejected", expected[1].code, expected[1].rule]
        cases.append((name, kind, "resolve", {"store": reader.data}, ["out"], reference, list(values)))
        return expected

    def build_inputs(name, reader, kind, values=()):
        expected = build_with(reader, values)
        reference = (["image", sha(expected[1]), sha(expected[2])] if expected[0] == "image" else ["rejected", expected[1].code, expected[1].rule])
        cases.append((name, kind, "build", {"store": reader.data}, ["artifact", "provenance"], reference, list(values)))

    resolve_inputs("resolve: a declared grant", fixture.request_store(capabilities=(read,), grants=(CapabilityGrant(b"app", read),)), "positive")
    resolve_inputs("resolve: an undeclared grant", fixture.request_store(grants=(CapabilityGrant(b"app", read),)), "negative")
    values = (b"input one", bytes(4096))
    resolved = resolve_inputs("resolve with external inputs", fixture.request_store(), "positive", values)
    build_inputs("build with external inputs", X.StoreReader(resolved[1]), "positive", values)
    build_inputs("build: an external input missing", X.StoreReader(resolved[1]), "negative", values[:1])
    secret = bytes(range(32))
    key, app = ED.public_key(secret), fixture.app()
    ed_policy = trust_policy(require_package_signatures=True, accepted_algorithms=(ED.ALGORITHM,), accepted_signers=(key,))
    build_inputs("build: Ed25519-signed", fixture.signed_snapshot((signature(app, ED.ALGORITHM, key, ED.sign(secret, app.cid)),), ed_policy),
                 "positive")
    build_inputs("build: a forged Ed25519 signature",
                 fixture.signed_snapshot((signature(app, ED.ALGORITHM, key, ED.sign(bytes(32), app.cid)),), ed_policy), "negative")
    # S15c.5 (ADR-309): resolution under a trust file's policy and signatures (the trust file goes first among the files).
    from test_xax_selfhost_s15c import trusted_expected
    from xax_selfhost_resolve import trust_file

    def resolve_trusted(name, reader, kind, trust):
        expected = trusted_expected(reader, trust)
        reference = ["image", sha(expected[1])] if expected[0] == "store" else ["rejected", expected[1].code, expected[1].rule]
        cases.append((name, kind, "resolve-trusted", {"store": reader.data}, ["out"], reference, [trust]))

    signed_app = signature(app, ED.ALGORITHM, key, ED.sign(secret, app.cid))
    resolve_trusted("resolve-trusted: Ed25519-signed", fixture.request_store(), "positive", trust_file(ed_policy, (signed_app,)))
    resolve_trusted("resolve-trusted: unsigned", fixture.request_store(), "negative", trust_file(ed_policy))
    # S15g (ADR-358): JVM JARs (S15e.5), unsigned and signed APKs (S15e.6h, S15e.6i.1) and libxposed JVM modules
    # (S15e.6i.2), each against the bootstrap's own path.
    from unittest import mock

    from test_xax_jvm import _hello_program
    from xax_artifact import XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1

    hello_entry, hello_objects = _hello_program(7)
    for jar_name, kinds, jar_kind in (("executable", (ArtifactKind.JVM_EXECUTABLE_JAR,), "positive"), ("library", (ArtifactKind.JVM_LIBRARY_JAR,), "positive"),
                                      ("two JARs", (ArtifactKind.JVM_LIBRARY_JAR, ArtifactKind.JVM_EXECUTABLE_JAR), "negative")):
        build(f"build: a JVM JAR ({jar_name})", _program(hello_objects, {b"image": hello_entry}, X.jvm_classfile_target(), artifacts=kinds), jar_kind)
    from benchmarks.bench_android_managed_bridge import ui_activity_fixture
    from test_xax_build import android_signing_capability
    from xax_apk_signing import encode_private_signing_capability
    from xax_build import BuildCapability as Capability, BuildCapabilityKind as CapabilityKind, BuildEffect, CapabilityGrant as Grant
    from xax_build import build as build_with_effects, build_profile, build_request, decode_package, decode_request, resolve_packages, snapshot_store
    from xax_manifest import AndroidManifestSpec, android_manifest_semantics

    signer = android_signing_capability()
    transport = encode_private_signing_capability(signer)
    sign = Capability(CapabilityKind.SIGN, bytes.fromhex(signer.identity_sha256))

    def apk_snapshot(signed: bool, activity: str = "xax.generated.XaxActivity"):
        ui = ui_activity_fixture()
        manifest = android_manifest_semantics(AndroidManifestSpec("xax.generated", activity, min_sdk=28, target_sdk=35, version_code=1, launcher=True))
        functions, exports = [ui["activity_callback"], ui["listener_callback"]], [ui["activity_export"], ui["listener_export"]]
        apk_module = X.object_with_refs(X.Kind.MODULE, (*functions, *exports, ui["ui_semantics"], manifest))
        apk_app = package(b"android-app", (apk_module,), build_entries=((b"apk", ui["activity_callback"]),), capabilities=(sign,) if signed else ())
        profile = build_profile(grants=(Grant(b"android-app", sign),) if signed else ())
        target, apk_policy = X.android_arm64_shared_target(), trust_policy()
        kind = ArtifactKind.ANDROID_SIGNED_APK if signed else ArtifactKind.ANDROID_UNSIGNED_APK
        request = build_request(apk_app, b"apk", target, profile, requested_artifacts=(kind,))
        apk_objects = tuple({item.cid: item for item in (*ui["reader"].objects(), *functions, *exports, ui["ui_semantics"], manifest, apk_module, apk_app,
                                                         target, profile, apk_policy, request)}.values())
        closure = {blake3(transport).digest(): transport} if signed else None
        return snapshot_store(resolve_packages(request, apk_objects, apk_policy, b"android-resolver-v1", external_inputs=closure), apk_objects), request

    def signed_case(name, reader, request, kind, files, closure):
        """``build-signed``: the transport, then the external input files; the reference is ``build`` with the SIGN effect."""
        view = decode_package(reader.get(decode_request(request, reader.get).package_root), reader.get)
        signers = [item for item in view.capabilities if item.kind == CapabilityKind.SIGN]
        try:
            with mock.patch.dict(os.environ, BOOTSTRAP_PATHS):
                result = build_with_effects(reader, request.cid, compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1, external_inputs=closure,
                                            effects=(BuildEffect(view.logical_identity, signers[0], transport),))
            reference = ["image", sha(result.artifact), sha(result.provenance.envelope())]
        except X.XaxError as error:
            reference = ["rejected", error.diagnostic.code, error.diagnostic.rule]
        cases.append((name, kind, "build-signed", {"store": reader.data}, ["artifact", "provenance"], reference, [transport, *files]))

    build("build: an unsigned APK", apk_snapshot(False)[0], "positive")
    build("build: an APK whose manifest names another activity", apk_snapshot(False, "xax.generated.Other")[0], "negative")
    signed_reader, signed_request = apk_snapshot(True)
    signed_case("build-signed: a signed APK", signed_reader, signed_request, "positive", [transport], {blake3(transport).digest(): transport})
    with mock.patch.dict(os.environ, BOOTSTRAP_PATHS):  # the transport given only as the declared input: no SIGN effect
        build_inputs("build: a signed APK without the SIGN effect", signed_reader, "negative", (transport,))
    from test_xax_selfhost_android_jvm import _archive, _manifest, _module
    from xax_build import decode_snapshot

    dex, library = b"dex\n035\x00" + bytes(range(64)), bytes(range(256)) * 9
    branding = _archive({"res/values/strings.xml": b"<strings/>", "AndroidManifest.xml": _manifest(), "resources.arsc": b"arsc"})
    module_inputs = {blake3(item).digest(): item for item in (dex, library, branding)}

    def module_snapshot(signed: bool):
        android = {"natives": [["Lorg/example/Policy;", "check", "(I)I"]], "fields": [["Lorg/example/State;", "count", "I"]],
                   "dex": [blake3(dex).hexdigest()], "libraries": {"lib/arm64-v8a/libpolicy.so": blake3(library).hexdigest()},
                   "branding": blake3(branding).hexdigest(), **({"signer": signer.identity_sha256} if signed else {})}
        constructed = _module(android)
        root = decode_snapshot(constructed.get(constructed.root_cid), constructed.get)
        request = constructed.get(root.request_root)
        closure = {**module_inputs, **({blake3(transport).digest(): transport} if signed else {})}
        module_objects = tuple(constructed.objects())
        resolution = resolve_packages(request, module_objects, constructed.get(root.trust_policy_root), root.resolver_identity, external_inputs=closure)
        return snapshot_store(resolution, module_objects), request, closure

    module_reader, _request, module_closure = module_snapshot(False)
    with mock.patch.dict(os.environ, BOOTSTRAP_PATHS):
        build_inputs("build: a libxposed JVM module", module_reader, "positive", tuple(module_closure.values()))
    signed_module, signed_module_request, signed_closure = module_snapshot(True)
    signed_case("build-signed: a signed libxposed JVM module", signed_module, signed_module_request, "positive",
                list(module_inputs.values()) + [transport], signed_closure)
    signed_case("build-signed: a libxposed JVM module missing an input", signed_module, signed_module_request, "negative",
                [dex, branding, transport], {digest: data for digest, data in signed_closure.items() if data != library})

    # Issue #160 (ADR-436): a libxposed module whose jvm-ldc string holds a non-ASCII character. The reference accepts
    # printable ASCII only, so the case has no reference outcome; the native compiler builds it.
    from xax_construct import construct

    readers = ["jvm:Lio/github/libxposed/api/XposedInterface;", "jvm:Lio/github/libxposed/api/XposedModuleInterface$PackageReadyParam;"]
    printed = construct({"format": "xax-construct-v1", "platform": "android-libxposed",
                         "functions": [{"name": "main", "params": readers, "returns": [], "blocks": [{"params": readers, "nodes": [
                             ["call.foreign", [], ["jvm:Ljava/io/PrintStream;"], {"entity": {"jvm": ["jvm-getstatic", "java/lang/System", "out:Ljava/io/PrintStream;"]}}],
                             ["call.foreign", [], ["jvm:Ljava/lang/String;"], {"entity": {"jvm": ["jvm-ldc", "java/lang/String", "↓ down"]}}],
                             ["call.foreign", ["n0", "n1"], [], {"entity": {"jvm": ["jvm-invokevirtual", "java/io/PrintStream", "println(Ljava/lang/String;)V"]}}]],
                             "end": ["ret", []]}]}],
                         "package": {"name": "repro", "entries": {"app": "main"}, "release": "app",
                                     "android": {"package": "org.example.repro", "module_class": "org.example.Repro", "scopes": ["system"], "version_code": 1}}})
    cases.append(("build: a libxposed module with a non-ASCII jvm-ldc string", "positive", "build", {"store": printed.reader.data}, ["artifact", "provenance"], None))
    cases.append(("verify: a store past the driver's capacity", "negative", "verify", {"store": bytes(65 << 20)}, ["out"], None))
    cases.append(("unknown command", "negative", "compile", {"store": status.data}, ["out"], None))
    return cases


# S15g (ADR-358): the bootstrap's own Android and signing paths (``build`` asks the XAX programs first).
BOOTSTRAP_PATHS = {"XAX_ANDROID_PYTHON": "1", "XAX_APK_SIGNER_PYTHON": "1"}


def _diagnostic_key(diagnostic) -> list:
    """A rejection's code, rule, and the digest of the whole diagnostic (entity, values and their types, dependencies,
    repair neighborhood): equal digests are equal diagnostics."""
    whole = (diagnostic.code, diagnostic.entity, diagnostic.rule, diagnostic.expected, diagnostic.actual, tuple(diagnostic.dependencies),
             tuple(diagnostic.repair_neighborhood))
    return [diagnostic.code, diagnostic.rule, sha(repr(whole).encode())]


def run_case(executable: Path, directory: Path, case) -> dict:
    name, _kind, command, inputs, outputs, _reference, *extra = case
    paths = {}
    for key, data in inputs.items():
        paths[key] = directory / f"{key}.xax"
        paths[key].write_bytes(data)
    out = [directory / f"{item}.bin" for item in outputs]
    files = []  # S15c.2: external input files after the outputs
    for k, data in enumerate(extra[0] if extra else ()):
        files.append(directory / f"input{k}.bin")
        files[-1].write_bytes(data)
    arguments = [command, *paths.values(), *out, *files]
    return run(executable, arguments, out)


def measure() -> dict:
    import xax_compiler as X
    import xax_native
    from xax_artifact import XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1
    from xax_build import build, decode_provenance, resolve_packages, snapshot_store
    from xax_linux import compile_linux_executable
    from xax_selfhost_compiler import compiler_request
    from xax_selfhost_driver import GENERAL_STORE_PATH, NativeGeneralDriver, decode_inspection
    from xax_selfhost_resolve import POLICY, RESOLVER_IDENTITY

    directory = Path(tempfile.mkdtemp(prefix="xax-full-selfhost-"))
    driver = X.StoreReader(GENERAL_STORE_PATH.read_bytes())
    request_store, request = compiler_request(driver)
    request_path = directory / "compiler-request.xax"
    request_path.write_bytes(request_store.data)

    # The bootstrap references.
    start = time.perf_counter()
    candidates = (*request_store.objects(), POLICY)
    reference_snapshot = snapshot_store(resolve_packages(request, candidates, POLICY, RESOLVER_IDENTITY), candidates).data
    python_resolve_s = time.perf_counter() - start
    module = next(item for item in driver.objects() if item.kind == X.Kind.MODULE)
    entry = next(driver.get(cid) for cid in module.references if driver.get(cid).kind == X.Kind.FUNCTION)
    start = time.perf_counter()
    try:
        python_compile = compile_linux_executable(driver, entry.cid, X.x86_64_linux_exec_target().cid, frontend="python").data
        python_compile_outcome = ["image", sha(python_compile)]
    except X.XaxError as error:  # ADR-382: the Python reference does not lower operation 77 (ledger 0009)
        python_compile, python_compile_outcome = None, ["rejected", error.diagnostic.code, error.diagnostic.rule]
    python_compile_s = time.perf_counter() - start

    # C0: the pinned seed (ADR-382).
    start = time.perf_counter()
    seed = NativeGeneralDriver()
    seed_s = time.perf_counter() - start
    # The bootstrap's own compile of the compiler: the Python reference's where it lowers the driver, else the pinned
    # seed, the bootstrap since ADR-286, which is the compiler the driver store built itself into (ADR-382).
    reference_compiler = python_compile if python_compile is not None else seed.executable
    executables = [Path(seed.path)]
    generations = []
    for n in range(3):
        producer = executables[-1]
        snapshot_path, artifact, provenance = directory / f"snapshot{n}.xax", directory / f"C{n + 1}", directory / f"P{n + 1}.bin"
        resolved = run(producer, ["resolve", request_path, snapshot_path], [snapshot_path])
        built = run(producer, ["build", snapshot_path, artifact, provenance], [artifact, provenance])
        snapshot_bytes, (artifact_bytes, provenance_bytes) = resolved["_data"][0], built["_data"]
        record = {
            "generation": n + 1, "producer": f"C{n}", "producer_sha256": sha(producer.read_bytes()),
            "resolve": {key: value for key, value in resolved.items() if key != "_data"},
            "build": {key: value for key, value in built.items() if key != "_data"},
            "snapshot_sha256": sha(snapshot_bytes), "snapshot_equals_python_resolver": snapshot_bytes == reference_snapshot,
            "artifact_sha256": sha(artifact_bytes), "artifact_bytes": None if artifact_bytes is None else len(artifact_bytes),
            "provenance_sha256": sha(provenance_bytes),
        }
        if snapshot_bytes is not None and provenance_bytes is not None:
            snapshot = X.StoreReader(snapshot_bytes)
            view = decode_provenance(X.decode_object(provenance_bytes, "provenance"), X.store_resolver(snapshot))
            record["provenance"] = {"cid": X.decode_object(provenance_bytes, "provenance").cid.hex(), "snapshot_root": view.snapshot_root.hex(),
                                    "request_root": view.request_root.hex(), "target_root": view.target_root.hex(), "profile_root": view.profile_root.hex(),
                                    "artifact_digest_blake3": view.artifact_digest.hex(), "compiler_identity": view.compiler_identity.hex(),
                                    "lowering_identity": view.lowering_identity.hex()}
            if n == 0 and python_compile is not None:
                python_build = build(snapshot, view.request_root, compiler_identity=XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1)
                record["equals_python_build"] = python_build.artifact == artifact_bytes and python_build.provenance.envelope() == provenance_bytes
        generations.append(record)
        if built["status"] != "image":
            break
        os.chmod(artifact, 0o755)
        executables.append(artifact)

    # A run of C1 with an empty environment: no PATH, no PYTHONPATH, nothing inherited.
    empty = {}
    if len(executables) > 1:
        bare = run(executables[1], ["resolve", request_path, directory / "bare-snapshot.xax"], [directory / "bare-snapshot.xax"], environment=empty)
        empty_run = {"environment": "empty (no PATH, no PYTHONPATH)", "status": bare["status"], "snapshot_sha256": bare["outputs"][0]}
    else:
        empty_run = None

    # The corpus, run by every generation.
    cases = corpus(directory)
    rows = []
    for case in cases:
        name, kind, command, _inputs, _outputs, reference, *_extra = case
        outcomes = {}
        for index, executable in enumerate(executables):
            result = run_case(executable, directory, case)
            outcome = _outcome(result)
            if result["status"] == "rejected" and result["_data"][0] is not None:
                from xax_selfhost_diagnostics import decode_record

                data = result["_data"][0]
                diagnostic = decode_record([int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)])
                outcome = ["rejected", *(_diagnostic_key(diagnostic) if command == "verify" else (diagnostic.code, diagnostic.rule))]
            if command == "inspect" and result["status"] == "image":
                outcome = ["image", sha(json.dumps(decode_inspection(result["_data"][0]), sort_keys=True).encode())]
            outcomes[f"C{index}"] = outcome
        row = {"case": name, "kind": kind, "command": command, "outcomes": outcomes, "reference": reference}
        if name in BOOTSTRAP_DIAGNOSTICS:
            row["bootstrap_diagnostic"] = BOOTSTRAP_DIAGNOSTICS[name]
        rows.append(row)

    # W2 (ADR-361): ordinary evolution on the frozen stores.  C1, the first self-built compiler, replays every ledger
    # transaction with its own ``edit`` from the store it started at (the committed file, or git's copy of an earlier
    # one) and must make the store the ledger records, which its ``verify`` accepts.  No builder baseline exists.
    evolution = None
    if len(executables) > 1:
        from xax_selfhost_edit import STRUCTURAL, apply_reference, parse_record

        evolve = BOOTSTRAP / "evolution" / "evolve.sh"
        listed = subprocess.run(["sh", str(evolve), "ledger", "transactions", str(BOOTSTRAP)], capture_output=True, text=True, check=True)
        ledger = [(BOOTSTRAP / "evolution" / name, store, before, after) for name, store, before, after in (line.split() for line in listed.stdout.splitlines())]

        names = {1: "SetOperation", 2: "SetConstant", 3: "ReplaceReference", 4: "ReplaceUse", 5: "DeleteNode", 6: "InsertPureNode",
                 7: "SetResultType", 8: "DisconnectEdgeArgument", 9: "ConnectEdgeArgument"}
        transactions = []
        made = {}  # store -> (blob, bytes) of C1's last replayed result: the start of a chained transaction git lacks
        for index, (record, store, before, after) in enumerate(ledger):
            data = (BOOTSTRAP / store).read_bytes()
            if blob_id(data) != before:  # git's copy of an earlier store
                fetched = subprocess.run(["git", "cat-file", "blob", before], cwd=BOOTSTRAP, capture_output=True, check=False)
                data = fetched.stdout if fetched.returncode == 0 and blob_id(fetched.stdout) == before else None
            if data is None and made.get(store, (None,))[0] == before:
                data = made[store][1]
            row = {"record": record.name, "store": store, "before": before, "after": after, "record_sha256": sha(record.read_bytes())}
            if record.read_bytes()[:2] == b"R ":  # N0.4 (ADR-372): native batch text; xaxc edit parses it
                lines = record.read_text().splitlines()
                row["mutations"] = sum(line.split(" ", 1)[0] in ("define", "replace") for line in lines)
                row["kinds"] = ["NativeBatch"]
            else:
                row["mutations"] = len(parse_record(record.read_bytes())[1])
                row["kinds"] = sorted({names[kind] for kind, *_fields in parse_record(record.read_bytes())[1]})
            if data is None:
                row["edit"] = "unavailable: git does not hold the earlier store"
                transactions.append(row)
                continue
            path, output, verified = directory / f"evolve-{index}.xax", directory / f"evolve-{index}-next.xax", directory / f"evolve-{index}.bin"
            path.write_bytes(data)
            result = run(executables[1], ["edit", path, record, output], [output])
            row["edit"] = {key: value for key, value in result.items() if key != "_data"}
            row["equals_ledger"] = result["status"] == "image" and blob_id(output.read_bytes()) == after
            if result["status"] == "image":
                made[store] = (blob_id(output.read_bytes()), output.read_bytes())
                row["verify"] = run(executables[1], ["verify", output, verified], [verified])["status"]
            transactions.append(row)
        # A structural transaction the ledger does not record, applied by C1 to the committed driver store: its store
        # must equal the Python reference engine's and verify (``probe_record``).
        committed = X.StoreReader(GENERAL_STORE_PATH.read_bytes())
        probe = directory / "evolve-probe.edit"
        probe.write_bytes(probe_record(committed))
        output, verified = directory / "evolve-probe.xax", directory / "evolve-probe.bin"
        result = run(executables[1], ["edit", GENERAL_STORE_PATH, probe, output], [output])
        probed = {"record_sha256": sha(probe.read_bytes()), "kinds": sorted({names[kind] for kind, *_fields in parse_record(probe.read_bytes())[1]}),
                  "edit": {key: value for key, value in result.items() if key != "_data"}}
        probed["equals_reference"] = result["status"] == "image" and output.read_bytes() == apply_reference(committed, probe.read_bytes()).data
        probed["verify"] = run(executables[1], ["verify", output, verified], [verified])["status"] if result["status"] == "image" else None
        replayed = [*transactions, probed]
        evolution = {"format": "xax-evolution-replay-v2", "replayed_by": "C1",
                     "baseline": "the frozen stores (bootstrap/evolution/LEDGER baselines, ADR-361)",
                     "ledger_heads_equal_committed": subprocess.run(["sh", str(evolve), "check"], capture_output=True).returncode == 0, "transactions": transactions, "probe": probed,
                     "structural": any(set(item["kinds"]) & {names[kind] for kind in STRUCTURAL} for item in replayed)}

    def elf_interpreter(path: Path) -> bool:
        data = path.read_bytes()
        count, size, offset = int.from_bytes(data[56:58], "little"), int.from_bytes(data[54:56], "little"), int.from_bytes(data[32:40], "little")
        return any(int.from_bytes(data[offset + k * size:offset + k * size + 4], "little") == 3 for k in range(count))

    return {
        "format": "xax-full-selfhost-evidence-v1",
        "label": "EXECUTED",
        "adr": "ADR-285",
        "host_nonsemantic": f"{platform.system()} {platform.machine()} Python {platform.python_version()}",
        "scope": {
            "name": "linux_x86_64_production_compiler",
            "compiler": "the general driver (xax_compiler_driver_general.xax): verify, inspect, resolve, resolve-trusted, build, lower, edit",
            "targets": ["x86_64-linux-elf-exec-v1", "x86_64-linux-elf-dynexec-v1", "x86_64-linux-views-v1/v2", "x86_64-linux-views-exec-v1",
                        "RISC-V raw images (architecture 6, format 1; S15e.1)",
                        "aarch64-linux-elf-exec-v1, aarch64-linux-elf-dynexec-v1 (S15e.2)", "x86_64-windows-pe-v1 executables (S15e.3)",
                        "Windows PE32+ DLLs (S15e.3b)", "browser pages (S15e.4)", "JVM library and executable JARs (S15e.5)",
                        "unsigned and signed Android APKs (S15e.6h, S15e.6i.1)", "libxposed JVM modules (S15e.6i.2)",
                        "accelerator deployments and SPIR-V modules (S15e.7)",
                        "raw Wasm modules, Windows load images and bare-metal AArch64 images (S15f)"],
            # S15g (ADR-358): every target and artifact ``build`` makes is the production compiler's.
            "outside_scope": None,
        },
        "spec_revision": "XAX_SPEC.md §16",
        "compiler": {"store": GENERAL_STORE_PATH.name, "store_sha256": sha(driver.data), "semantic_root": driver.root_cid.hex(),
                     "request_store_sha256": sha(request_store.data), "request_root": request.cid.hex(),
                     "target_root": X.x86_64_linux_exec_target().cid.hex(), "resolver_identity": RESOLVER_IDENTITY.decode(),
                     "policy_root": POLICY.cid.hex(), "compiler_identity": XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1.hex()},
        # ADR-382: C0 is the pinned seed.  The views backend's lowering of the driver (the earlier C0) is rejected since
        # ledger 0009 (operation 77); the seed's own Python-free rebuild is python_free_seed_evidence.json.
        "seed": {"kind": "the pinned seed bootstrap/seed/xaxc-linux-x86_64 (ADR-286), checked against SEED_SHA256 (ADR-382)",
                 "sha256": sha(seed.executable), "bytes": len(seed.executable), "requires_python": False,
                 "host_s_nonsemantic": round(seed_s, 1)},
        "references": {"python_resolver_snapshot_sha256": sha(reference_snapshot), "python_resolve_s_nonsemantic": round(python_resolve_s, 1),
                       "python_reference_compile": python_compile_outcome,
                       "bootstrap_compile_kind": "the Python reference compile" if python_compile is not None else "the pinned seed (ADR-382)",
                       "bootstrap_compile_sha256": sha(reference_compiler), "bootstrap_compile_bytes": len(reference_compiler),
                       "bootstrap_compile_s_nonsemantic": round(python_compile_s, 1)},
        "generations": generations,
        "fixed_point": {"comparison": "raw executable bytes (SHA-256)", "artifacts": [item["artifact_sha256"] for item in generations]},
        "empty_environment_run": empty_run,
        "executables_have_interpreter": {f"C{index}": elf_interpreter(path) for index, path in enumerate(executables)},
        "corpus": rows,
        # Recorded gaps (each one keeps a B level from holding; see ``xax_selfhost.bootstrap_status``).
        # S15b.3d (ADR-313): a decoded declaration's and a stack-owner entry's rejections are rendered, and a resource
        # callee's graph comes before its caller's later checks; S15b.3e (ADR-318): every resource callee in turn, so a
        # graph calling several different ones before its own decision is decided too.  None is left.
        "rejection_exactness_gaps": [],
        # S15c (ADR-299 to ADR-302, ADR-309): grants, external input files, Ed25519 verification in ``build``, capacity
        # rejections, and signed resolution are the driver's.
        # S15c.5 (ADR-309): resolution under a given trust policy with signatures (``resolve-trusted``) closed the last.
        "required_paths_outside_xax": [],
        # S15d.1-S15d.4 (ADR-304 to ADR-306, ADR-312, ADR-314): the compiler changes its own store through ``edit``
        # (operations, constants, references with supplied objects, and the workspace's structural mutations) and the
        # evolution ledger, which C1 replays above; what remains:
        "evolution": evolution,
        "ordinary_evolution": None,
        "python_dependency": {"production": False, "bootstrap_seed": False, "reference": True, "test_only": True},
        "authority": xax_native.AUTHORITY,
    }


if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != "0":
    # The corpus generators iterate sets of bytes: a fixed hash seed makes the cases the same on every run.
    os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, "PYTHONHASHSEED": "0"})

if __name__ == "__main__":
    os.environ["XAX_REQUIRE_NATIVE"] = "1"
    evidence = measure()
    text = json.dumps(evidence, indent=2) + "\n"
    if "--write" in sys.argv:
        EVIDENCE.write_text(text)
    print(text)
