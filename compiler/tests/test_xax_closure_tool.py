"""The closure record (ADR-494): its capability section (ADR-507) from the committed tool's own build, and its
declassification lines (ADR-546) from programs whose declassifying nodes are known here by construction.

The expected lines come from the reference decoders and from the fixtures, not from the tool.

The programs with secrets are built by ``$XAXC``, else the pinned seed; a seed of a release before 0062 does not have the
secret rules, so without ``XAXC`` those tests are not run until such a seed is pinned.
"""

import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import test_xax_secret as S
from xax_compiler import (
    Block, Kind, Operation, RecursionMember, StoreReader, Terminator, _decode_effect_type, _is_effect, decode_foreign_function,
    function, graph_fragment, recursion_group,
)

COMPILER = Path(__file__).resolve().parents[1]
TOOL = COMPILER / "bootstrap" / "closure-tool" / "xax_closure.xax"
SEED = str(COMPILER / "bootstrap" / "seed" / "xaxc-linux-x86_64")
DOMAINS = ("memory", "io", "syscall", "device", "filesystem", "network", "time", "random", "privileged", "unsafe", "atomic")


def capability_lines(store):
    """``capability`` for each foreign declaration and ``indirect`` for each call contract, in CID order."""
    held = {item.cid: item for item in store.objects()}
    lines = []
    for cid, item in sorted(held.items()):
        if item.kind == Kind.TARGET and b"foreign-function-v1" in item.body:
            declared = decode_foreign_function(item)
            word, interface = "capability", declared.inputs + declared.outputs
        elif item.kind == Kind.CALL_CONTRACT:
            word, interface = "indirect", item.references
        else:
            continue
        found = {_decode_effect_type(held[t]).domain for t in interface if _is_effect(held[t])}
        names = ",".join(name for number, name in enumerate(DOMAINS, 1) if number in found) or "-"
        lines.append(f"{word} {cid.hex()} {names}")
    return lines


def placed(parameters, items, returns=()):
    """``(function, graph)`` of the blocks ``items``."""
    graph = S.keep(graph_fragment(items))
    return S.keep(function(graph, tuple(parameters), tuple(returns))), graph


