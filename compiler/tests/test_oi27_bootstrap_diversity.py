from __future__ import annotations
import json
import random
import shutil
from pathlib import Path
import tempfile
import unittest

from xax_compiler import Kind, SemanticObject, write_store

from benchmarks.bench_oi27_bootstrap_diversity import (
    EVIDENCE, EXPECTED_M11_ROOT, EXPECTED_M14_ROOT, GO_SOURCE, M11, M14, TIMING,
    _malformed_but_canonical, _rehashed_inner_corruption, _valid_semantic_divergence,
    build_checker, checker, experiment,
)

@unittest.skipUnless(shutil.which("go"), "UNAVAILABLE: the Go toolchain is not installed, so the independent checker cannot be built")
class OI27BootstrapDiversityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="oi27-test-")
        cls.binary=Path(cls.tmp.name)/"checker"
        cls.build=build_checker(cls.binary)

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def _path(self,name,data):
        p=Path(self.tmp.name)/name;p.write_bytes(data);return p

    def test_independent_checker_is_go_and_dependency_free(self):
        src=GO_SOURCE.read_text()
        self.assertIn("package main",src)
        self.assertNotIn("xax_compiler",src)
        self.assertGreater(self.build["bytes"],0)

    def test_independent_blake3_known_vectors(self):
        e=self._path("empty",b"");a=self._path("abc",b"abc")
        self.assertEqual(checker(self.binary,"hash",e).stdout.strip(),"af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262")
        self.assertEqual(checker(self.binary,"hash",a).stdout.strip(),"6437b3ac38465133ffb63b75273a8db548c558465d79db03fd359c6cd5bd9d85")

    def test_m11_and_m14_verify_with_pinned_roots(self):
        self.assertEqual(checker(self.binary,"verify",M11,EXPECTED_M11_ROOT).returncode,0)
        self.assertEqual(checker(self.binary,"verify",M14,EXPECTED_M14_ROOT).returncode,0)

    def test_rewrite_is_byte_identical(self):
        out=Path(self.tmp.name)/"rewrite.xax"
        self.assertEqual(checker(self.binary,"rewrite",M14,output=out).returncode,0)
        self.assertEqual(out.read_bytes(),M14.read_bytes())

    def test_valid_semantic_divergence_requires_pinned_root(self):
        p=self._path("diverge.xax",_valid_semantic_divergence())
        self.assertEqual(checker(self.binary,"verify",p,"-").returncode,0)
        self.assertNotEqual(checker(self.binary,"verify",p,EXPECTED_M11_ROOT).returncode,0)

    def test_independent_semantics_catches_primary_verifier_omission(self):
        p=self._path("badsem.xax",_malformed_but_canonical())
        self.assertEqual(checker(self.binary,"container",p).returncode,0)
        self.assertNotEqual(checker(self.binary,"verify",p,"-").returncode,0)

    def test_semantic_mode_fixtures(self):
        """ADR-502: ``xaxc verify`` accepts every ``accept_`` store here and no ``reject_`` store."""
        fixtures=sorted((Path(__file__).parent/"fixtures"/"independent_checker").glob("*.xax"))
        self.assertEqual(len(fixtures),22)
        for path in fixtures:
            with self.subTest(fixture=path.name):
                self.assertEqual(checker(self.binary,"verify",path,"-").returncode,0 if path.name.startswith("accept_") else 1)

    def test_read_mode_reads_every_store_of_the_repository(self):
        """ADR-555: every object kind decodes; only the stores made to be refused are refused."""
        root=Path(__file__).resolve().parents[1]
        refused={"checked-reject-unknown-96.xax","wrong_kind_type.xax","snapshot_missing_signature.xax",
                 "u002_GRAPH-VALUE-DEFINED.xax","reject_constant_unused_high_bits.xax","reject_metadata_record.xax",
                 "reject_missing_result_index.xax","reject_package_empty_name.xax",
                 "reject_package_without_modules.xax","reject_uleb_past_64_bits.xax",
                 *(path.name for path in (root/"tests"/"fixtures"/"declared_rejections").glob("s*.xax"))}
        seen=set()
        for path in sorted(root.rglob("*.xax")):
            result=checker(self.binary,"read",path,"-")
            self.assertEqual(result.returncode,1 if path.name in refused else 0,(str(path),result.stderr))
            seen.add(path.name)
        self.assertLessEqual(refused,seen)

    def _read(self,name,*objects):
        """``read`` of a store rooted at the first object, holding all of them."""
        return checker(self.binary,"read",self._path(name,write_store(objects[0].cid,objects)),"-")

    def test_read_mode_accepts_and_refuses(self):
        """One store for each rule of read mode; a refusal is exit 1 with its reason, never a crash."""
        make=SemanticObject.create
        def refs(*objects): return [o.cid for o in objects]
        def at(wanted,*objects): return bytes([sorted(refs(*objects)).index(wanted.cid)])
        bits=make(Kind.TYPE,bytes([1,8]))
        graph=make(Kind.GRAPH_FRAGMENT,bytes([1,0, 0,0, 3,0]))
        function=make(Kind.FUNCTION,bytes([0,0,0]),refs(graph))
        module=make(Kind.MODULE,bytes([1,0]),refs(function))
        policy=make(Kind.BUILD,bytes([4,0,0,0,0]))
        value=make(Kind.BUILD,bytes([6,0,1,65,1,66,1,67]),refs(bits))
        optimization=make(Kind.BUILD,bytes([7,1,1,1,1,1,1,1,1,1,0]))
        package=lambda tail: make(Kind.PACKAGE,bytes([1,80,1,0])+tail,refs(module))
        two=package(bytes([2,2,1,97,2,1,98, 0,0,0, 2,1,0,2,0]))
        type_=lambda *body: make(Kind.TYPE,bytes(body))
        carrier=make(Kind.TARGET,bytes([1,120]))
        profile=make(Kind.BUILD,bytes([1,1,0,0,0]))
        used=(two,carrier,profile)
        closure=(*used,module,function,graph)
        # ADR-554: an obligation (form 8) of ``function`` and the contract profiles (form 9) that name it or nothing
        owes=lambda *body: make(Kind.BUILD,bytes(body),refs(function))
        obligation=owes(8,0,0,1,0,0,1)
        def contract(*named,body=None):
            body=body or bytes([9,1,0,0,0,1,1,1,len(named),*range(len(named))])
            return make(Kind.BUILD,body,refs(*named))
        owed=(obligation,function,graph)
        def request(*artifacts):
            body=bytes([2])+at(two,*used)+bytes([0])+at(carrier,*used)+at(profile,*used)+bytes([0,0,len(artifacts),*artifacts])
            return make(Kind.BUILD,body,refs(*used))
        accepted={
            "function":(module,function,graph), "trust-policy":(policy,), "signature":(value,bits),
            "optimization":(optimization,), "two-dependencies":(two,module,function,graph),
            "contract-owned":(type_(4,1,1,16,0,0),), "effect-instance":(type_(3,1,2),), "link":(type_(11),),
            "tuple":(make(Kind.TYPE,bytes([8,2,0,0]),refs(bits)),bits),
            "carrier":(carrier,), "request":(request(1),*closure),
            "obligation":owed, "ranged-obligation":(owes(8,0,0,0,2,0,0,9,3,4,4,1),function,graph),
            "evaluation":(owes(8,0,0,1,0,1,0,7,7,2),function,graph),
            "empty-contract":(contract(),), "contract":(contract(obligation),*owed),
            "secret":(make(Kind.TYPE,bytes([12,8]),refs(bits)),bits),
        }
        for name,objects in accepted.items():
            with self.subTest(accepted=name):
                result=self._read(name,*objects)
                self.assertEqual(result.returncode,0,result.stderr)
        node=lambda *body: make(Kind.GRAPH_FRAGMENT,bytes([1,0,0,1,*body,3,0]))
        refused={
            "trailing bytes":(type_(1,8,0),),
            "unused reference":(make(Kind.TYPE,bytes([1,8]),refs(module)),module,function,graph),
            "where [3 4 5 6 8 11] is required":(make(Kind.MODULE,bytes([1,0]),refs(graph)),graph),
            "reference list is not in order":(make(Kind.MODULE,bytes([1,1]),refs(function)),function,graph),
            "reference index out of range":(make(Kind.FUNCTION,bytes([1,0,0]),refs(graph)),graph),
            "type form 13":(type_(13),),
            "does not wrap the bits type":(make(Kind.TYPE,bytes([12,16]),refs(bits)),bits),
            "alignment":(make(Kind.TYPE,bytes([2,1,0,3,3]),refs(bits)),bits),
            "effect instance":(type_(3,1,0),),
            "short resource form":(type_(4,2,1),),
            "resource flags 17":(type_(4,1,1,17,0,0),),
            "resource transitions":(type_(4,1,1,4,0,2,3,2),),
            "sum without variants":(type_(10,0),),
            "empty name or identity":(make(Kind.TARGET,bytes([0])),),
            "target profile 9":(make(Kind.TARGET,bytes([1,120,9])),),
            "operation 96":(node(96,0,0),),
            "value names no parameter or result":(node(1,1, 1,0,0,0, 0),),
            "edge target":(make(Kind.GRAPH_FRAGMENT,bytes([1,0,0,0,1,1,0])),),
            "terminator 5":(make(Kind.GRAPH_FRAGMENT,bytes([1,0,0,0,5])),),
            "trap payload":(make(Kind.GRAPH_FRAGMENT,bytes([1,0,0,0,4,1,0x80])),),
            "truncated":(make(Kind.GRAPH_FRAGMENT,bytes([1,0,0,0,4,9])),),
            "empty recursion group":(make(Kind.RECURSION_GROUP,bytes([0])),),
            "recursion group member":(make(Kind.FUNCTION,bytes([0,1]),refs(make(Kind.RECURSION_GROUP,bytes([1,0,0,0]),refs(graph)))),
                                      make(Kind.RECURSION_GROUP,bytes([1,0,0,0]),refs(graph)),graph),
            "list is not strictly sorted":(package(bytes([2,2,1,98,2,1,97, 0,0,0, 0])),module,function,graph),
            "build form 10":(make(Kind.BUILD,bytes([10])),),
            "obligation requires nothing":(owes(8,0,0,0,0,1),function,graph),
            "empty range":(owes(8,0,0,0,1,0,2,1,1),function,graph),
            "range parameter 0":(owes(8,0,0,0,2,0,0,1,0,0,1,1),function,graph),
            "scope 3":(owes(8,0,0,1,0,0,3),function,graph),
            "evaluation without its arguments":(owes(8,0,0,1,0,1,0,3,4,2),function,graph),
            "reference of kind 4":(make(Kind.BUILD,bytes([8,0,0,1,0,0,1]),refs(bits)),bits),
            "evaluation steps 0":(contract(body=bytes([9,1,0,0,0,0,1,1,0])),),
            "evaluation memory 917505":(contract(body=bytes([9,1,0,0,0,1,1,0x81,0x80,0x38,0])),),
            "bad reference list":(make(Kind.BUILD,bytes([9,1,0,0,0,1,1,1,0]),refs(obligation)),*owed),
            "reference is not build form [8]":(contract(profile),profile),
            "boolean is not 0 or 1":(make(Kind.BUILD,bytes([4,2,0,0,0])),),
            "request without artifacts":(request(),*closure),
        }
        refused["boolean is not 0 or 1 "]=(make(Kind.CALL_CONTRACT,bytes([0,0,2,0])),)
        for reason,objects in refused.items():
            with self.subTest(refused=reason):
                result=self._read("refused",*objects)
                self.assertEqual(result.returncode,1,(result.stdout,result.stderr))
                self.assertIn(reason.strip(),result.stderr)

    def test_read_mode_never_crashes_on_a_changed_body(self):
        """Random bodies under the references of real objects: always accepted or refused (exit 0 or 1)."""
        rng=random.Random(555)
        bits=SemanticObject.create(Kind.TYPE,bytes([1,8]))
        for trial in range(300):
            kind=Kind(rng.randint(1,11))
            body=bytes(rng.choice((0,1,1,2,3,4,5,7,0x80,0xff)) for _ in range(rng.randint(0,40)))
            referenced=[bits.cid] if trial%2 else []
            top=SemanticObject.create(kind,body,referenced)
            result=self._read("random",*((top,bits) if referenced else (top,)))
            self.assertIn(result.returncode,(0,1),(int(kind),body,referenced,result.stderr))

    def test_hash_checker_catches_rehashed_inner_corruption(self):
        p=self._path("hashbug.xax",_rehashed_inner_corruption(M11.read_bytes()))
        self.assertNotEqual(checker(self.binary,"container",p).returncode,0)

    def test_runtime_corruption_rejects(self):
        data=bytearray(M14.read_bytes());data[len(data)//2]^=1
        p=self._path("runtime.xax",bytes(data))
        self.assertNotEqual(checker(self.binary,"container",p).returncode,0)

    def test_deterministic_experiment_without_timings(self):
        a,_=experiment(measure=False);b,_=experiment(measure=False)
        self.assertEqual(a,b)
        self.assertTrue(a["comparison"]["independent_rewrite_byte_identical"])
        self.assertTrue(all(v.get("detected",v.get("detected_by_pinned_release_root",v.get("detected_by_independent_semantics",False))) for v in a["fault_injection"].values()))

    def test_committed_evidence_shape(self):
        if not EVIDENCE.exists() or not TIMING.exists(): self.skipTest("evidence not generated")
        e=json.loads(EVIDENCE.read_text());t=json.loads(TIMING.read_text())
        self.assertEqual(e["status"],"closed")
        self.assertEqual(e["selected_threshold"],"release-only independent verifier+canonical-serializer/hash checker; no permanent second compiler")
        self.assertEqual(e["host_observations_nonsemantic"],t["host"])

if __name__=="__main__": unittest.main()
