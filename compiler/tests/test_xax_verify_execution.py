"""Differential test of the production verifier against execution (#348, ADR-538).

Each program passes one to three stack storages through random blocks and branches (loops, joins, irreducible graphs),
with stores, loads, derived pointers, re-allocation and exchanged values. The pinned seed of this host verifies it, and
a small interpreter walks its paths, taking every branch both ways up to a bound. No accepted program may make an
invalid memory use. The verifier may reject a program on which no walked path fails.
"""

from __future__ import annotations

import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import xax_compiler as X

Op, Ref = X.Operation, X.ValueRef
BYTE4, BIT = X.bits_type(32), X.bits_type(1)
PTR, OWNER, TOKEN = X.pointer_type(BYTE4, X.Permission.READ_WRITE, 1), X.stack_owner_type(), X.memory_effect_type()
SIZE = 12  # bytes of each storage; every access is four bytes


class Block:
    def __init__(self, index, types):
        self.index, self.types, self.nodes, self.term = index, list(types), [], None

    def params(self):
        return [Ref.parameter(self.index, i) for i in range(len(self.types))]

    def node(self, op, operands, results=(), attributes=(), entity=None):
        self.nodes.append(X.Node(op, tuple(operands), tuple(results), entity=entity, attributes=tuple(attributes)))
        return [Ref.node_result(self.index, len(self.nodes) - 1, i) for i in range(len(results))]


def program(rng):
    """(store bytes, blocks) of one random function over ``storages`` stack storages."""
    storages = rng.choice([1, 2, 2, 3])
    constants = [X.constant(BYTE4, value) for value in range(SIZE)]
    blocks = [Block(0, [BYTE4])]
    blocks += [Block(i, [PTR, OWNER, TOKEN] * storages) for i in range(1, rng.randrange(3, 8))]
    initialized = [rng.sample((0, 4, 8), rng.choice([1, 2, 3, 3])) for _ in range(storages)]

    def const(block, value):
        return block.node(Op.CONSTANT, (), (BYTE4,), entity=constants[value])[0]

    def at(block, pointer, offset):
        return block.node(Op.ADDRESS_OFFSET, (pointer,), (PTR,), (offset,))[0] if offset else pointer

    def store(block, pointer, token, offset):
        return block.node(Op.STORE_BITS_LE, (at(block, pointer, offset), const(block, 7), token), (TOKEN,), (4, 1))[0]

    def fresh(block, storage):
        pointer, owner, token = block.node(Op.STACK_ALLOC, (), (PTR, OWNER, TOKEN), (SIZE, 4))
        for offset in initialized[storage]:
            if rng.random() < 0.95:
                token = store(block, pointer, token, offset)
        return [pointer, owner, token]

    for block in blocks:
        if block.index == 0:
            held = [fresh(block, s) for s in range(storages)]
        else:
            held = [block.params()[3 * s:3 * s + 3] for s in range(storages)]
        for _ in range(rng.randrange(3)):
            s = rng.randrange(storages)
            pointer, owner, token = held[s]
            kind = rng.random()
            offset = rng.choice(initialized[s]) if rng.random() < 0.9 else rng.randrange(SIZE - 3)
            if kind < 0.4:
                held[s][2] = store(block, pointer, token, offset)
            elif kind < 0.91:
                held[s][2] = block.node(Op.LOAD_BITS_LE, (at(block, pointer, offset), token), (BYTE4, TOKEN), (4, 1))[1]
            elif kind < 0.94:
                block.node(Op.STACK_END, (owner, token))
                held[s] = fresh(block, s)
            elif kind < 0.97:
                held[s][0] = at(block, pointer, 4)
            else:
                other, part = rng.randrange(storages), rng.randrange(3)
                held[s][part], held[other][part] = held[other][part], held[s][part]
        values = tuple(value for triple in held for value in triple)
        if block.index and rng.random() < 0.3:
            for _pointer, owner, token in held:
                if rng.random() < 0.97:
                    block.node(Op.STACK_END, (owner, token))
            block.term = X.Terminator.return_(())
        else:
            condition = block.node(Op.INT_COMPARE, (Ref.parameter(0, 0), const(block, 3)), (BIT,), (int(X.IntCompare.ULT),))[0]
            targets = [rng.randrange(1, len(blocks)) for _ in range(2)]
            block.term = X.Terminator.conditional_branch(condition, targets[0], values, targets[1], values)

    graph = X.graph_fragment([X.Block(tuple(b.types), tuple(b.nodes), b.term) for b in blocks])
    function = X.function(graph, [BYTE4], [])
    module = X.object_with_refs(X.Kind.MODULE, [function])
    root = X.object_with_refs(X.Kind.PROGRAM_ROOT, [module])
    table = {item.cid: item for item in (BYTE4, BIT, PTR, OWNER, TOKEN, *constants, graph, function, module, root)}
    reached, pending = {}, [root.cid]
    while pending:
        cid = pending.pop()
        if cid not in reached:
            reached[cid] = table[cid]
            pending.extend(table[cid].references)
    constant_values = {item.cid: value for value, item in enumerate(constants)}
    return X.write_store(root.cid, list(reached.values())), blocks, constant_values


