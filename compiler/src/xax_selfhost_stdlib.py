"""Standard semantic library instances, made by the production compiler (issue #336, ADR-464; families ADR-130).

A family is a committed template store in ``compiler/stdlib/``: one instance, its package as the root.  Another
instance is a native workspace transaction on the template (``xaxc edit``, docs/09 §16): ``const`` edits where the
parameter is a constant, then ``replace`` of the instance's heap-view type, which rebuilds every function that names
it.  The function graphs come from the store and the transaction; Python writes the batch's numbers and runs the
pinned seed (the Windows seed on Windows).  The package object, whose identity text names the parameters, is
``xax_build.package`` over the rebuilt module and build entries.

Families:

* ``xax.text`` (``text_package(extent)``), over byte views of ``extent``: ``find_digits``, ``parse_u64``,
  ``format_u64``, ``skip_spaces``, and (#447, ADR-490) ``utf8_to_utf16`` and ``utf16_to_utf8`` between two views.
* ``xax.collections.hashset_u64`` (``hashset_package(capacity)``): ``insert`` and ``contains`` over a caller-provided
  zeroed table of ``capacity + 1`` words, ``capacity`` a power of two.
* ``xax.sandbox.seccomp`` (``sandbox_package(allow)``, #355, ADR-465): ``enter`` writes a seccomp filter into a
  caller-provided view of ``SANDBOX_EXTENT`` bytes and installs it on the calling thread (``prctl`` no-new-privileges,
  then ``seccomp``).  A system call outside ``allow`` then fails with ``EPERM``; a call from another architecture ends
  the process.  ``exit_group`` is always allowed.  Linux x86-64 only.

* ``xax.algorithms.topk_u64`` (``topk_package(k, extent, objective)``, #337, ADR-466): one contract, two
  implementations (``insertion`` and ``heap``), each a template store; the build parameters choose one.

There is no runtime: every function's memory is an explicit borrowed heap-view triple and nothing allocates.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from xax_build import decode_package, package
from xax_compiler import Kind, Permission, SemanticObject, StoreReader, bits_type, heap_view_type, memory_effect_type, pointer_type
from xax_selfhost_seed import BOOTSTRAP, SEED_PATH, WINDOWS

STDLIB = Path(__file__).resolve().parents[1] / "stdlib"
SEED = BOOTSTRAP / "windows" / "xaxc-windows-x86_64.exe" if WINDOWS else SEED_PATH
MEM = memory_effect_type()
BYTES = pointer_type(bits_type(8), Permission.READ_WRITE, 1, space=2)
WORDS = pointer_type(bits_type(64), Permission.READ_WRITE, 8, space=2)


@dataclass(frozen=True)
class Library:
    """One package instance: the canonical package object plus its exports."""

    name: str
    version: int
    parameters: dict
    package: SemanticObject
    functions: dict[str, SemanticObject]
    objects: tuple[SemanticObject, ...]

    def __getitem__(self, name: str) -> SemanticObject:
        return self.functions[name]

    def manifest(self) -> dict:
        return {
            "package": self.name,
            "version": self.version,
            "parameters": self.parameters,
            "package_cid": self.package.cid.hex(),
            "functions": {name: function.cid.hex() for name, function in sorted(self.functions.items())},
        }


@dataclass(frozen=True)
class _Family:
    name: str                                           # also the template store's file name
    parameters: tuple[str, ...]
    template: tuple                                     # the template store's parameter values
    extents: callable                                   # values -> the extents of its heap-view types, in a fixed order
    constants: dict[str, tuple[tuple[int, callable], ...]]  # export -> (node, values -> value) in its view


_TEXT = _Family("xax.text", ("extent",), (64,), lambda v: (v[0],), {})
_HASHSET = _Family("xax.collections.hashset_u64", ("capacity",), (8,), lambda v: ((v[0] + 1) * 8,), {
    "contains": ((3, lambda v: 8 * v[0]), (10, lambda v: v[0] - 1), (17, lambda v: v[0]), (31, lambda v: v[0] - 1)),
    "insert": ((3, lambda v: 8 * v[0]), (8, lambda v: 8 * v[0]), (15, lambda v: v[0] - 1), (22, lambda v: v[0]), (38, lambda v: v[0] - 1)),
})
SANDBOX_SLOTS = 64
SANDBOX_EXTENT = 16 + 8 * (6 + SANDBOX_SLOTS)  # sock_fprog, then the filter: 4 checks, the slots, deny, allow
EXIT_GROUP = 231


def _slot(allow: tuple[int, ...], slot: int) -> int:
    """Filter instruction ``4 + slot``: ``jeq #nr`` jumping to the final allow; unused slots repeat ``exit_group``."""
    number = allow[slot] if slot < len(allow) else EXIT_GROUP
    return 0x15 | (SANDBOX_SLOTS - slot) << 16 | number << 32


