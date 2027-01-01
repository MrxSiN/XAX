"""The import list and the import sites of every image kind XAX writes (row 22 of XAX#358).

``bootstrap/imports-tool/xax_imports.xax`` reads a finished ELF, APK, JAR, class, DEX, WebAssembly module or browser
page; ``build-report`` lists the sites of a PE image (ADR-463). Each list is compared with a written list and with an
independent reader of the same bytes (llvm-readelf, javap, node, objdump, and a test-only DEX reader). The kinds that
cannot import are refused a foreign call. The compiler under test is ``$XAXC``, else the pinned Linux seed.

``bootstrap/closure-tool/xax_closure.xax`` lists the import sites of a snapshot (calling function, foreign contract).
Each image is checked against them both ways: every import has a site or a named reason, and every site has its import
or a named reason."""

from __future__ import annotations

import collections
import io
import json
import os
import platform
import random
import re
import resource
import shutil
import signal
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

import xax_compiler as X
import test_xax_selfhost_general_build as G
from xax_build import ArtifactKind, build_profile, build_request, package, resolve_packages, snapshot_store, trust_policy
from xax_graph_builder import GraphBuilder
from xax_selfhost_diagnostics import decode_record

COMPILER = Path(__file__).resolve().parents[1]
TOOL = COMPILER / "bootstrap/imports-tool/xax_imports.xax"
CLOSURE = COMPILER / "bootstrap/closure-tool/xax_closure.xax"
B32 = X.bits_type(32)

PROBE_SYMBOLS = ["close", "connect", "open", "pthread_create", "pthread_join", "read", "recv", "send", "socket", "write"]
PROBE = [("lib", "libc.so"), *(("sym", name) for name in PROBE_SYMBOLS)]
PRINT_STREAM = "java/io/PrintStream"
PRINTING = [("field", "java/lang/System", "out", "Ljava/io/PrintStream;"), ("method", PRINT_STREAM, "flush", "()V"),
            ("method", PRINT_STREAM, "print", "(C)V"), ("method", PRINT_STREAM, "println", "(D)V"),
            ("method", PRINT_STREAM, "println", "(J)V"), ("method", "java/lang/Integer", "toUnsignedLong", "(I)J"),
            ("method", "java/lang/Long", "bitCount", "(J)I"), ("method", "java/lang/Math", "sqrt", "(D)D"),
            ("method", "java/lang/System", "exit", "(I)V")]
PE_EXE = [f"kernel32.dll!{name}" for name in ("ExitProcess", "GetProcessHeap", "GetStdHandle", "HeapAlloc", "HeapFree", "VirtualAlloc",
                                              "VirtualFree", "WriteFile")]
PE_DLL = ["dxgi.dll!CreateDXGIFactory1", "kernel32.dll!VirtualAlloc", "kernel32.dll!VirtualFree"]


def _activity(owner):
    return ("method", f"Landroid/{owner};")


UI_DEX = [(*_activity("app/Activity"), "<init>"), (*_activity("app/Activity"), "onCreate"), (*_activity("app/Activity"), "setContentView"),
          (*_activity("view/View"), "setOnClickListener"), (*_activity("widget/Button"), "<init>"), (*_activity("widget/TextView"), "setText"),
          ("method", "Ljava/lang/System;", "loadLibrary"), ("method", "Lxax/generated/XaxOnClickListener;", "<init>")]
BRIDGE_DEX = [(*_activity("widget/TextView"), "setText"), ("method", "Ljava/lang/Object;", "<init>")]
# The named reasons: imports the compiler adds with no call.foreign behind them.
DEX_ADAPTER = "the DEX adapter the compiler writes from a component declaration (Android build requests declare no call.foreign here)"
JVM_PRINT = "the launcher of an executable JAR prints an unsigned result"
JVM_TRAP = "a trap throws java.lang.Error"
JVM_CONSTRUCTOR = "the constructor of a callback class the compiler writes calls its superclass's"


# ---- independent readers
def _run(*command):
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=120).stdout


def _tool_or_skip(name):
    path = shutil.which(name)
    if path is None:
        raise unittest.SkipTest(f"NOT RUN: no {name}")
    return path


def _elf(path):
    """llvm-readelf: XAX images have no section headers, and it reads the dynamic table as a loader does."""
    text = _run(_tool_or_skip("llvm-readelf"), "-W", "--dyn-syms", "--needed-libs", path)
    needed = re.search(r"NeededLibraries \[(.*?)\]", text, re.S)
    out = [("lib", name) for name in (needed.group(1).split() if needed else ())]
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 8 and parts[0].endswith(":") and parts[6] == "UND":
            out.append(("sym", parts[7].split("@")[0]))
    return out