def invalid_use(blocks, constants, visits_per_block=3, path_limit=400):
    """The first invalid memory use on a walked path, or None."""
    pending, paths = [(0, [0], {}, [], set(), {})], 0
    while pending and paths < path_limit:
        index, incoming, env, cells, used, visits = pending.pop()
        if visits.get(index, 0) == visits_per_block:
            continue
        visits = {**visits, index: visits.get(index, 0) + 1}
        env, used = dict(env), set(used)
        cells = [[set(written), live] for written, live in cells]
        block = blocks[index]
        env.update((Ref.parameter(index, i), value) for i, value in enumerate(incoming))

        def consume(linear):
            if linear[1] in used:
                return False
            used.add(linear[1])
            return True

        for k, node in enumerate(block.nodes):
            values, out = [env[ref] for ref in node.operands], []
            if node.operation == Op.CONSTANT:
                out = [constants[node.entity.cid]]
            elif node.operation == Op.INT_COMPARE:
                out = [0]
            elif node.operation == Op.STACK_ALLOC:
                cells.append([set(), True])
                out = [("pointer", len(cells) - 1, 0, SIZE), ("owner", (index, k, len(used), len(cells)), len(cells) - 1),
                       ("token", (index, k, -len(used) - 1, len(cells)), len(cells) - 1)]
            elif node.operation == Op.ADDRESS_OFFSET:
                _, cell, offset, extent = values[0]
                if node.attributes[0] > extent:
                    return "address out of bounds"
                out = [("pointer", cell, offset + node.attributes[0], extent - node.attributes[0])]
            elif node.operation == Op.STACK_END:
                owner, token = values
                if owner[2] != token[2] or not cells[owner[2]][1]:
                    return "lifetime"
                if not (consume(owner) and consume(token)):
                    return "linear value used twice"
                cells[owner[2]][1] = False
            else:
                (_, cell, offset, extent), token = values[0], values[-1]
                if not cells[cell][1]:
                    return "use after lifetime"
                if token[2] != cell:
                    return "token of another storage"
                if extent < 4:
                    return "out of bounds"
                if not consume(token):
                    return "linear value used twice"
                span, continued = set(range(offset, offset + 4)), ("token", (index, k, len(used), len(cells)), cell)
                if node.operation == Op.STORE_BITS_LE:
                    cells[cell][0] |= span
                    out = [continued]
                elif span <= cells[cell][0]:
                    out = [0, continued]
                else:
                    return "uninitialized read"
            env.update((Ref.node_result(index, k, i), value) for i, value in enumerate(out))
        if not block.term.edges:
            paths += 1
            if any(value[1] not in used for value in env.values() if isinstance(value, tuple) and value[0] == "owner"):
                return "owner dropped"
        for target, arguments in block.term.edges:
            passed = [env[ref] for ref in arguments]
            linear = [value[1] for value in passed if value[0] != "pointer"]
            if len(set(linear)) != len(linear) or used.intersection(linear):
                return "linear value duplicated"
            pending.append((target, passed, env, cells, used, visits))
    return None


@unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "win32", "a pinned seed exists for Linux and Windows")
class VerifyExecutionTests(unittest.TestCase):
    def test_accepted_programs_make_no_invalid_use(self):
        import xax_native
        from xax_native import bootstrap_dir

        if xax_native.native_host() is not None:
            self.skipTest(f"UNAVAILABLE: {xax_native.native_host()}")
        seed = bootstrap_dir() / ("windows/xaxc-windows-x86_64.exe" if sys.platform == "win32" else "seed/xaxc-linux-x86_64")
        outcomes = {0: 0, 1: 0, 2: 0}
        with tempfile.TemporaryDirectory() as directory:
            store, record = Path(directory) / "store.xax", Path(directory) / "record.bin"
            for number in range(400):
                data, blocks, constants = program(random.Random(number))
                store.write_bytes(data)
                status = subprocess.run([str(seed), "verify", str(store), str(record)], capture_output=True, timeout=600).returncode
                with self.subTest(program=number):
                    self.assertIn(status, outcomes)
                    if status == 0:
                        self.assertIsNone(invalid_use(blocks, constants))
                outcomes[status] += 1
        self.assertGreater(outcomes[0], 40, outcomes)
        self.assertGreater(outcomes[1], 40, outcomes)


if __name__ == "__main__":
    unittest.main()
