"""ADR-554 (issues #356, #460), step 1: the obligation (BuildForm 8) and the contract profile (BuildForm 9).

``build`` proves every obligation that the profile names or rejects (contracts, scope 1, are in
``test_native_contract_proofs.py``, evaluations, scope 2, in ``test_native_evaluator.py``); a profile that names none
builds the program as a plain profile does.  The forms are the native compiler's: this file states their bytes and has no
reference decoder.  The pinned seed of a release before 0062 does not have them, so the tests then skip; ``XAXC`` names
another compiler.
"""

from __future__ import annotations

import subprocess
import types
import unittest
from pathlib import Path

import xax_compiler as X
from xax_build import (build_profile, build_request, package, provenance, snapshot, snapshot_store,
                       trust_policy)
from xax_compiler import Kind, Operation, SemanticObject, object_with_refs, uleb
from xax_graph_builder import GraphBuilder

import test_native_restricted as R
import test_xax_selfhost_capability as C
from test_native_restricted import API, B32, B64, LINUX

B1 = X.bits_type(1)
MEMORY_MAX = 896 << 10  # the evaluator's memory bound


def cids(items):
    return tuple(sorted({item.cid for item in items}))


def function(parameters, result, value=1):
    """``f(parameters) -> result``, returning a constant."""
    graph = GraphBuilder()
    body = graph.block(*parameters)
    body.ret(body.const(result, value))
    return graph.function(parameters, (result,)), list(graph.objects.values())


SUBJECT = function((B32,), B32, 7)
POST = function((B32, B32), B1)
PRE = function((B32,), B1)
WRONG = function((B32, B32), B1, 0)  # a postcondition that never holds


def obligation(subject, pre=None, post=None, ranges=(), scope=1, *, extra=(), tail=b""):
    items = [item for item in (subject, pre, post) if item is not None]
    refs = cids((*items, *extra))
    body = uleb(8) + uleb(refs.index(subject.cid))
    for predicate in (pre, post):
        body += uleb(0) if predicate is None else uleb(1) + uleb(refs.index(predicate.cid))
    body += uleb(len(ranges)) + b"".join(uleb(p) + uleb(lo) + uleb(hi) for p, lo, hi in ranges) + uleb(scope)
    return SemanticObject.create(Kind.BUILD, body + tail, refs)


def contract(obligations=(), mode=1, opt=0, verification=1, grants=uleb(0), steps=1 << 20, depth=64, memory=1 << 16,
             count=None, tail=b""):
    refs = cids(obligations)
    body = uleb(9) + uleb(mode) + uleb(opt) + uleb(verification) + grants + uleb(steps) + uleb(depth) + uleb(memory)
    body += uleb(len(refs) if count is None else count) + b"".join(uleb(k) for k in range(len(refs)))
    return SemanticObject.create(Kind.BUILD, body + tail, refs)


def grants(*items):
    """``(identity, capability kind, scope)`` triples, in the order given."""
    return uleb(len(items)) + b"".join(uleb(len(i)) + i + uleb(k) + uleb(len(s)) + s for i, k, s in items)


def closure(root, objects):
    """The store of the objects that ``root`` reaches."""
    reached, pending = {}, [root]
    while pending:
        cid = pending.pop()
        if cid not in reached:
            reached[cid] = objects[cid]
            pending.extend(objects[cid].references)
    return X.write_store(root, tuple(reached.values()))


