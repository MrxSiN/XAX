
import random
import sys
from pathlib import Path

import pytest

import blake3 as blake3_module
import xax_native
from xax_compiler import Operation, bits_type, decode_native_target, tuple_type
from xax_graph_builder import GraphBuilder, program_store
from xax_native_blake3 import (
    build_blake3_compress_program,
    compile_blake3_compress_native,
    load_blake3_compress_program,
    native_blake3_compressor,
)


IV = (
    0x6A09E667,
    0xBB67AE85,
    0x3C6EF372,
    0xA54FF53A,
    0x510E527F,
    0x9B05688C,
    0x1F83D9AB,
    0x5BE0CD19,
)


def _args():
    cv = tuple((word ^ (index * 0x01010101)) & 0xFFFFFFFF for index, word in enumerate(IV))
    block = tuple((index * 0x9E3779B1 + 0x1234567) & 0xFFFFFFFF for index in range(16))
    counter = 0x123456789ABCDEF0
    return cv, block, counter, 63, 0x0B


sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_native_oracle import oracle_execute  # noqa: E402

B32 = bits_type(32)
SEED, COUNT = 20261216, 64


def words_program():
    """(reader, entry): ``entry`` takes compress's 28 parameters, calls the committed ``compress`` and returns its 16
    words as 16 ``bits<32>`` results, because an aggregate entry result is outside the native oracle's command line
    (bootstrap/oracle/README.md, slice 4). ``compress`` itself is unchanged."""
    program = load_blake3_compress_program()
    graph = GraphBuilder()
    block = graph.block(*(B32,) * 28)
    packed = block.op1(Operation.CALL_DIRECT, block.params, tuple_type((B32,) * 16), entity=program.function)
    block.ret(*(block.op1(Operation.AGGREGATE_GET, (packed,), B32, attributes=(k,)) for k in range(16)))
    entry = graph.function((B32,) * 28, (B32,) * 16)
    return program_store(entry, program.target, (*graph.objects.values(), *program.reader.objects())), entry


def corpus():
    """compress argument tuples: ``_args()``, then COUNT random states with every block length 0-64 and flag set."""
    rng = random.Random(SEED)
    cv, block, counter, block_len, flags = _args()
    cases = [(*cv, *block, counter & 0xFFFFFFFF, counter >> 32, block_len, flags)]
    for index in range(COUNT):
        words = [rng.getrandbits(32) for _ in range(26)]
        cases.append((*words, index % 65, rng.choice((0, 1, 2, 3, 8, 11, 16, 0x7F))))
    return cases


def test_committed_blake3_xax_store_matches_regenerated_graph_byte_for_byte():
    from xax_compiler import write_store
    from xax_native_blake3_store import STORE_BYTES

    generated = build_blake3_compress_program()
    regenerated = write_store(generated.reader.root_cid, generated.reader.objects())
    assert regenerated == STORE_BYTES
    loaded = load_blake3_compress_program()
    assert loaded.function.cid == generated.function.cid
    assert loaded.graph.cid == generated.graph.cid
    assert loaded.target.cid == generated.target.cid

def test_blake3_compress_is_an_ordinary_verified_xax_graph():
    program = build_blake3_compress_program()
    graph = program.reader.get(program.graph.cid)
    assert graph.cid == program.graph.cid

    # ADR-405 (4): the area's oracle (benchmarks/oracle_blake3_evidence.json) runs compress through words_program().
    reader, entry = words_program()
    for arguments in corpus():
        cv, block, (low, high, block_len, flags) = arguments[:8], arguments[8:24], arguments[24:]
        expected = blake3_module._compress_python(cv, block, low | high << 32, block_len, flags)
        assert oracle_execute(reader, entry.cid, arguments) == tuple(expected)


def test_blake3_graph_uses_xor_rotate_and_normal_native_compile_path():
    program = build_blake3_compress_program()
    image = compile_blake3_compress_native(program)
    assert image.target_cid == program.target.cid
    assert image.parameter_widths == (32,) * 28
    assert image.return_kinds == ("a64",)
    assert len(image.code) > 1000

    # Native semantic ranges prove that the ordinary compiler emitted machine
    # code for the graph nodes rather than substituting a handwritten hash leaf.
    assert len(image.semantic_ranges) > 700
    supported = decode_native_target(program.target).supported_operations
    assert Operation.BIT_XOR in supported
    assert Operation.ROTATE_RIGHT in supported


@pytest.mark.skipif(xax_native.native_host() is not None, reason=f"UNAVAILABLE: {xax_native.native_host()}")
def test_blake3_xax_graph_runs_natively_and_matches_python_leaf():
    native = native_blake3_compressor()
    cv, block, counter, block_len, flags = _args()
    expected = blake3_module._compress_python(cv, block, counter, block_len, flags)
    assert native.compress(cv, block, counter, block_len, flags) == expected


@pytest.mark.skipif(xax_native.native_host() is not None, reason=f"UNAVAILABLE: {xax_native.native_host()}")
def test_preallocated_leaf_buffers_carry_no_state_between_calls():
    """ADR-249: one argument and one result array per compressor; every call still returns its own exact words."""
    import random

    native = native_blake3_compressor()
    rng = random.Random(7)
    calls = [(tuple(rng.getrandbits(32) for _ in range(8)), tuple(rng.getrandbits(32) for _ in range(16)),
              rng.getrandbits(64), rng.randrange(65), rng.randrange(16)) for _ in range(64)]
    results = [native.compress(*call) for call in calls]
    assert results == [blake3_module._compress_python(*call) for call in calls]
    assert native.compress(*_args()) == blake3_module._compress_python(*_args())


def test_public_blake3_digest_matches_bootstrap_leaf_with_native_acceleration():
    payload = bytes(range(256)) * 20
    accelerated = blake3_module.blake3(payload).digest()

    native = blake3_module._NATIVE_COMPRESSOR
    attempted = blake3_module._NATIVE_ATTEMPTED
    try:
        blake3_module._NATIVE_COMPRESSOR = None
        blake3_module._NATIVE_ATTEMPTED = True
        bootstrap = blake3_module.blake3(payload).digest()
    finally:
        blake3_module._NATIVE_COMPRESSOR = native
        blake3_module._NATIVE_ATTEMPTED = attempted
    assert accelerated == bootstrap
