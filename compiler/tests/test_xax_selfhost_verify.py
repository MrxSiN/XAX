"""S6b.2 (ADR-144): the XAX store verifier decides functions, reference lists, call contracts, and rootedness.

Random function stores (straight-line and branching graphs returning
parameters, node results, or constants; several functions per module), call
contracts, and their mutations (function and reference-list body bytes,
swapped interface types, return values of another type, boolean bytes,
unreachable objects) are verified with the XAX store verifier's verdicts used
and not used.  The outcome and exact diagnostic must be identical, a verdict
must never hold for an object the bootstrap rejects, and the verifier must
prove every function, list, and contract of the valid stores.
"""

from __future__ import annotations

import platform
import random
import sys
import unittest

from xax_compiler import (
    EffectDomain, IntCompare, Kind, Operation, SemanticObject, StoreReader, XaxError, bits_type, call_contract, effect_type, object_with_refs,
    verify_store, write_store,
)
from xax_graph_builder import GraphBuilder

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")
B1, B8, B32 = bits_type(1), bits_type(8), bits_type(32)
IO = effect_type(EffectDomain.IO, 2)
MUTATIONS = (None, None, None, "function_byte", "return_type", "list_byte", "contract_flag", "unreachable")


def _function(rng: random.Random):
    graph = GraphBuilder()
    graph.track(B1, B8, B32)
    entry = graph.block(B32, B32)
    a, b = entry.params
    value = entry.op1(rng.choice((Operation.ADD_WRAP, Operation.BIT_XOR, Operation.MUL_WRAP)), (a, b), B32)
    if rng.random() < 0.5:
        condition = entry.op1(Operation.INT_COMPARE, (value, entry.const(B32, rng.randrange(9))), B1, attributes=(IntCompare.ULT,))
        left, right = graph.block(B32), graph.block(B32)
        entry.cbr(condition, left, (value,), right, (a,))
        left.ret(left.op1(Operation.ADD_WRAP, (left.params[0], left.const(B32, 1)), B32))
        right.ret(right.params[0])
    else:
        entry.ret(rng.choice((value, a, entry.const(B32, rng.randrange(1 << 32)))))
    function = graph.function((B32, B32), (B32,))
    return function, list(graph.objects.values())


def _store(rng: random.Random, mutation: str | None):
    functions, objects = [], []
    for _ in range(rng.randrange(1, 4)):
        function, items = _function(rng)
        functions.append(function)
        objects += items
    contract = call_contract((B32, IO), (B32, IO), may_return=True, may_trap=rng.random() < 0.5)
    members = [*functions, contract]
    if mutation == "function_byte":
        target = functions[0]
        body = bytearray(target.body)
        position = rng.randrange(len(body))
        body[position] = rng.choice((0, 1, 2, 3, 127, 200, body[position] ^ 1))
        mutated = SemanticObject.create(Kind.FUNCTION, bytes(body), list(target.references))
        members[0] = mutated
    if mutation == "return_type":
        target = functions[0]
        _graph, *_rest = target.references
        graph_object = next(item for item in objects if item.cid in target.references and item.kind == Kind.GRAPH_FRAGMENT)
        from xax_compiler import function as make_function

        members[0] = make_function(graph_object, (B32, B32), (B8,))
        objects.append(B8)
    if mutation == "contract_flag":
        body = bytearray(contract.body)
        body[-1 if rng.random() < 0.5 else -2] = rng.choice((2, 7, 255))
        members[-1] = SemanticObject.create(Kind.CALL_CONTRACT, bytes(body), list(contract.references))
    module = object_with_refs(Kind.MODULE, members)
    if mutation == "list_byte":
        body = bytearray(module.body)
        position = rng.randrange(len(body))
        body[position] = rng.choice((0, 1, 5, 127, body[position] ^ 1))
        module = SemanticObject.create(Kind.MODULE, bytes(body), list(module.references))
    root = object_with_refs(Kind.PROGRAM_ROOT, [module])
    candidates = {item.cid: item for item in (*objects, B32, IO, *members, module, root)}
    stored, pending = {}, [root.cid]
    while pending:  # the objects reachable from the root
        cid = pending.pop()
        if cid in stored or cid not in candidates:
            continue
        stored[cid] = candidates[cid]
        pending.extend(stored[cid].references)
    if mutation == "unreachable":
        stray = bits_type(rng.choice((3, 5, 7, 11)))
        stored[stray.cid] = stray
    try:
        return StoreReader(write_store(root.cid, list(stored.values())))
    except XaxError:
        return None


def _verify(reader, use_xax: bool):
    import xax_compiler

    saved = xax_compiler._xax_verify_store
    if not use_xax:
        xax_compiler._xax_verify_store = lambda _reader, _objects: (False, {})
    xax_compiler._PARSED_GRAPHS.clear()
    try:
        xax_compiler.verify_store(reader)
        return ("accept",)
    except XaxError as error:
        d = error.diagnostic
        return ("reject", d.code, d.rule, d.entity, repr(d.expected), repr(d.actual))
    finally:
        xax_compiler._xax_verify_store = saved