class Stores:
    """The objects of one request: a process entry ``main`` whose status is ``SUBJECT``'s result."""

    def __init__(self, profile, more=(), entry=None):
        def body(program, block, rest):
            return block.op1(Operation.CALL_DIRECT, (block.const(B32, 3),), B32, entity=SUBJECT[0]), rest

        entry, objects = entry or R.main(body, objects=SUBJECT[1])
        self.target = X.x86_64_linux_exec_target()
        self.profile, self.policy = profile, trust_policy()
        module = object_with_refs(Kind.MODULE, (entry,))
        self.app = package(b"app", (module,), build_entries=((b"image", entry),))
        self.request = build_request(self.app, b"image", self.target, profile)
        self.snapshot = snapshot(self.request, b"resolver-v1", self.policy, (self.app,))
        self.objects = {item.cid: item for item in (*objects, *POST[1], *PRE[1], *WRONG[1], *more, *API.types, *API.symbols,
                                                    B1, B32, B64, SUBJECT[0], POST[0], PRE[0], WRONG[0], entry, module,
                                                    self.app,
                                                    self.target, profile, self.policy, self.request, self.snapshot)}

    def store(self, root, *extra):
        return closure(root.cid, {**self.objects, **{item.cid: item for item in extra}, root.cid: root})


@unittest.skipIf("XAXC" not in R.os.environ and R.PINNED < R.FIRST_RELEASE,
                 "NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the contract forms")