def _classfile(path):
    text = _run(_tool_or_skip("javap"), "-v", "-p", path)
    pool = {int(index): (tag, value.split("//")[0].strip()) for index, tag, value in re.findall(r"^\s*#(\d+) = (\w+)\s+(.*)$", text, re.M)}
    mine = int(re.search(r"^\s*this_class: #(\d+)", text, re.M).group(1))

    def utf(reference):
        return pool[int(reference.lstrip("#"))][1]

    out = []
    for tag, value in pool.values():
        kind = {"Fieldref": "field", "Methodref": "method", "InterfaceMethodref": "imethod"}.get(tag)
        if kind is None:
            continue
        owner, both = value.split(".")
        if int(owner.lstrip("#")) != mine:
            name, descriptor = pool[int(both.lstrip("#"))][1].split(":")
            out.append((kind, utf(utf(owner)), utf(name).strip('"'), utf(descriptor)))
    return out


def _wasm(path):
    script = ("const m=new WebAssembly.Module(require('fs').readFileSync(process.argv[1]));"
              "console.log(JSON.stringify(WebAssembly.Module.imports(m).map(i=>['wasm',i.module,i.name])))")
    return [tuple(item) for item in json.loads(_run(_tool_or_skip("node"), "-e", script, path))]


def _dex(data):
    def word(at, size=4):
        return int.from_bytes(data[at:at + size], "little")

    def string(index):
        at = word(word(60) + 4 * index)
        while data[at] > 127:
            at += 1
        return data[at + 1:data.index(b"\0", at + 1)].decode()

    types = [string(word(word(68) + 4 * k)) for k in range(word(64))]
    mine = {word(word(100) + 32 * k) for k in range(word(96))}
    out = []
    for kind, header in (("field", 80), ("method", 88)):
        for k in range(word(header)):
            at = word(header + 4) + 8 * k
            if word(at, 2) not in mine:
                out.append((kind, types[word(at, 2)], string(word(at + 4))))
    return out


def _independent(data, directory):
    path = os.path.join(directory, "part")
    if data[:4] == b"\x7fELF":
        Path(path).write_bytes(data)
        return _elf(path)
    if data[:4] == b"dex\n":
        return _dex(data)
    if data[:4] == b"\xca\xfe\xba\xbe":
        Path(path + ".class").write_bytes(data)
        return _classfile(path + ".class")
    if data[:4] == b"\0asm":
        Path(path).write_bytes(data)
        return _wasm(path)
    if data[:1] == b"<":
        import base64
        return _independent(base64.b64decode(re.search(rb'atob\("([A-Za-z0-9+/=]+)"\)', data).group(1)), directory)
    out = []
    archive = zipfile.ZipFile(io.BytesIO(data))
    for name in archive.namelist():
        part = archive.read(name)
        if part[:4] in (b"\x7fELF", b"dex\n", b"\xca\xfe\xba\xbe", b"\0asm"):
            out += [("entry", name), *_independent(part, directory)]
    return out


def _listed(text):
    return [tuple(line.split("\t")) for line in text.decode().splitlines()]


# ---- import sites (the closure record) against what an image imports
IN_PLACE = {  # a site of these ABIs names no import: the compiler expands it where it stands
    **{abi: "a system call instruction" for abi in ("linux-x86_64-syscall-v1", "linux-aarch64-syscall-v1")},
    "linux-x86_64-startup-v1": "a read of the process start state",
    "xax-host-v1": "a host operation the target lowers (a system call on Linux)",
    **{"jvm-" + name: "a JVM instruction" for name in ("arraylength", "arrayload", "arraystore", "checkcast", "instanceof",
                                                       "ldc", "multianewarray", "newarray")},
}
C_ABIS = ("sysv-x86_64-c", "sysv-x86_64-c-lend", "aapcs64-linux-c", "aapcs64-c", "android-aapcs64-c")
JNI_TABLE = "a call through a function table: the callee is an address read at run time"


def _bound(abi, library, symbol):
    """The import list items that one call.foreign site binds; none for a site expanded in place."""
    if abi in C_ABIS:
        return {("lib", library), ("sym", symbol)}
    if abi in ("win64-c", "win64-c-effect"):
        return set() if library.startswith("com:") else {("pe", f"{library}!{symbol}")}  # COM: a vtable slot
    if abi.startswith("wasm32-"):
        return {("wasm", library, symbol)}
    if abi.startswith("jvm-invoke") or abi == "jvm-new":
        name, descriptor = symbol.split("(", 1)
        return {("imethod" if "interface" in abi else "method", library, name, "(" + descriptor)}
    if abi in ("jvm-getfield", "jvm-putfield", "jvm-getstatic", "jvm-putstatic"):
        return {("field", library, *symbol.split(":", 1))}
    if abi in IN_PLACE:
        return set()
    raise AssertionError(f"no rule for the sites of ABI {abi}")


def _in_dex(item):
    """A class-file reference as a DEX member table names it: ``Lclass;``, no prototype, interfaces alike."""
    kind, owner, name = item[:3]
    return ("field" if kind == "field" else "method", f"L{owner};", name)


def _problems(imports, sites, added, form=lambda item: item):
    """Both directions; ``added`` names why the compiler imports what no call.foreign asks for."""
    bound = {form(item) for site in sites for item in _bound(*site[2:])}
    return sorted([("import without a site or a reason", item) for item in imports - bound - added.keys()]
                  + [("site without its import", item) for item in bound - imports]
                  + [("reason for an import that is not there", item) for item in added.keys() - imports]
                  + [("reason for an import that has a site", item) for item in added.keys() & bound])