_SANDBOX = _Family("xax.sandbox.seccomp", ("allow",), ((1, EXIT_GROUP),), lambda v: (SANDBOX_EXTENT,), {
    "enter": tuple((21 + 3 * slot, lambda v, slot=slot: _slot(v[0], slot)) for slot in range(SANDBOX_SLOTS)),
})


def _topk(implementation: str) -> _Family:
    """#337: two implementations of one contract; node 0 is ``k`` and node 1 the input's word capacity."""
    return _Family(f"xax.algorithms.topk_u64.{implementation}", ("k", "extent"), (5, 4104), lambda v: (v[1], 8 * v[0]),
                   {"topk": ((0, lambda v: v[0]), (1, lambda v: v[1] // 8))})


_TOPK = {name: _topk(name) for name in ("insertion", "heap")}
_CHECKED = _Family("xax.int.checked", (), (), lambda v: (), {})
RANDOM_MAX = 256  # getrandom(2) fills a request of at most 256 bytes completely once the pool is ready
_RANDOM = _Family("xax.platform.random", ("extent",), (32,), lambda v: (v[0],), {
    "fill": ((0, lambda v: v[0]),), "zeroize": ((1, lambda v: v[0]),),
})


def _edit(directory: Path, store: bytes, batch: str) -> bytes:
    (directory / "in.xax").write_bytes(store)
    (directory / "batch").write_text(batch, encoding="ascii", newline="\n")
    done = subprocess.run([str(SEED), "edit", str(directory / "in.xax"), str(directory / "batch"), str(directory / "out.xax")], capture_output=True)
    if done.returncode != 0:
        raise RuntimeError(f"xaxc edit rejected the instance batch (exit {done.returncode}): {done.stdout[-400:]!r} {done.stderr[-400:]!r}")
    return (directory / "out.xax").read_bytes()


def _entries(reader: StoreReader) -> dict[str, SemanticObject]:
    objects = {item.cid: item for item in reader.objects()}
    view = decode_package(objects[reader.root_cid], objects.__getitem__)
    return {name.decode(): objects[cid] for name, cid in view.build_entries}


def _replace_types(directory: Path, store: bytes, old: tuple[int, ...], new: tuple[int, ...]) -> bytes:
    """Give every heap-view type its instance extent.  Two types may swap extents, so each goes through a temporary
    extent no instance uses (``2^32 - 8(i + 1)``; instances stay below ``2^31``) first."""
    changed = [(heap_view_type(a), heap_view_type(b)) for a, b in zip(old, new) if a != b]
    for step in (0, 1):
        for index, (before, after) in enumerate(changed):
            source, target = (before, heap_view_type((1 << 32) - 8 * (index + 1))) if step == 0 else (heap_view_type((1 << 32) - 8 * (index + 1)), after)
            root = StoreReader(store).root_cid.hex()
            store = _edit(directory, store, f"R {root}\nF0\ndefine @view\nobject 4 0x{target.body.hex()}\nend\nreplace {source.cid.hex()} @view\n")
        if len(changed) < 2:
            break
    return store


def _instance(family: _Family, values: tuple) -> Library:
    store = (STDLIB / f"{family.name}.xax").read_bytes()
    if values != family.template:
        with tempfile.TemporaryDirectory(prefix="xax-stdlib-") as directory:
            directory = Path(directory)
            for export, sites in family.constants.items():
                reader = StoreReader(store)
                handles = sorted(item.cid for item in reader.objects() if item.kind == Kind.FUNCTION)
                lines = [f"R {reader.root_cid.hex()}", f"F{handles.index(_entries(reader)[export].cid)}"]
                store = _edit(directory, store, "\n".join(lines + [f"const N{node} {rule(values)}" for node, rule in sites]) + "\n")
            old, new = family.extents(family.template), family.extents(values)
            if len([1 for a, b in zip(old, new) if a != b]) == 1:
                (before, after), = [(a, b) for a, b in zip(old, new) if a != b]
                root = StoreReader(store).root_cid.hex()
                view = heap_view_type(after)
                store = _edit(directory, store, f"R {root}\nF0\ndefine @view\nobject 4 0x{view.body.hex()}\nend\nreplace {heap_view_type(before).cid.hex()} @view\n")
            elif old != new:
                store = _replace_types(directory, store, old, new)
    reader = StoreReader(store)
    functions = _entries(reader)
    module = next(item for item in reader.objects() if item.kind == Kind.MODULE)
    text = ",".join(f"{name}={','.join(map(str, value)) if isinstance(value, tuple) else value}" for name, value in zip(family.parameters, values))
    package_object = package(f"{family.name}/1/{text}".encode(), (module,), build_entries=tuple((name.encode(), item) for name, item in functions.items()))
    objects = tuple(item for item in reader.objects() if item.kind != Kind.PACKAGE)
    return Library(family.name, 1, dict(zip(family.parameters, values)), package_object, functions, (*objects, package_object))


def text_package(extent: int) -> Library:
    if not 0 < extent < 1 << 32:
        raise ValueError("text views are addressed by bits<32> offsets")
    return _instance(_TEXT, (extent,))


def hashset_package(capacity: int) -> Library:
    if capacity < 2 or capacity & (capacity - 1) or (capacity + 1) * 8 >= 1 << 32:
        raise ValueError("capacity must be a power of two with a bits<32>-addressable table")
    return _instance(_HASHSET, (capacity,))


def sandbox_package(allow) -> Library:
    """The sandbox instance that allows exactly the system calls ``allow`` (and ``exit_group``)."""
    allow = tuple(sorted({*allow, EXIT_GROUP}))
    if len(allow) > SANDBOX_SLOTS or not all(0 <= number < 1 << 32 for number in allow):
        raise ValueError(f"at most {SANDBOX_SLOTS} system call numbers, each a bits<32>")
    return _instance(_SANDBOX, (allow,))


def topk_package(k: int, extent: int, objective: str = "time") -> Library:
    """#337 (ADR-466): ``topk(n, input, out) -> m``, the ``m = min(n, k)`` largest words of ``input[0..n)`` in descending
    unsigned order in ``out[0..m)``; ``input`` is a read-only view of ``extent`` bytes, ``out`` a view of ``k`` words.
    The implementation is chosen here, from the objective: ``"time"`` (the binary heap: on Linux x86-64 it was never
    measurably slower than insertion at any measured ``k``, and far faster on inputs that make insertion quadratic) or
    ``"size"`` (insertion, a quarter of the code).  ``k`` decides only admissibility.  Nothing is chosen at run time."""
    if k < 1:
        raise ValueError("TOPK-K: k must be at least 1")
    if extent % 8 or not 0 <= extent < 1 << 31 or 8 * k >= 1 << 31:
        raise ValueError("TOPK-EXTENT: the input extent is a multiple of 8, and both views are below 2^31 bytes")
    if objective not in ("time", "size"):
        raise ValueError(f"TOPK-OBJECTIVE: no implementation is chosen for objective {objective!r}")
    implementation = "insertion" if objective == "size" else "heap"
    return _instance(_TOPK[implementation], (k, extent))


def checked_package() -> Library:
    """#349: overflow-checked and saturating 64-bit arithmetic.  ``add_overflows_u64``, ``sub_overflows_u64``,
    ``mul_overflows_u64``, ``add_overflows_s64`` and ``sub_overflows_s64`` return 1 when the exact result of ``(a, b)``
    does not fit, else 0; the wrapped result is ``add.wrap``, ``sub.wrap`` or ``mul.wrap``.  (One result each: the
    general x86-64 backend returns one machine value.)
    ``add_sat_u64``, ``sub_sat_u64``, ``add_sat_s64`` and ``sub_sat_s64`` return the exact result clamped to the range."""
    return _instance(_CHECKED, ())


def random_package(extent: int) -> Library:
    """#351: ``fill(p, v, m, proc) -> (n, p, v, m, proc)`` writes the whole view from the kernel's CSPRNG
    (``getrandom``, Linux) and returns the byte count, which equals ``extent`` unless the call failed (a negative
    errno); ``zeroize(p, v, m) -> (p, v, m)`` writes 0 to every byte, and its stores reach the returned memory."""
    if not 0 < extent <= RANDOM_MAX:
        raise ValueError(f"RANDOM-EXTENT: 1 to {RANDOM_MAX} bytes per fill")
    return _instance(_RANDOM, (extent,))


def hashset_table_extent(capacity: int) -> int:
    return (capacity + 1) * 8