class ContractFormTests(R.RestrictedProfileTests.__base__):
    setUp = R.RestrictedProfileTests.setUp
    tearDown = R.RestrictedProfileTests.tearDown
    run_compiler = R.RestrictedProfileTests.run_compiler

    def verify(self, data):
        status, (record,) = self.run_compiler("verify", data, "record")
        return status, record

    def build(self, data):
        return self.run_compiler("build", data, "artifact", "provenance")

    def refused(self, stores, code=b"XAX.BUILD", of="profile"):
        """``verify`` rejects the request store with a record."""
        status, record = self.verify(stores.store(stores.request))
        self.assertEqual(status, 1, (of, record))
        self.assertIn(code, record)

    def test_without_obligations_the_artifact_is_the_plain_profiles(self):
        plain = Stores(build_profile())
        status, (image, _) = self.build(plain.store(plain.snapshot))
        self.assertEqual(status, 0, image)
        for profile in (contract(), contract(verification=2), contract(verification=3, memory=MEMORY_MAX),
                        contract(steps=1, depth=1, memory=1), contract(steps=(1 << 64) - 1)):
            stores = Stores(profile)
            status, record = self.verify(stores.store(stores.request))
            self.assertEqual(status, 0, record)
            status, (snapshot_data,) = self.run_compiler("resolve", stores.store(stores.request), "snapshot")
            self.assertEqual(status, 0, snapshot_data)
            for data in (snapshot_data, stores.store(stores.snapshot)):
                status, (artifact, written) = self.build(data)
                self.assertEqual(status, 0, artifact)
                self.assertEqual(artifact, image)
                self.assertIn(profile.cid, written)
        if LINUX:
            path = self.work / "image"
            path.write_bytes(image)
            path.chmod(0o755)
            self.assertEqual(subprocess.run([path], timeout=60).returncode, 7)

    def test_an_obligation_that_does_not_hold_is_refused(self):
        subject, post, pre, wrong = SUBJECT[0], POST[0], PRE[0], WRONG[0]
        for named, rule in (((obligation(subject, post=wrong),), "OBLIGATION-REFUTED"),
                            ((obligation(subject, pre=pre, post=wrong),), "OBLIGATION-CALLER"),  # ``main`` calls it
                            ((obligation(subject, ranges=((0, 0, 9),)),), "OBLIGATION-CALLER"),
                            ((obligation(subject, post=post),), "META-STEP-BUDGET")):  # 2**32 inputs
            stores = Stores(contract(named), named)
            data = stores.store(stores.request)
            status, record = self.verify(data)
            self.assertEqual(status, 0, record)  # the objects are well formed; only the build judges them
            status, (snapshot_data,) = self.run_compiler("resolve", data, "snapshot")
            self.assertEqual(status, 0, snapshot_data)
            status, (record, written) = self.build(snapshot_data)
            self.assertEqual(status, 1, record)
            decoded = C.CapabilityTests.record(record)
            self.assertEqual((decoded.rule, decoded.entity), (rule, named[0].cid.hex()), record)
            self.assertIsNone(written)

    def test_malformed_contract_profiles(self):
        named = (obligation(SUBJECT[0], post=POST[0]),)
        for name, profile in {
            "unknown mode": contract(mode=4),
            "grant to nobody": contract(grants=grants((b"", 1, b""))),
            "no mode": contract(mode=0),
            "no steps": contract(steps=0),
            "no depth": contract(depth=0),
            "no memory": contract(memory=0),
            "too much memory": contract(memory=MEMORY_MAX + 1),
            "count without references": contract(count=1),
            "fewer than the references": contract(named, count=0),
            "a plain profile as obligation": contract((build_profile(),)),
            "a function as obligation": contract((SUBJECT[0],)),
            "trailing byte": contract(tail=b"\0"),
            # steps written as two bytes
            "non-minimal number": SemanticObject.create(Kind.BUILD, b"\x09\x01\x00\x01\x00\x81\x00\x01\x01\x00"),
            "grants not sorted": contract(grants=grants((b"b", 1, b""), (b"a", 1, b""))),
            "grant twice": contract(grants=grants((b"a", 1, b""), (b"a", 1, b""))),
            "no such capability": contract(grants=grants((b"a", 10, b""))),
        }.items():
            self.refused(Stores(profile, (*named, build_profile())), of=name)

    def test_sorted_grants_are_well_formed(self):
        stores = Stores(contract(grants=grants((b"a", 1, b"x"), (b"a", 1, b"y"), (b"a", 2, b""), (b"b", 1, b""))))
        status, record = self.verify(stores.store(stores.request))
        self.assertEqual(status, 0, record)

    def test_malformed_obligations(self):
        subject, post, pre = SUBJECT[0], POST[0], PRE[0]
        for name, item in {
            "neither post nor range": obligation(subject, pre=pre),
            "empty range": obligation(subject, ranges=((0, 2, 1),)),
            "parameters not ascending": obligation(subject, ranges=((1, 0, 1), (0, 0, 1))),
            "parameter twice": obligation(subject, ranges=((0, 0, 1), (0, 0, 1))),
            "unknown scope": obligation(subject, post=post, scope=3),
            "evaluation with a precondition": obligation(subject, pre=pre, post=post, ranges=((0, 1, 1),), scope=2),
            "evaluation without a postcondition": obligation(subject, ranges=((0, 1, 1),), scope=2),
            "evaluation of a range": obligation(subject, post=post, ranges=((0, 1, 2),), scope=2),
            "evaluation that skips a parameter": obligation(subject, post=post, ranges=((1, 1, 1),), scope=2),
            "no scope": obligation(subject, post=post, scope=0),
            "subject not a function": obligation(B32, post=post),
            "predicate not a function": obligation(subject, post=B1),
            "unused reference": obligation(subject, post=post, extra=(pre,)),
            "trailing byte": obligation(subject, post=post, tail=b"\0"),
        }.items():
            self.refused(Stores(contract((item,)), (item,)), of=name)

    def test_an_obligation_is_no_profile(self):
        item = obligation(SUBJECT[0], post=POST[0])
        stores = Stores(item, (item,))
        for root in (stores.request, stores.snapshot):
            self.assertNotEqual(self.verify(stores.store(root))[0], 0)
            status, (artifact, _) = self.build(stores.store(root))
            self.assertNotEqual(status, 0, artifact)

    def test_provenance_of_a_contract_profile(self):
        stores = Stores(contract())
        record = provenance(stores.snapshot, stores.request, stores.target, stores.profile, bytes(32), bytes(32),
                            bytes(32))
        status, out = self.verify(stores.store(record))
        self.assertEqual(status, 0, out)

    def test_build_report_keeps_the_gate(self):
        named = (obligation(SUBJECT[0], post=WRONG[0]),)
        snapshot_path, artifact, written, report = (self.work / name for name in ("s.xax", "a", "p", "report"))
        for stores, expected in ((Stores(contract()), 0), (Stores(contract(named), named), 1)):
            snapshot_path.write_bytes(stores.store(stores.snapshot))
            written.unlink(missing_ok=True)
            report.unlink(missing_ok=True)
            status = subprocess.run([R.COMPILER, "build-report", snapshot_path, artifact, written, report],
                                    timeout=60).returncode
            self.assertEqual((status, written.exists(), report.exists()), (expected, not expected, not expected))
        self.assertIn(b"OBLIGATION-REFUTED", artifact.read_bytes())

    def test_build_signed_keeps_the_gate(self):
        """``build-signed`` of a signed APK: without obligations the plain profile's APK, with one no artifact."""
        from blake3 import blake3
        from benchmarks.bench_android_managed_bridge import ui_activity_fixture
        from test_xax_build import android_signing_capability
        from xax_apk_signing import encode_private_signing_capability
        from xax_build import ArtifactKind, BuildCapability, BuildCapabilityKind, CapabilityGrant
        from xax_manifest import AndroidManifestSpec, android_manifest_semantics

        signer = android_signing_capability()
        transport = encode_private_signing_capability(signer)
        capability = BuildCapability(BuildCapabilityKind.SIGN, bytes.fromhex(signer.identity_sha256))
        ui = ui_activity_fixture()
        manifest = android_manifest_semantics(AndroidManifestSpec("xax.generated", "xax.generated.XaxActivity",
                                                                  min_sdk=28, target_sdk=35, version_code=1,
                                                                  launcher=True))
        functions = [ui["activity_callback"], ui["listener_callback"]]
        carried = [*functions, ui["activity_export"], ui["listener_export"], ui["ui_semantics"], manifest]
        module = X.object_with_refs(Kind.MODULE, carried)
        app = package(b"android-app", (module,), build_entries=((b"apk", functions[0]),), capabilities=(capability,))
        plain = build_profile(grants=(CapabilityGrant(b"android-app", capability),))
        named = (obligation(SUBJECT[0], post=WRONG[0]),)
        target, policy = X.android_arm64_shared_target(), trust_policy()

        def signed(profile, more=()):
            request = build_request(app, b"apk", target, profile, requested_artifacts=(ArtifactKind.ANDROID_SIGNED_APK,))
            record = snapshot(request, b"android-resolver-v1", policy, (app,), external_digests=(blake3(transport).digest(),))
            objects = {item.cid: item for item in (*ui["reader"].objects(), *carried, *more, *SUBJECT[1], *WRONG[1],
                                                    SUBJECT[0], WRONG[0], B1, B32, module, app, target, profile, policy,
                                                    request, record)}
            paths = [self.work / name for name in ("s.xax", "a", "p", "transport")]
            paths[0].write_bytes(closure(record.cid, objects))
            paths[3].write_bytes(transport)
            paths[1].unlink(missing_ok=True)
            paths[2].unlink(missing_ok=True)
            status = subprocess.run([R.COMPILER, "build-signed", *paths, paths[3]], timeout=600).returncode
            return status, paths[1].read_bytes() if paths[1].exists() else None, paths[2].exists()

        status, image, _ = signed(plain)
        self.assertEqual(status, 0, image)
        self.assertEqual(signed(with_limits(plain)), (0, image, True))
        status, refusal, written = signed(with_limits(plain, named), named)
        self.assertEqual((status, written), (1, False), refusal)
        self.assertIn(b"OBLIGATION-REFUTED", refusal)

    def test_the_fields_of_a_profile_read_the_same_in_both_forms(self):
        """Forms 1 and 9 with the same mode, levels and grants: accepted alike, with one artifact.  (A grant to nobody is declined in a profile and rejected in
        a contract profile.)"""
        cases = {name: {"grants": value} for name, value in {
            "no grant": uleb(0),
            "grants sorted": grants((b"a", 1, b"x"), (b"a", 1, b"y"), (b"a", 2, b""), (b"b", 9, b"")),
            "grants not sorted": grants((b"b", 1, b""), (b"a", 1, b"")),
            "scopes not sorted": grants((b"a", 1, b"y"), (b"a", 1, b"x")),
            "grant twice": grants((b"a", 1, b""), (b"a", 1, b"")),
            "grant to nobody": grants((b"", 1, b"")),
            "capability 0": grants((b"a", 0, b"")),
            "capability 10": grants((b"a", 10, b"")),
            "grant cut short": uleb(1),
        }.items()}
        for mode in range(5):
            cases["mode %d" % mode] = {"mode": mode}
        for level in (0, 3, 200):
            cases["optimization %d" % level] = {"opt": level}
            cases["verification %d" % level] = {"verification": level}
        accepted = refused = 0
        for name, case in cases.items():
            fields = {"mode": 1, "opt": 0, "verification": 1, "grants": uleb(0), **case}
            head = uleb(fields["mode"]) + uleb(fields["opt"]) + uleb(fields["verification"]) + fields["grants"]
            outcomes = []
            for body in (uleb(1) + head, uleb(9) + head + uleb(1 << 20) + uleb(64) + uleb(1 << 16) + uleb(0)):
                stores = Stores(SemanticObject.create(Kind.BUILD, body))
                status, _ = self.verify(stores.store(stores.request))
                built, output = self.build(stores.store(stores.snapshot))
                self.assertLessEqual(max(status, built), 2, name)  # rejected or declined, never a failure
                outcomes.append((status == 0, built == 0, output[0] if built == 0 else None))
            self.assertEqual(outcomes[0], outcomes[1], name)
            accepted += outcomes[0][1] == 0
            refused += not outcomes[0][0]
        self.assertGreater(accepted, 2)
        self.assertGreater(refused, 4)