# #347: a graph fragment that references a type the store does not hold (a fuzzed input, 863 bytes). The store
# verifier's contract diagnostic quoted the missing type by its NONE index and crashed (IndexError) instead of
# rejecting.
MISSING_TYPE_STORE = bytes.fromhex(
    "58415800010001c437e777ca3ee7b24fdfda4d9a1adf19036214db60b913ffe1a616a74be77fc3060000ac0128f1deec106cba698cce"
    "c0c1124346f2bef9199319cf928f5377975640f0c6320601008701187838365f36342d6c696e75782d656c662d657865632d76310201"
    "050540401020040102080900020a0b3e01020305060708090a0b0c0d0e0f101112131415161718262728292a2b2c2d2e2f3031323334"
    "35363738393a3b3c3d3e3f42434445464748494a4b4c4d4e04010203040220400101050102030405010101000001010102010b802001"
    "675abb4f95595656155d00bda6661d3056953bf20905250ad0f7af4f7f6f4f979b02010228f1deec106cba698ccec0c1124346f2bef9"
    "199319cf928f5377975640f0c632d295ae61e8e2de5acad4a12673d5a89fc47ae2ceaf37b7c8ec90d7b5160f9820030200012670bc72"
    "1413a0e348b918104f74735b38a2f0fa24d6faaf4597eff803ef931a6c04010002012046c437e777ca3ee7b24fdfda4d9a1adf190362"
    "14db60b913ffe1a616a74be77fc30101015abb4f95595656155d00bda6661d3056953bf20905250ad0f7af4f7f6f4f979b02010069d2"
    "95ae61e8e2de5acad4a12673d5a89fc47ae2ceaf37b7c8ec90d7b5160f982003010270bc721413a0e348b918104f74735b38a2f0fa24"
    "d6faaf4597eff803ef931a6ce7def63174af360b0b4675733cef525c09c5c997175f02718e9081e5edf80e460501010001004ee7def6"
    "3174af360b0b4675733cef525c09c5c997175f02718e9081e5edf80e46070101f4238495d658896facccbbb6800ad4e5a80f498e3040"
    "00c85247fa1116aa11410a01000100000301000000d20128f1deec106cba698ccec0c1124346f2bef9199319cf928f5377975640f0c6"
    "322aac015abb4f95595656155d00bda6661d3056953bf20905250ad0f7af4f7f6f4f979bd8016770bc721413a0e348b918104f74735b"
    "38a2f0fa24d6faaf4597eff803ef931a6cc00226c437e777ca3ee7b24fdfda4d9a1adf19036214db60b913ffe1a616a74be77fc3e702"
    "46d295ae61e8e2de5acad4a12673d5a89fc47ae2ceaf37b7c8ec90d7b5160f9820ae0369e7def63174af360b0b4675733cef525c09c5"
    "c997175f02718e9081e5edf80e4698044ea1f7455e2fbaf61066d2e5be3d2d6e611e42898a8ec54a81eb7282860dfe0a0658415845"
)


class MissingReferenceTests(unittest.TestCase):
    def test_missing_reference_rejects_without_crashing(self):
        with self.assertRaises(XaxError) as caught:
            verify_store(StoreReader(MISSING_TYPE_STORE))
        self.assertEqual(caught.exception.diagnostic.rule, "ID-REFERENCE-RESOLVED")


@unittest.skipUnless(LINUX_X86_64, "requires a Linux x86-64 host")
class SelfhostStoreVerifierTests(unittest.TestCase):
    def test_stores_agree_with_the_bootstrap(self):
        import xax_compiler

        rng = random.Random(144)
        valid = proven_valid = rejected = decided = 0
        for trial in range(160):
            mutation = MUTATIONS[trial % len(MUTATIONS)]
            reader = _store(rng, mutation)
            if reader is None:
                continue
            bootstrap = _verify(reader, False)
            with self.subTest(trial=trial, mutation=mutation):
                self.assertEqual(_verify(reader, True), bootstrap)
                objects = {item.cid: item for item in reader.objects()}
                store_ok, proven = xax_compiler._xax_verify_store(reader, objects)
                if bootstrap[0] == "reject":
                    rejected += 1
                    failing = bytes.fromhex(bootstrap[3]) if len(bootstrap[3]) == 64 else None
                    verdict = proven.get(failing)
                    if isinstance(verdict, xax_compiler._XaxRejection):
                        # S8c.19 (ADR-237): XAX rejected the object itself, with the bootstrap's diagnostic.
                        decided += 1
                        self.assertEqual((verdict[0], verdict[1], repr(verdict[2]), repr(verdict[3])), (bootstrap[1], bootstrap[2], *bootstrap[4:]))
                    else:
                        self.assertNotIn(failing, proven, "XAX proved the object the bootstrap rejects")
                    if bootstrap[2] in ("ID-ROOTED-STORE", "ID-MERKLE-ACYCLIC"):
                        self.assertFalse(store_ok)
                else:
                    valid += 1
                    expected = {cid for cid, item in objects.items() if item.kind in (Kind.FUNCTION, Kind.MODULE, Kind.PROGRAM_ROOT, Kind.CALL_CONTRACT)}
                    proven_valid += store_ok and expected <= set(proven)
        self.assertGreater(valid, 40)
        self.assertGreater(rejected, 30)
        self.assertGreater(decided, 10)
        self.assertEqual(proven_valid, valid)


if __name__ == "__main__":
    unittest.main()
