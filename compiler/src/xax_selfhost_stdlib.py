"""Standard semantic library instances, made by the production compiler (issue #336, ADR-464; families ADR-130).

A family is a committed template store in ``compiler/stdlib/``: one instance, its package as the root.  Another
instance is a native workspace transaction on the template (``xaxc edit``, docs/09 §16): ``const`` edits where the
parameter is a constant, then ``replace`` of the instance's heap-view type, which rebuilds every function that names
it.  The function graphs come from the store and the transaction; Python writes the batch's numbers and runs the
pinned seed (the Windows seed on Windows).  The package object, whose identity text names the parameters, is
``xax_build.package`` over the rebuilt module and build entries.

Families:

* ``xax.text`` (``text_package(extent)``), over a byte view of ``extent``: ``find_digits``, ``parse_u64``,
  ``format_u64``, ``skip_spaces``.
* ``xax.collections.hashset_u64`` (``hashset_package(capacity)``): ``insert`` and ``contains`` over a caller-provided
  zeroed table of ``capacity + 1`` words, ``capacity`` a power of two.
* ``xax.sandbox.seccomp`` (``sandbox_package(allow)``, #355, ADR-465): ``enter`` writes a seccomp filter into a
  caller-provided view of ``SANDBOX_EXTENT`` bytes and installs it on the calling thread (``prctl`` no-new-privileges,
  then ``seccomp``).  A system call outside ``allow`` then fails with ``EPERM``; a call from another architecture ends
  the process.  ``exit_group`` is always allowed.  Linux x86-64 only.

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
    name: str
    parameter: str
    template: int                                       # the template store's parameter
    extent: callable                                    # parameter -> the heap view's extent
    constants: dict[str, tuple[tuple[int, callable], ...]]  # export -> (node, parameter -> value) in its view


_TEXT = _Family("xax.text", "extent", 64, lambda extent: extent, {})
_HASHSET = _Family("xax.collections.hashset_u64", "capacity", 8, lambda capacity: (capacity + 1) * 8, {
    "contains": ((3, lambda c: 8 * c), (10, lambda c: c - 1), (17, lambda c: c), (31, lambda c: c - 1)),
    "insert": ((3, lambda c: 8 * c), (8, lambda c: 8 * c), (15, lambda c: c - 1), (22, lambda c: c), (38, lambda c: c - 1)),
})


SANDBOX_SLOTS = 64
SANDBOX_EXTENT = 16 + 8 * (6 + SANDBOX_SLOTS)  # sock_fprog, then the filter: 4 checks, the slots, deny, allow
EXIT_GROUP = 231


def _slot(allow: tuple[int, ...], slot: int) -> int:
    """Filter instruction ``4 + slot``: ``jeq #nr`` jumping to the final allow; unused slots repeat ``exit_group``."""
    number = allow[slot] if slot < len(allow) else EXIT_GROUP
    return 0x15 | (SANDBOX_SLOTS - slot) << 16 | number << 32


_SANDBOX = _Family("xax.sandbox.seccomp", "allow", (1, EXIT_GROUP), lambda allow: SANDBOX_EXTENT, {
    "enter": tuple((21 + 3 * slot, lambda allow, slot=slot: _slot(allow, slot)) for slot in range(SANDBOX_SLOTS)),
})


def _edit(directory: Path, store: bytes, batch: str) -> bytes:
    (directory / "in.xax").write_bytes(store)
    (directory / "batch").write_text(batch, encoding="ascii", newline="\n")
    done = subprocess.run([str(SEED), "edit", str(directory / "in.xax"), str(directory / "batch"), str(directory / "out.xax")], capture_output=True)
    if done.returncode != 0:
        raise RuntimeError(f"xaxc edit rejected the instance batch (exit {done.returncode})")
    return (directory / "out.xax").read_bytes()


def _entries(reader: StoreReader) -> dict[str, SemanticObject]:
    objects = {item.cid: item for item in reader.objects()}
    view = decode_package(objects[reader.root_cid], objects.__getitem__)
    return {name.decode(): objects[cid] for name, cid in view.build_entries}


def _instance(family: _Family, value: int) -> Library:
    store = (STDLIB / f"{family.name}.xax").read_bytes()
    if value != family.template:
        with tempfile.TemporaryDirectory(prefix="xax-stdlib-") as directory:
            directory = Path(directory)
            for export, sites in family.constants.items():
                reader = StoreReader(store)
                handles = sorted(item.cid for item in reader.objects() if item.kind == Kind.FUNCTION)
                lines = [f"R {reader.root_cid.hex()}", f"F{handles.index(_entries(reader)[export].cid)}"]
                store = _edit(directory, store, "\n".join(lines + [f"const N{node} {rule(value)}" for node, rule in sites]) + "\n")
            old, new = heap_view_type(family.extent(family.template)), heap_view_type(family.extent(value))
            if old.cid != new.cid:
                root = StoreReader(store).root_cid.hex()
                store = _edit(directory, store, f"R {root}\nF0\ndefine @view\nobject 4 0x{new.body.hex()}\nend\nreplace {old.cid.hex()} @view\n")
    reader = StoreReader(store)
    functions = _entries(reader)
    module = next(item for item in reader.objects() if item.kind == Kind.MODULE)
    identity = f"{family.name}/1/{family.parameter}={','.join(map(str, value)) if isinstance(value, tuple) else value}"
    package_object = package(identity.encode(), (module,), build_entries=tuple((name.encode(), item) for name, item in functions.items()))
    objects = tuple(item for item in reader.objects() if item.kind != Kind.PACKAGE)
    return Library(family.name, 1, {family.parameter: value}, package_object, functions, (*objects, package_object))


def text_package(extent: int) -> Library:
    if not 0 < extent < 1 << 32:
        raise ValueError("text views are addressed by bits<32> offsets")
    return _instance(_TEXT, extent)


def hashset_package(capacity: int) -> Library:
    if capacity < 2 or capacity & (capacity - 1) or (capacity + 1) * 8 >= 1 << 32:
        raise ValueError("capacity must be a power of two with a bits<32>-addressable table")
    return _instance(_HASHSET, capacity)


def sandbox_package(allow) -> Library:
    """The sandbox instance that allows exactly the system calls ``allow`` (and ``exit_group``)."""
    allow = tuple(sorted({*allow, EXIT_GROUP}))
    if len(allow) > SANDBOX_SLOTS or not all(0 <= number < 1 << 32 for number in allow):
        raise ValueError(f"at most {SANDBOX_SLOTS} system call numbers, each a bits<32>")
    return _instance(_SANDBOX, allow)


def hashset_table_extent(capacity: int) -> int:
    return (capacity + 1) * 8
