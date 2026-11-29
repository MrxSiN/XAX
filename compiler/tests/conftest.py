"""Suite scheduling (ADR-433): one xdist group for the tests that parse the driver-sized stores in Python, and no
class-level state kept after its class has run.

A test file in ``DRIVER_SIZED`` reads a 30-74 MB store (the general driver, its request, ``xax_android.xax``,
``bbc.xax``) into the Python reference's ``StoreReader``; a worker then holds several GB. With ``-n N`` the default
``load`` distribution becomes ``loadgroup``, so those files run on one worker, one after another, and the others
spread over the rest. ``setUpClass`` results (readers, corpora, images) stay referenced by their class object for the
whole session; they are dropped once the class's last test has run, and the reference compiler's parse caches once a
file's last test has run.
"""

from __future__ import annotations

import gc
import sys
from pathlib import Path

import pytest

DRIVER_SIZED = frozenset({
    "test_bbc_windows_host_port.py",
    "test_libxposed_lifecycle.py",
    "test_python_free_seed.py",
    "test_request_tool.py",
    "test_rotate_tool.py",
    "test_store_regeneration.py",
    "test_windows_generator.py",
    "test_xax_selfhost_compiler_fixed_point.py",
    "test_xax_selfhost_evolution.py",
})


def driver_sized(path: Path) -> bool:
    return path.name in DRIVER_SIZED or path.name.startswith("test_xax_selfhost_android")


def pytest_configure(config):
    if getattr(config.option, "dist", None) == "load":
        config.option.dist = "loadgroup"


GROUP = "driver-sized"


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    # LoadGroupScheduling groups by the `@<group>` suffix of a node id, which xdist's worker adds by assigning
    # `item._nodeid`. Since pytest 9 a node id is read from `item._id` (a NodeId), so that assignment does nothing and
    # no test is grouped, even with --dist loadgroup (2026-11-29, pytest 9.2.0 and pytest-xdist 3.8.0: the
    # driver-sized files ran on three of four workers). The worker adds the suffix here instead.
    if not hasattr(config, "workerinput"):
        return
    for item in items:
        if driver_sized(item.path):
            item.add_marker(pytest.mark.xdist_group(GROUP))
            if "@" not in item.nodeid:
                suffixed = f"{item.nodeid}@{GROUP}"
                if hasattr(item, "_id"):
                    from _pytest.nodeid import NodeId  # pytest 9's private node id; there is no public setter
                    item._id = NodeId.parse(suffixed)
                else:
                    item._nodeid = suffixed


_CLASS_STATE: dict[type, frozenset[str]] = {}


def pytest_runtest_setup(item):
    if item.cls is not None:
        _CLASS_STATE.setdefault(item.cls, frozenset(vars(item.cls)))


# The reference compiler's parse caches: pure functions of a graph's CID (``_parse_graph``), kept for the worker's
# whole life otherwise. A Python verify of xax_x86_64_general.xax leaves 839 MB held, 367 MB once these are cleared
# (2026-11-29). Other module state there (the XAX verdict sets) is left alone: it decides which checks run.
PARSE_CACHES = ("_PARSED_GRAPHS", "_MEMBER_GRAPHS")


def drop_parse_caches() -> None:
    compiler = sys.modules.get("xax_compiler")
    for name in PARSE_CACHES if compiler is not None else ():
        getattr(compiler, name).clear()


@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown(item, nextitem):
    cls, dropped = item.cls, False
    if cls is not None and (nextitem is None or nextitem.cls is not cls):
        for name in set(vars(cls)) - _CLASS_STATE.pop(cls, frozenset(vars(cls))):
            delattr(cls, name)
        dropped = True
    # a test file may build on its own earlier tests' caches, but under xdist never on another file's
    if nextitem is None or nextitem.path != item.path:
        drop_parse_caches()
        dropped = True
    if dropped:
        gc.collect()
