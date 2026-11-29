"""Suite memory (ADR-433): no class-level state kept after its class has run, and no parse cache kept after its file.

``setUpClass`` results (readers, corpora, images) stay referenced by their class object for the whole session; they
are dropped once the class's last test has run, and the reference compiler's parse caches once a file's last test has
run.

There is no xdist group any more. One for the driver-sized files (#253) never took effect: xdist marks a group by
assigning ``item._nodeid``, which pytest 9 no longer reads. Made to work (2026-11-29, pytest 9.2.0, pytest-xdist 3.8.0,
``-n 4`` in 30 GB), it ran those 352 tests on one worker for 4,139 s while the others finished in 3,342-3,705 s, and
the suite's peak stayed at 29.5 GB (29.7 GB without it): the peak comes from single tests (``test_native_large_image``
12.9 GB, ``test_every_committed_store`` 7.4 GB, the fixed-point builds 7.3 GB), not from several workers reading the
same stores.
"""

from __future__ import annotations

import gc
import sys

import pytest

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
