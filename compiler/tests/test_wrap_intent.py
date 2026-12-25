"""The ``xax-wrap-intent-v1`` carrier (ADR-529): a program that carries it has no plain wrapping add, sub or mul.

The compiler under test is ``$XAXC``, else the pinned Linux seed.  A seed of a release before 0062 does not have the
rule, so without ``XAXC`` the tests are not run until such a seed is pinned.  The programs are native batches on the
harness store; the carrier is a module member, added with the reference store writer.
"""

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X
from xax_build import build_request, package

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "bootstrap/seed/xaxc-linux-x86_64"
HARNESS = ROOT / "stdlib/xax.crypto.ct.harness.xax"
STACK_STORES = ROOT / "bootstrap/evolution/native/0060"
FIRST_RELEASE = 62

WRAP_V1, STACK_V1 = b"xax-wrap-intent-v1", b"xax-bounded-stack-v1"
PLAIN = ("add.wrap", "sub.wrap", "mul.wrap")
INTENDED = ("op93", "op94", "op95")  # add, sub and mul.wrap.intended, as a view writes them

# main calls a helper that has the one operation, so the operation is not in the entry function.
BATCH = """R {root}
F3
define @helper
(T0,T0)->(T0)
B0(P0:T0,P1:T0)
N0 {operation} P0 P1 -> T0
ret N0
T0 bits64
end
define @main
(T0,T1,T2)->(T0,T1,T2)
B0(P0:T0,P1:T1,P2:T2)
N0 constant 1 -> T3
N1 call.direct entity=@helper N0 N0 -> T3
ret P0 P1 P2
T0 form3 c0bccc4581f6497319c020d4f090f292851eaca295e91a3814668574aa3ec567
T1 form3 ea03b918f20d0a81a33884ee817f029b0acdbece68ae2d7bd3eeb935ccf3485b
T2 form3 2b2704e5644b2a600cc1c05f91f133f54c03637cddb3aaf658a635fff068bd0a
T3 bits64
end
replace F3 @main
"""


def pinned_release() -> int:
    lines = (ROOT / "bootstrap/RELEASES").read_text().splitlines()
    return max(int(line.split()[1].split("-")[0]) for line in lines if line.startswith("validated "))