def declassification_fixture():
    """``(members, expected)``: functions of a module, and the ``(graph CID, block, node)`` of every node in them that
    declassifies.  Every other node, concealing and widening ones included, is not listed."""
    P, R, B1, B8, B32, B64, S8, S32, S64 = S.P, S.R, S.B1, S.B8, S.B32, S.B64, S.S8, S.S32, S.S64
    conceal, declassify, node = S.conceal, S.declassify, S.node
    members, expected = [], []

    def add(parameters, items, returns, *places):
        made, graph = placed(parameters, items, returns)
        members.append(made)
        expected.extend((graph.cid, block, at) for block, at in places)
        return made

    ret = Terminator.return_
    # twice in one block, around a widening of the secret and a public widening
    twice = add((B32,), [Block((B32,), (conceal(P(0, 0), S32), declassify(R(0, 0), B32), conceal(R(0, 0), S64),
                                        declassify(R(0, 2), B64), conceal(P(0, 0), B64)), ret((R(0, 1),)))], (B32,), (0, 1), (0, 3))
    # a later block: a value of the block before it, and a block parameter
    add((B32,), [Block((B32,), (conceal(P(0, 0), S32),), Terminator.branch(1, (R(0, 0),))),
                 Block((S32,), (declassify(R(0, 0), B32), declassify(P(1, 0), B32)), ret((R(1, 1),)))], (B32,), (1, 0), (1, 1))
    add((S32,), [Block((S32,), (S.compare(P(0, 0), P(0, 0), S.S1), declassify(R(0, 0), B1)), ret((R(0, 1),)))], (B1,), (0, 1))
    # a second result of a node is not mistaken for its first: the byte loaded from secret storage
    add((B8,), [Block((B8,), (
        node(Operation.STACK_ALLOC, (), (S.secret_pointer(S8, 8), S.OWNER, S.MEM), attributes=(1, 8)), conceal(P(0, 0), S8),
        node(Operation.STORE_BITS_LE, (R(0, 0, 0), R(0, 1), R(0, 0, 2)), (S.MEM,), attributes=(1, 1)),
        node(Operation.LOAD_BITS_LE, (R(0, 0, 0), R(0, 2)), (S8, S.MEM), attributes=(1, 1)), declassify(R(0, 3, 0), B8),
        node(Operation.STACK_END, (R(0, 0, 1), R(0, 3, 1)), ())), ret((R(0, 4),)))], (B8,), (0, 4))
    add((B32,), [Block((B32,), (node(Operation.CALL_DIRECT, (P(0, 0),), (B32,), entity=twice),), ret((R(0, 0),)))], (B32,))
    add((B8,), [Block((B8,), (conceal(P(0, 0), S32), conceal(R(0, 0), S64)), ret(()))], ())
    # a block that nothing reaches
    add((B8,), [Block((B8,), (), ret(())), Block((S32,), (declassify(P(1, 0), B32),), ret(()))], (), (1, 0))
    # the second result of a node, whose first is public
    both = add((B8, S32), [Block((B8, S32), (), ret((P(0, 0), P(0, 1))))], (B8, S32))
    add((B8,), [Block((B8,), (conceal(P(0, 0), S32), node(Operation.CALL_DIRECT, (P(0, 0), R(0, 0)), (B8, S32), entity=both),
                              declassify(R(0, 1, 1), B32)), ret((R(0, 2),)))], (B32,), (0, 2))

    def group(first, out):
        """One member order of a two-member group; the first member declassifies."""
        def member(callee, declassifies):
            nodes = [conceal(P(0, 0), S32), declassify(R(0, 0), B32)] if declassifies else []
            nodes.append(node(Operation.CALL_GROUP_MEMBER, (P(0, 0),), (), member=callee))
            graph = S.keep(graph_fragment([Block((B32,), tuple(nodes), ret(()))]))
            return RecursionMember(graph, (B32,), ()), graph

        (a, graph_a), (b, _graph_b) = member(first, True), member(out, False)
        return S.keep(recursion_group([a, b] if first == 1 else [b, a])), graph_a

    return members, expected, [group(1, 0), group(0, 1)]


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 seed")
class ClosureToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.directory = Path(temporary.name)
        snapshot, cls.tool = cls.directory / "tool.snapshot", cls.directory / "tool"
        subprocess.run([SEED, "resolve", TOOL, snapshot], check=True)
        subprocess.run([SEED, "build", snapshot, cls.tool, cls.directory / "tool.provenance"], check=True)
        cls.tool.chmod(0o755)
        cls.own = (snapshot, cls.tool, cls.directory / "tool.provenance")

    def record(self, snapshot, artifact, provenance):
        """``(exit status, record lines)`` of the tool."""
        output = self.directory / "record"
        output.unlink(missing_ok=True)
        status = subprocess.run([self.tool, snapshot, artifact, provenance, output], timeout=300).returncode
        if status != 0:
            return status, []
        first = output.read_bytes()
        output.unlink()
        subprocess.run([self.tool, snapshot, artifact, provenance, output], timeout=300, check=True)
        self.assertEqual(output.read_bytes(), first)                    # the record is a function of the three files
        return status, first.decode("ascii").split("\n")

    def built(self, data: bytes):
        given = os.environ.get("XAXC")
        if not given and S.pinned_release() < S.FIRST_RELEASE:
            self.skipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the secret rules")
        compiler = str(Path(given).resolve()) if given else SEED
        names = [self.directory / name for name in ("request.xax", "program.snapshot", "image", "program.provenance")]
        request, snapshot, image, provenance = names
        request.write_bytes(data)
        subprocess.run([compiler, "resolve", request, snapshot], check=True, timeout=900)
        subprocess.run([compiler, "build", snapshot, image, provenance], check=True, timeout=900)
        return self.record(snapshot, image, provenance)

    def test_every_declassification_is_listed_and_nothing_else(self):
        members, expected, groups = declassification_fixture()
        listed = 0
        for held, graph in groups:                  # one member order is rejected for its order alone
            entry, target = S.process_entry(False)
            data = S.requested(entry, target, members=(entry, *members, held))
            try:
                status, lines = self.built(data)
            except subprocess.CalledProcessError:
                continue
            listed += 1
            self.assertEqual(status, 0)
            want = sorted([*expected, (graph.cid, 0, 1)])
            self.assertEqual([line for line in lines if line.startswith("declassify ")],
                             [f"declassify {cid.hex()} {block} {at}" for cid, block, at in want])
            for line in lines:                      # each line follows the object line of its graph
                if line.startswith("declassify "):
                    before = lines[:lines.index(line)]
                    self.assertEqual(next(item for item in reversed(before) if item.startswith("object ")),
                                     f"object {line.split()[1]} {int(Kind.GRAPH_FRAGMENT)}")
            self.assertFalse([line for line in lines if line.startswith("secret-release ")])
        self.assertEqual(listed, 1)

    def test_a_release_of_secret_memory_is_listed(self):
        for hidden in (False, True):
            with self.subTest(secret=hidden):
                status, lines = self.built(S.memory_process(hidden, request=True))
                self.assertEqual(status, 0)
                released = [line.split()[1] for line in lines if line.startswith("secret-release ")]
                self.assertEqual(len(released), int(hidden))
                self.assertEqual(len([line for line in lines if line.startswith("declassify ")]), int(hidden))
                for cid in released:                # the line follows the declaration's own import line
                    before = lines[lines.index(f"secret-release {cid}") - 1].split()
                    self.assertEqual(before[:2], ["import", cid])
                    self.assertTrue(before[-1].startswith("11:"), before)      # munmap

    def test_capability_section_of_its_own_build(self):
        snapshot = self.own[0]
        status, lines = self.record(*self.own)
        self.assertEqual(status, 0)
        self.assertEqual((lines[0], lines[-2]), ("xax-closure-v3", "end"))
        self.assertFalse([line for line in lines if line.startswith(("declassify ", "secret-release "))])
        expected = capability_lines(StoreReader(snapshot.read_bytes()))
        self.assertTrue(expected)
        self.assertEqual(lines[lines.index("capabilities") + 1:lines.index("sites")], expected)


if __name__ == "__main__":
    unittest.main()