def _sites(record):
    """(sites as (caller, contract, abi, library, symbol), indirect sites, declarations that have no site)."""
    lines = [line.split(" ") for line in record.split("\n")]
    sites = [tuple(line[1:]) for line in lines if line[0] == "site"]
    indirect = [tuple(line[1:]) for line in lines if line[0] == "indirect-site"]
    return sites, indirect, {line[1] for line in lines if line[0] == "import"} - {site[1] for site in sites}


def _limits():
    resource.setrlimit(resource.RLIMIT_AS, (1 << 29, 1 << 29))
    resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler and tool")
class ImageImports(unittest.TestCase):
    compiler = os.environ.get("XAXC", str(COMPILER / "bootstrap/seed/xaxc-linux-x86_64"))

    @classmethod
    def setUpClass(cls):
        cls.holder = tempfile.TemporaryDirectory()
        cls.directory = cls.holder.name
        snapshot, cls.tool = os.path.join(cls.directory, "tool.xax"), os.path.join(cls.directory, "imports")
        subprocess.run([cls.compiler, "resolve", str(TOOL), snapshot], check=True, timeout=600)
        subprocess.run([cls.compiler, "build", snapshot, cls.tool, cls.tool + ".provenance"], check=True, timeout=600)
        os.chmod(cls.tool, 0o755)
        snapshot, cls.closure = os.path.join(cls.directory, "closure.xax"), os.path.join(cls.directory, "closure")
        subprocess.run([cls.compiler, "resolve", str(CLOSURE), snapshot], check=True, timeout=600)
        subprocess.run([cls.compiler, "build", snapshot, cls.closure, cls.closure + ".provenance"], check=True, timeout=600)
        os.chmod(cls.closure, 0o755)

    @classmethod
    def tearDownClass(cls):
        cls.holder.cleanup()

    def compile(self, name, reader, inputs=(), command="build"):
        """(status, artifact bytes, third output bytes) of a snapshot."""
        base = os.path.join(self.directory, name)
        Path(base + ".xax").write_bytes(reader.data)
        paths = []
        for index, value in enumerate(inputs):
            paths.append(f"{base}.input{index}")
            Path(paths[-1]).write_bytes(value)
        outputs = [base + ".art", base + ".prov"] + ([base + ".report"] if command == "build-report" else [])
        status = subprocess.run([self.compiler, command, base + ".xax", *outputs, *paths], timeout=600).returncode
        read = [Path(path).read_bytes() if os.path.exists(path) else b"" for path in outputs]
        return status, read[0], read[-1]

    def image(self, name, reader, inputs=()):
        status, data, _ = self.compile(name, reader, inputs)
        self.assertEqual(status, 0, name)
        return data

    def record(self, name, snapshot=".xax", artifact=".art", provenance=".prov"):
        """(status, closure record) of the image built as ``name``."""
        base = os.path.join(self.directory, name)
        out = base + ".closure"
        Path(out).unlink(missing_ok=True)
        status = subprocess.run([self.closure, base + snapshot, base + artifact, base + provenance, out], timeout=120).returncode
        return status, Path(out).read_text("ascii") if status == 0 else ""

    def sites_match(self, name, imports, added=(), **form):
        status, record = self.record(name)
        self.assertEqual(status, 0, name)
        sites, indirect, unused = _sites(record)
        self.assertEqual(unused, set(), f"{name}: a declaration of the closure has no site")
        imports, added = {item for item in imports if item[0] != "entry"}, dict(added)
        self.assertEqual(_problems(imports, sites, added, **form), [], name)
        return sites, indirect

    def list_of(self, data):
        with tempfile.TemporaryFile() as source:  # the tool maps its standard input, so it is a file
            source.write(data)
            source.flush()
            return subprocess.run([self.tool], stdin=source, capture_output=True, timeout=60, preexec_fn=_limits)

    def damaged(self, name, data):
        """Over truncated and overwritten copies of an image, a list or a trap: no other signal (a read outside the
        mapped input) and no run over 60 s."""
        rng = random.Random(name)
        for trial in range(int(os.environ.get("XAX_IMPORT_TRIALS", "200"))):
            copy = bytearray(data[:rng.randrange(len(data) + 1)] if trial % 4 == 0 else data)
            for _ in range(rng.choice((1, 1, 2, 8)) if copy else 0):
                at = rng.randrange(min(len(copy), rng.choice((64, 512, len(copy)))))
                copy[at:at + rng.choice((1, 4, 8))] = rng.choice((b"\xff", b"\x00", bytes([rng.randrange(256)]), b"\xff" * 4,
                                                                  b"\xff\xff\xff\x7f", b"\xf0" + b"\xff" * 7))
            done = self.list_of(bytes(copy))
            self.assertIn(done.returncode, (0, -signal.SIGILL), trial)
            if done.returncode:
                self.assertEqual(done.stdout, b"", trial)

    def check(self, name, data, expected):
        with self.subTest(image=name):
            done = self.list_of(data)
            self.assertEqual(done.returncode, 0)
            listed = _listed(done.stdout)
            self.assertEqual(sorted(listed), sorted(expected))
            self.damaged(name, data)
            if expected and data[:4] != b"\0asm":  # half a module or half a static file can still be one
                self.refused(data[:len(data) // 2])
            self.assertEqual(sorted(listed), sorted(_independent(data, self.directory)))

    @staticmethod
    def program(reader, target):
        objects, entry = G._parts(reader)
        return G._program(tuple(item for item in objects if item.cid != target.cid), {b"image": entry}, target)

    def test_01_elf(self):
        from test_xax_linux import _crc_program, _status_program
        from test_xax_linux_aarch64 import _status_program as a64_status, _strlen, _write_program

        reader, _, target, _ = _status_program(lambda block: block.const(B32, 7))
        self.check("x86-64 static", self.image("x86-static", self.program(reader, target)), [])
        target = X.x86_64_linux_dynamic_exec_target()
        self.check("x86-64 dynamic", self.image("x86-dynamic", self.program(_crc_program(target)[0], target)),
                   [("lib", "libz.so.1"), ("sym", "crc32")])
        self.sites_match("x86-static", [])
        self.sites_match("x86-dynamic", [("lib", "libz.so.1"), ("sym", "crc32")])
        self.assertEqual(self.reported("x86-dynamic"), self.bound_sites("x86-dynamic"))
        reader, _, target, _ = a64_status(lambda block: block.const(B32, 7))
        self.check("AArch64 static", self.image("a64-static", self.program(reader, target)), [])
        reader, _, target = _write_program(b"hello", extra=_strlen, dynamic=True)
        self.check("AArch64 dynamic", self.image("a64-dynamic", self.program(reader, target)), [("lib", "libc.so.6"), ("sym", "strlen")])
        self.sites_match("a64-static", [])
        self.sites_match("a64-dynamic", [("lib", "libc.so.6"), ("sym", "strlen")])

    def shared_object(self, name, packed=False):
        from benchmarks.bench_android_platform_runtime import _reader_and_exports

        reader, target, exports = _reader_and_exports()
        functions = [reader.get(item.function_cid) for item in exports]
        carriers = [X.android_export_symbol(function, item.name) for function, item in zip(functions, exports)]
        module = X.object_with_refs(X.Kind.MODULE, (*functions, *carriers))
        app = package(b"android-so", (module,), build_entries=((b"image", functions[0]),))
        made = X.android_arm64_shared_general_target(packed=True) if packed else target
        profile, policy = build_profile(), trust_policy()
        request = build_request(app, b"image", made, profile, requested_artifacts=(ArtifactKind.NATIVE_IMAGE,))
        kept = [item for item in reader.objects()
                if item.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT, X.Kind.PACKAGE) and item.cid != target.cid]
        objects = tuple({item.cid: item for item in (*kept, *carriers, module, app, made, profile, policy, request)}.values())
        snapshot = snapshot_store(resolve_packages(request, objects, policy, b"android-resolver-v1"), objects)
        return self.image(name, snapshot)

    def test_02_android_shared_object(self):
        for name, packed in (("so", False), ("so-packed", True)):
            self.check(name, self.shared_object(name, packed), PROBE)
            sites, _ = self.sites_match(name, PROBE)
            self.assertEqual(len(sites), 13)  # per call, not per import

    def test_03_apk(self):
        from blake3 import blake3

        from test_xax_build import android_signing_capability
        from test_xax_selfhost_android_jvm import _archive, _manifest, _module
        from xax_android import android_activity_method_ui_semantics
        from xax_apk_signing import encode_private_signing_capability
        from xax_build import decode_snapshot

        library = [("entry", "lib/arm64-v8a/libxaxapp.so")]
        plain = [("entry", "classes.dex"), *UI_DEX, ("entry", "classes2.dex"), *BRIDGE_DEX]
        self.check("apk", self.image("apk", G._android_snapshot()), plain + library)
        self.check("apk method UI", self.image("apk-method", G._android_snapshot(ui_semantics=android_activity_method_ui_semantics())),
                   plain + library)
        xposed = self.image("apk-xposed", G._android_snapshot(xposed=True))
        hooks = "Lio/github/libxposed/api/"
        for name in ("apk", "apk-method"):
            self.sites_match(name, plain, {item: DEX_ADAPTER for item in plain if item[0] != "entry"})
        hooked = plain + [
            ("entry", "classes3.dex"), ("field", hooks + "XposedInterface$ExceptionMode;", "PROTECTIVE"),
            ("method", hooks + "XposedInterface$HookBuilder;", "intercept"), ("method", hooks + "XposedInterface$HookBuilder;", "setExceptionMode"),
            ("method", hooks + "XposedInterfaceWrapper;", "hook"), ("method", hooks + "XposedModule;", "<init>"),
            ("method", hooks + "XposedModuleInterface$PackageReadyParam;", "getClassLoader"),
            ("method", "Ljava/lang/Class;", "getDeclaredMethod"), ("method", "Ljava/lang/ClassLoader;", "loadClass"),
            ("method", "Ljava/lang/System;", "loadLibrary"), ("method", "Lxax/generated/XaxHooker;", "<init>"),
            ("entry", "classes4.dex"), ("method", hooks + "XposedInterface$Chain;", "proceed"), ("method", "Ljava/lang/Object;", "<init>")]
        self.check("apk libxposed", xposed, hooked + library)
        self.sites_match("apk-xposed", hooked, {item: DEX_ADAPTER for item in hooked if item[0] != "entry"})

        # A JVM-member module over given inputs: a DEX, a native library (the shared object's probe) and resources.
        dex = zipfile.ZipFile(io.BytesIO(xposed)).read("classes2.dex")
        probe = self.shared_object("apk-library")
        branding = _archive({"res/values/strings.xml": b"<strings/>", "AndroidManifest.xml": _manifest(), "resources.arsc": b"arsc"})
        inputs = {blake3(item).digest(): item for item in (dex, probe, branding)}
        described = {"natives": [["Lorg/example/Policy;", "check", "(I)I"]], "fields": [["Lorg/example/State;", "count", "I"]],
                     "dex": [blake3(dex).hexdigest()], "libraries": {"lib/arm64-v8a/libpolicy.so": blake3(probe).hexdigest()},
                     "branding": blake3(branding).hexdigest()}
        reader = _module(described)
        root = decode_snapshot(reader.get(reader.root_cid), reader.get)
        objects = tuple(reader.objects())
        resolution = resolve_packages(reader.get(root.request_root), objects, reader.get(root.trust_policy_root), root.resolver_identity,
                                      external_inputs=inputs)
        data = self.image("apk-jvm", snapshot_store(resolution, objects), list(inputs.values()))

        # The same module signed (``build-signed``, the test signer of the build tests): the signing block is no code.
        signer = android_signing_capability()
        transport = encode_private_signing_capability(signer)
        signed_reader = _module({**described, "signer": signer.identity_sha256})
        root = decode_snapshot(signed_reader.get(signed_reader.root_cid), signed_reader.get)
        objects = tuple(signed_reader.objects())
        given = {blake3(item).digest(): item for item in (dex, probe, branding, transport)}
        resolution = resolve_packages(signed_reader.get(root.request_root), objects, signed_reader.get(root.trust_policy_root),
                                      root.resolver_identity, external_inputs=given)
        paths = []
        for index, item in enumerate((snapshot_store(resolution, objects).data, transport, dex, probe, branding, transport)):
            paths.append(os.path.join(self.directory, f"signed.{index}"))
            Path(paths[-1]).write_bytes(item)
        artifact = os.path.join(self.directory, "signed.apk")
        self.assertEqual(subprocess.run([self.compiler, "build-signed", paths[0], artifact, artifact + ".prov", *paths[1:]],
                                        timeout=600).returncode, 0)
        signed = Path(artifact).read_bytes()
        self.assertIn(b"APK Sig Block 42", signed)
        self.assertEqual(self.list_of(signed).stdout, self.list_of(data).stdout)
        for name, made in (("apk JVM member module", data), ("apk signed", signed)):
            with self.subTest(image=name):
                done = self.list_of(made)
                self.assertEqual(done.returncode, 0)
                listed = _listed(done.stdout)
                self.assertEqual(sorted(listed), sorted(_independent(made, self.directory)))
                self.assertEqual([item for item in listed if item[0] in ("lib", "sym")], PROBE)
                self.assertIn(("entry", "lib/arm64-v8a/libpolicy.so"), listed)
                self.damaged(name, made)
                # The DEX files are adapters; libpolicy.so is a build input, so its own build holds its sites.
                native = {item for item in listed if item[0] in ("lib", "sym")}
                built = ("apk-jvm",) if name != "apk signed" else ("signed", ".0", ".apk", ".apk.prov")
                status, record = self.record(*built)
                self.assertEqual((status, _sites(record)[0]), (0, []))
                status, record = self.record("apk-library")
                self.assertEqual((status, _problems(native, _sites(record)[0], {})), (0, []))

    def test_03b_apk_with_jvm_calls(self):
        """A libxposed JVM module: its entries are XAX code whose call.foreign sites become DEX references. The second
        entry of the v3 module is named only by its carrier's JSON (the carrier is replaced natively, ADR-416)."""
        from test_libxposed_lifecycle import PREFIX_V3, _constructed, _function
        from xax_android_libxposed_jvm import find_carriers
        from xax_build import decode_package, decode_request, decode_snapshot

        built = _constructed([_function("main", "ready", "ready"), _function("ml", "module_loaded", "loaded")])
        reader = built.reader
        snapshot = decode_snapshot(reader.get(reader.root_cid), reader.get)
        package_ = decode_package(reader.get(decode_request(reader.get(snapshot.request_root), reader.get).package_root), reader.get)
        old, _ = find_carriers(reader, package_)
        record = json.loads(X.Cursor(old.body, "carrier").byte_string()[len(PREFIX_V3):])
        record["entries"] = {"module_loaded": built.functions["ml"].cid.hex()}
        new = X.target(PREFIX_V3 + json.dumps(record, sort_keys=True, separators=(",", ":")).encode())
        work = Path(self.directory)
        (work / "v1.xax").write_bytes(reader.data)
        (work / "carrier.batch").write_text(
            f"R {reader.root_cid.hex()}\nF0\ndefine @c\nobject 6 0x{new.body.hex()}\nend\nreplace {old.cid.hex()} @c\n")
        subprocess.run([self.compiler, "edit", str(work / "v1.xax"), str(work / "carrier.batch"), str(work / "v3.xax")], check=True)
        for name, made, calls in (("apk-jvm-calls", _constructed([_function("main", "ready", "ready")]).reader, 1), ("apk-jvm-entries", X.StoreReader((work / "v3.xax").read_bytes()), 2)):
            with self.subTest(image=name):
                data = self.image(name, made)
                listed = _listed(self.list_of(data).stdout)
                entries = [item for item in listed if item[0] == "method" and item[2] == "entry"]
                self.assertEqual(len(entries), calls)
                added = {("method", "Lio/github/libxposed/api/XposedModule;", "<init>"): "the generated module class",
                         **{item: "the generated module class calls the XAX entry" for item in entries}}
                sites, _ = self.sites_match(name, listed, added, form=_in_dex)
                self.assertEqual(sorted(site[2] for site in sites), sorted(["jvm-getstatic", "jvm-ldc", "jvm-invokevirtual"] * calls))

    def test_04_jvm(self):
        import test_xax_jvm_general as general
        from test_xax_jvm import _hello_program

        entry, objects = _hello_program(7)
        target = X.jvm_classfile_target()
        for name, kind in (("jar-exe", ArtifactKind.JVM_EXECUTABLE_JAR), ("jar-lib", ArtifactKind.JVM_LIBRARY_JAR)):
            kept = tuple(item for item in objects if item.cid not in (entry.cid, target.cid))
            data = self.image(name, G._program(kept, {b"image": entry}, target, artifacts=(kind,)))
            names = zipfile.ZipFile(io.BytesIO(data)).namelist()
            classes = [item for item in names if item.endswith(".class")]
            self.assertEqual(len(classes), 1)
            self.check(name, data, [("entry", classes[0]), *PRINTING])
            self.check(name + " class", zipfile.ZipFile(io.BytesIO(data)).read(classes[0]), PRINTING)
            unsigned = next(item for item in PRINTING if item[2] == "toUnsignedLong")
            self.sites_match(name, PRINTING, {unsigned: JVM_PRINT})
        function, objects = general._indirect_program()
        target = X.jvm_classfile_general_target()
        kept = tuple(item for item in objects if item.cid not in (function.cid, target.cid))
        data = self.image("jar-general", G._program(kept, {b"image": function}, target, artifacts=(ArtifactKind.JVM_LIBRARY_JAR,)))
        (member,) = [item for item in zipfile.ZipFile(io.BytesIO(data)).namelist() if item.endswith(".class")]
        error = ("method", "java/lang/Error", "<init>", "(Ljava/lang/String;)V")
        self.check("jar general", data, [("entry", member), error])
        _, indirect = self.sites_match("jar-general", [error], {error: JVM_TRAP})
        self.assertEqual(len(indirect), 2)
        # A callback object (the export edge): the compiler writes its class and the constructor of it.
        data = self.built("jar-callback", "bootstrap/evolution/native/0056/jvm-callback-boolean-request.xax")
        created = ("method", "java/lang/Object", "<init>", "()V")
        listed = _listed(self.list_of(data).stdout)
        sites, _ = self.sites_match("jar-callback", listed, {created: JVM_CONSTRUCTOR, error: JVM_TRAP})
        self.assertEqual([site[2] for site in sites], ["jvm-invokestatic"])

    def test_05_webassembly(self):
        from benchmarks.browser_fib import fib_page_program

        store = X.StoreReader((COMPILER / "bootstrap/evolution/native/0060/wasm-foreign-one-result.xax").read_bytes())
        wasi = [("wasm", "env", "one"), ("wasm", "wasi_snapshot_preview1", "proc_exit")]
        self.check("wasm core", self.image("wasm-foreign", store), wasi)
        self.sites_match("wasm-foreign", wasi)
        program, start, target = fib_page_program()
        objects = tuple(item for item in program.objects() if item.kind not in (X.Kind.PROGRAM_ROOT, X.Kind.MODULE) and item.cid != target.cid)
        page = [("wasm", "xax-web-v1", name) for name in ("body_on_click", "body_text_copy", "query_copy", "set_body_text")]
        self.check("browser page", self.image("browser", G._program(objects, {b"image": start}, target)), page)
        self.sites_match("browser", page)

    def test_06_pe_sites(self):
        """A PE image's list is the size report's sites (ADR-463), compared with objdump's import table."""
        from test_xax_pe import hosted_fixture
        from test_xax_pe_dll import _dxgi_budget
        from xax_construct import construct

        objdump = _tool_or_skip("objdump")
        reader, _, target = hosted_fixture()
        made = construct(_dxgi_budget())
        for name, snapshot, expected in (("pe-exe", self.program(reader, target), PE_EXE), ("pe-dll", made.reader, PE_DLL)):
            with self.subTest(image=name):
                status, data, report = self.compile(name, snapshot, command="build-report")
                self.assertEqual(status, 0)
                words = [int.from_bytes(report[k:k + 8], "little") for k in range(0, len(report), 8)]
                end = 20 + 12 * words[19]
                self.assertEqual((words[0], len(words)), (5, end + 1 + 5 * words[end]))
                sites = set()
                for k in range(words[end]):
                    cid = b"".join(word.to_bytes(8, "big") for word in words[end + 2 + 5 * k:end + 6 + 5 * k])
                    declared = X.decode_foreign_function(snapshot.get(cid))
                    sites.add(f"{declared.library.decode()}!{declared.name.decode()}")
                table, library = [], None
                for line in _run(objdump, "-p", os.path.join(self.directory, name + ".art")).splitlines():
                    if "DLL Name:" in line:
                        library = line.split()[-1]
                    elif library and (match := re.match(r"\t[0-9a-f]+\s+\d+\s+(\S+)", line)):
                        table.append(f"{library}!{match.group(1)}")
                self.assertEqual(sorted(table), expected)
                self.assertEqual(sorted(sites), expected)
                self.assertEqual(self.list_of(data).returncode, -signal.SIGILL)  # the tool does not read PE
                self.sites_match(name, {("pe", item) for item in table})
                self.assertEqual(self.reported(name), self.bound_sites(name))

    def test_07_kinds_that_cannot_import(self):
        """These targets refuse a foreign call, and the tool gives no list for their images."""
        symbol = X.foreign_function_symbol(b"libc.so.6", b"getpid", (), (B32,))
        refused = {
            "x86_64_linux_exec_target": "NATIVE-FOREIGN-ABI",  # static: Linux system calls only
            "aarch64_linux_exec_target": "AARCH64-FOREIGN-ABI",
            "x86_64_windows_target": "NATIVE-OP-TARGET-SUPPORTED",
            "x86_64_windows_general_target": "NATIVE-OP-TARGET-SUPPORTED",
            "oi06_x86_64_windows_target": "NATIVE-OP-TARGET-SUPPORTED",
            "wasm32_target": "WASM-OP-TARGET-SUPPORTED",
            "wasm32_general_target": "WASM-OP-TARGET-SUPPORTED",
            "oi06_wasm32_target": "WASM-OP-TARGET-SUPPORTED",
            "riscv64_baremetal_target": "RISCV64-OP-TARGET-SUPPORTED",
            "riscv64_views_target": "RISCV64-OP-TARGET-SUPPORTED",
            "aarch64_baremetal_target": "AARCH64-OP-TARGET-SUPPORTED",
            "aarch64_baremetal_atomic_target": "AARCH64-OP-TARGET-SUPPORTED",
            "aarch64_baremetal_general_target": "AARCH64-OP-TARGET-SUPPORTED",
            "spirv_vulkan_compute_target": "SPIRV-OP-TARGET-SUPPORTED",
        }
        from spirv_corpus import binding

        for target, rule in refused.items():
            with self.subTest(target=target):
                graph = GraphBuilder()
                triple = binding(16) if target.startswith("spirv") else ()
                block = graph.block(*((B32, *triple) if triple else ()))
                value = block.op1(X.Operation.CALL_FOREIGN, (), B32, entity=symbol)
                block.ret(*(block.params[1:] if triple else (value,)))
                function = graph.function((B32, *triple) if triple else (), triple or (B32,))
                made = G._program((*graph.objects.values(), B32, symbol), {b"image": function}, getattr(X, target)())
                status, record, _ = self.compile("refused-" + target, made)
                self.assertEqual(status, 1)
                self.assertEqual(decode_record([int.from_bytes(record[k:k + 8], "little") for k in range(0, len(record), 8)]).rule, rule)

        graph = GraphBuilder()
        block = graph.block(B32)
        block.ret(block.params[0])
        function = graph.function((B32,), (B32,))
        raw = self.image("raw-riscv", G._program((*graph.objects.values(), B32), {b"image": function}, X.riscv64_views_target()))
        self.assertEqual(self.list_of(raw).returncode, -signal.SIGILL)

    def reported(self, name):
        """(caller CID, contract CID) of every call an x86-64 image binds, from the size report (ADR-463)."""
        base = os.path.join(self.directory, name)
        subprocess.run([self.compiler, "build-report", base + ".xax", base + ".art2", base + ".prov2", base + ".report2"],
                       check=True, timeout=600)
        self.assertEqual(Path(base + ".art2").read_bytes(), Path(base + ".art").read_bytes())
        report = Path(base + ".report2").read_bytes()
        words = [int.from_bytes(report[k:k + 8], "little") for k in range(0, len(report), 8)]
        end = 20 + 12 * words[19]

        def cid(at):
            return b"".join(word.to_bytes(8, "big") for word in words[at:at + 4]).hex()

        return collections.Counter((cid(20 + 12 * words[end + 1 + 5 * k]), cid(end + 2 + 5 * k)) for k in range(words[end]))

    def bound_sites(self, name):
        """The same pairs from the closure record: the sites that name an import."""
        status, record = self.record(name)
        self.assertEqual(status, 0, name)
        return collections.Counter(site[:2] for site in _sites(record)[0] if _bound(*site[2:]))

    def built(self, name, store):
        """A committed store, resolved and built."""
        snapshot = os.path.join(self.directory, name + ".resolved")
        subprocess.run([self.compiler, "resolve", str(COMPILER / store), snapshot], check=True, timeout=600)
        return self.image(name, X.StoreReader(Path(snapshot).read_bytes()))

    def test_09_sites_through_function_values(self):
        """Calls in thread entries, lend entries, callbacks and functions reached by address, against the size report."""
        for name, store in (("threads", "stdlib/xax.thread.harness.xax"),
                            ("lend", "bootstrap/evolution/native/0062/view-lend-two-entries.xax"),
                            ("callbacks", "stdlib/xax.protocol.suspended.harness.xax")):
            with self.subTest(image=name):
                data = self.built(name, store)
                self.sites_match(name, _listed(self.list_of(data).stdout))
                self.assertTrue(self.bound_sites(name))
                self.assertEqual(self.reported(name), self.bound_sites(name))
        self.assertTrue(_sites(self.record("callbacks")[1])[1])  # call.indirect sites are listed

    def test_10_sites_through_function_tables(self):
        """BBC's Android stores call the Java side through the JNI function table: indirect sites, no import."""
        for name in ("jni", "jio"):
            with self.subTest(image=name):
                data = self.built(name, f"integration/bfx/bbc-android-arm64-{name}.xax")
                sites, indirect = self.sites_match(name, _listed(self.list_of(data).stdout))
                self.assertTrue(indirect, JNI_TABLE)

    def test_11_host_operations_in_a_pe_image(self):
        """A PE image binds xax-host-v1 to kernel32: the report lists those calls beside the call.foreign ones."""
        objdump = _tool_or_skip("objdump")
        self.built("pe-host", "bootstrap/oracle/xax_oracle_windows.xax")
        table, library = set(), None
        for line in _run(objdump, "-p", os.path.join(self.directory, "pe-host.art")).splitlines():
            if "DLL Name:" in line:
                library = line.split()[-1]
            elif library and (match := re.match(r"\t[0-9a-f]+\s+\d+\s+(\S+)", line)):
                table.add(("pe", f"{library}!{match.group(1)}"))
        sites, _ = self.sites_match("pe-host", table)
        extra = self.reported("pe-host") - self.bound_sites("pe-host")
        self.assertEqual(self.bound_sites("pe-host") - self.reported("pe-host"), collections.Counter())
        names = {site[1]: site[4] for site in sites}
        self.assertEqual({names[contract] for _, contract in extra}, {"VirtualAlloc", "VirtualFree"})
        self.assertEqual(collections.Counter(caller for caller, _ in extra.elements()),
                         collections.Counter(site[0] for site in sites if site[2] == "xax-host-v1"))

    def test_12_a_changed_image_or_list_fails(self):
        imports = [("lib", "libz.so.1"), ("sym", "crc32")]
        target = X.x86_64_linux_dynamic_exec_target()
        from test_xax_linux import _crc_program

        data = self.image("tamper", self.program(_crc_program(target)[0], target))
        sites, _ = self.sites_match("tamper", imports)
        self.assertEqual(data.count(b"\0crc32\0"), 1)
        changed = data.replace(b"\0crc32\0", b"\0crc33\0")
        listed = set(_listed(self.list_of(changed).stdout))
        self.assertEqual({kind for kind, _ in _problems(listed, sites, {})},
                         {"import without a site or a reason", "site without its import"})
        Path(self.directory, "tamper.art").write_bytes(changed)  # the record is bound to the artifact's digest
        self.assertEqual(self.record("tamper"), (1, ""))
        imports = set(imports)
        others = [site for site in sites if _bound(*site[2:])]
        for name, found in (
                ("an import added", _problems(imports | {("sym", "system")}, sites, {})),
                ("an import removed", _problems(imports - {("sym", "crc32")}, sites, {})),
                ("a site removed", _problems(imports, [site for site in sites if site not in others], {})),
                ("a site added", _problems(imports, sites + [("", "", "sysv-x86_64-c", "libz.so.1", "adler32")], {})),
                ("a reason left over", _problems(imports, sites, {("sym", "gone"): "none"})),
                ("a reason hiding a site", _problems(imports, sites, {("sym", "crc32"): "none"}))):
            with self.subTest(change=name):
                self.assertTrue(found)

    def refused(self, data):
        done = self.list_of(data)
        self.assertEqual((done.returncode, done.stdout), (-signal.SIGILL, b""), data[:64])

    def test_08_malformed(self):
        """A trap and no output for each stated fault."""
        for data in (b"", b"abc", b"text that is no image", b"MZ" + bytes(200), b"\x7fELF", b"\x7fELF\x01\x01" + bytes(60),
                     b"dex\n035\x00" + bytes(range(64)), b"\0asm\2\0\0\0", b"\0asm\1\0\0\0\2\xff\x7f", b"PK\x03\x04" + bytes(30),
                     b"\xca\xfe\xba\xbe\0\0\0A\xff\xff", b"<html></html>"):
            self.refused(data)


if __name__ == "__main__":
    unittest.main()