def with_carriers(store: bytes, *carriers) -> bytes:
    """``store`` with ``carriers`` added to its module: an identity, or (identity, referenced objects).

    The store's root is a program root over one module, or a build request (what ``edit`` writes for the harness).
    """
    reader = X.StoreReader(store)
    objects = {item.cid: item for item in reader.objects()}
    root = objects[reader.root_cid]
    (module,) = (item for item in objects.values() if item.kind == X.Kind.MODULE)
    added = []
    for carrier in carriers:
        identity, referenced = carrier if isinstance(carrier, tuple) else (carrier, ())
        added.append(X.SemanticObject.create(X.Kind.TARGET, X.uleb(len(identity)) + identity, tuple(item.cid for item in referenced)))
    new_module = X.object_with_refs(X.Kind.MODULE, [*(objects[cid] for cid in module.references), *added])
    if root.kind == X.Kind.PROGRAM_ROOT:
        replaced, new = [root, module], [new_module, X.object_with_refs(X.Kind.PROGRAM_ROOT, [new_module])]
    else:
        held = {objects[cid].kind: objects[cid] for cid in root.references}
        target, profile, application = held[X.Kind.TARGET], held[X.Kind.BUILD], held[X.Kind.PACKAGE]
        (main,) = (objects[cid] for cid in module.references if objects[cid].kind == X.Kind.FUNCTION)
        name = X.Cursor(application.body, "").byte_string()

        def rebuild(with_module):
            new_package = package(name, (with_module,), build_entries=((b"app", main),))
            return new_package, build_request(new_package, b"app", target, profile)

        assert rebuild(module)[1].cid == root.cid, "this writer does not reproduce the store's build request"
        replaced, new = [root, application, module], [new_module, *rebuild(new_module)]
    kept = [item for item in objects.values() if item.cid not in {item.cid for item in replaced}]
    return X.write_store(new[-1].cid, [*kept, *added, *new])


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class WrapIntentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        given = os.environ.get("XAXC")
        if not given and pinned_release() < FIRST_RELEASE:
            raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rule")
        cls.compiler = Path(given).resolve() if given else SEED
        cls.directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.directory.cleanup)
        cls.work = Path(cls.directory.name)
        root = X.StoreReader(HARNESS.read_bytes()).root_cid.hex()
        cls.programs = {}
        for operation in (*PLAIN, *INTENDED, "op79"):  # op79: add.checked.u
            (cls.work / "batch").write_text(BATCH.format(root=root, operation=operation))
            out = cls.work / f"{operation}.xax"
            status = subprocess.run([cls.compiler, "edit", HARNESS, cls.work / "batch", out]).returncode
            assert status == 0, (operation, status, out.read_bytes() if out.exists() else b"")
            cls.programs[operation] = out.read_bytes()

    def run_compiler(self, *arguments):
        return subprocess.run([self.compiler, *arguments], cwd=self.work).returncode

    def verify(self, store: bytes):
        """(exit status, record) of ``verify``."""
        (self.work / "in.xax").write_bytes(store)
        status = self.run_compiler("verify", "in.xax", "record")
        return status, (self.work / "record").read_bytes()

    def assert_accepted(self, store: bytes):
        status, record = self.verify(store)
        self.assertEqual(status, 0, record)

    def assert_rejected(self, store: bytes, rule: bytes, code: bytes = b"XAX.INT.OVERFLOW"):
        status, record = self.verify(store)
        self.assertEqual(status, 1, record)
        self.assertIn(code, record)
        self.assertIn(rule, record)

    def test_plain_wrap_is_rejected_only_with_the_carrier(self):
        for operation in PLAIN:
            with self.subTest(operation=operation):
                self.assert_accepted(self.programs[operation])
                self.assert_rejected(with_carriers(self.programs[operation], WRAP_V1), b"OVERFLOW-WRAP-UNMARKED")

    def test_resolve_and_build_reject_too(self):
        store = self.programs["op93"]
        (self.work / "in.xax").write_bytes(store)
        self.assertEqual(self.run_compiler("resolve", "in.xax", "snapshot"), 0)
        for command in (("resolve", "bad.xax", "out"), ("build", "bad.xax", "out", "provenance")):
            (self.work / "bad.xax").write_bytes(with_carriers(self.programs["add.wrap"], WRAP_V1))
            with self.subTest(command=command[0]):
                self.assertEqual(self.run_compiler(*command), 1)

    def test_marked_and_checked_operations_are_accepted(self):
        for operation in (*INTENDED, "op79"):
            with self.subTest(operation=operation):
                self.assert_accepted(with_carriers(self.programs[operation], WRAP_V1))

    def test_the_carrier_changes_no_code(self):
        images = []
        for store in (self.programs["op93"], with_carriers(self.programs["op93"], WRAP_V1)):
            (self.work / "in.xax").write_bytes(store)
            self.assertEqual(self.run_compiler("resolve", "in.xax", "snapshot"), 0)
            self.assertEqual(self.run_compiler("build", "snapshot", "image", "provenance"), 0)
            images.append((self.work / "image").read_bytes())
        self.assertEqual(images[0], images[1])

    def test_another_identity_of_the_family_is_rejected(self):
        type_object = next(item for item in X.StoreReader(self.programs["op93"]).objects() if item.kind == X.Kind.TYPE)
        for carriers in ((b"xax-wrap-intent",), (b"xax-wrap-intent-v2",), (b"xax-wrap-intent-v10",),
                         ((WRAP_V1, (type_object,)),), (WRAP_V1, b"xax-wrap-intent-v2")):
            with self.subTest(carriers=carriers):
                self.assert_rejected(with_carriers(self.programs["op93"], *carriers), b"OVERFLOW-WRAP-CARRIER")

    def test_an_identity_outside_the_family_is_ignored(self):
        for identity in (b"xax-wrap-inten", b"xax-wrap-other-v1"):
            with self.subTest(identity=identity):
                self.assert_accepted(with_carriers(self.programs["add.wrap"], identity))

    def test_with_a_bounded_stack(self):
        """Both carriers are kept, and the bounded-stack rules are decided first."""
        both = (STACK_V1, WRAP_V1)
        self.assert_accepted(with_carriers(self.programs["op93"], *both))
        self.assert_rejected(with_carriers(self.programs["add.wrap"], *both), b"OVERFLOW-WRAP-UNMARKED")
        self.assert_rejected(with_carriers(self.programs["add.wrap"], b"xax-bounded-stack-v2", WRAP_V1),
                             b"STACK-BOUND-CARRIER", b"XAX.BOUNDS.STACK")
        self.assert_rejected(with_carriers((STACK_STORES / "stack-recursion.xax").read_bytes(), WRAP_V1),
                             b"STACK-BOUND-RECURSION", b"XAX.BOUNDS.STACK")


if __name__ == "__main__":
    unittest.main()