def with_limits(plain, named=()):
    """The contract profile with ``plain``'s mode, levels and grants and the given obligations."""
    refs = cids(named)
    body = uleb(9) + plain.body[1:] + uleb(1 << 20) + uleb(64) + uleb(1 << 16) + uleb(len(refs))
    return SemanticObject.create(Kind.BUILD, body + b"".join(uleb(k) for k in range(len(refs))), refs)


def as_contract(*args, **kwargs):
    return with_limits(build_profile(*args, **kwargs))


def resolved_unjudged(inputs, _everything):
    """``R.snapshot``'s last two steps.  The reference resolver has no contract profile, and the compiler's ``resolve``
    judges the program, so the snapshot is stated directly; the test's ``verify`` then judges it."""
    request, everything, policy = inputs
    by_cid = {item.cid: item for item in everything}
    record = snapshot(request, b"resolver-v1", policy, (by_cid[request.references[request.body[1]]],))
    return types.SimpleNamespace(data=closure(record.cid, {**by_cid, record.cid: record}))


def under_contract(module, case, **replaced):
    """``case`` of ``module`` again, with every build profile it states made a contract profile."""
    replaced["build_profile"] = as_contract

    class Under(case):
        @classmethod
        def setUpClass(cls):
            cls.plain = {name: getattr(module, name) for name in replaced}
            vars(module).update(replaced)
            super().setUpClass()

        @classmethod
        def tearDownClass(cls):
            super().tearDownClass()
            vars(module).update(cls.plain)

    return Under


# the profile's other readers: the restricted rules and the grants judge a contract profile as a plain one
RestrictedUnderContractTests = under_contract(
    R, R.RestrictedProfileTests, snapshot_store=resolved_unjudged,
    resolve_packages=lambda request, everything, policy, resolver: (request, everything, policy))
CapabilityUnderContractTests = under_contract(C, C.CapabilityTests)
# Which refusal a malformed package gets follows the order of the objects' identities, so another profile can move it:
# some are declined, as they are for some plain profiles and by the compiler without these forms.
RestrictedUnderContractTests.MALFORMED_REFUSALS = (1, 2)


if __name__ == "__main__":
    unittest.main()
