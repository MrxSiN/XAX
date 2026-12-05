# Native MCP programs (XAX-MCP)

The deployed MCP server `MrxSiN/XAX-MCP` is not a Python server. It is one XAX program, `xax-mcp-native`, built
from a verified canonical store into a PE32+ executable. `xax-mcp-sandbox` and `xax-mcp-seed` have the same shape.
None of them runs Python on its request path.

## Where the programs are

XAX-MCP owns its programs (ecosystem rules in `AGENTS.md`: XAX-MCP owns MCP transport, tool schemas, sandbox and
permissions). It evolves them by native transactions in its own repository: the server source is
`native/xax-mcp-native-gen4.xax` since 2026-11-15, and XAX-MCP's `docs/NATIVE.md` names the current stores and
their roots. Until 2026-11-29 this directory kept copies of the gen0 stores and the v1 tool schemas; they had gone
stale and were removed, so the tests read XAX-MCP's own files.

This directory keeps:

| file | role |
|---|---|
| `programs/construction_request.json` | the `xax-construct-v1` carrier of the gen0 server (transport; the native `construct` decoder's fixture, `../construct/README.md`) |
| `programs/sandbox_request.json` | the carrier of the gen0 executor (the same) |
| `chain.py` | writes the `XAXEDIT1` record the chain test sends (port pending: the server accepts only `XAXEDIT1`, not a native batch) |
| `bench.py` | protocol measurements (port pending) |
| `fingerprint.py` | recomputes the toolchain fingerprint (port pending) |
| `tests/test_native_stdio.py` | the Windows STDIO suite over XAX-MCP's committed PE32+ |

The five Python carrier emitters (`server.py`, `sandbox.py`, `seed.py`, `dsl.py`, `schemas.py`) were retired
earlier; they are in git history at `7fb1741`.

## Run the tests

The suite is an external Windows test client; the server under test is XAX-MCP's committed executable, and the
expected tool schemas are XAX-MCP's `schemas/tools-v2.json`.

```powershell
$env:XAX_MCP_HOME = "D:\GitHub\XAX-MCP"        # XAX-MCP's stores, schemas and executables
python -m pytest -q compiler/integration/mcp/tests
```

Optional gates, each of which skips rather than passing silently when unset:

| variable | enables |
|---|---|
| `XAX_MCP_TEST_COMPILER` | native `xaxc`: deterministic rebuild of XAX-MCP's server snapshot, and the chain test |
| `XAX_NATIVE_SRC` | the pinned `compiler/src`, for the `XAXEDIT1` record in the chain test |
| `XAX_MCP_NATIVE_EXE` | a server executable other than `XAX_MCP_HOME/native/xax-mcp-native.exe` |

EXECUTED 2026-11-29 (Windows 11, XAX-MCP `abc12e4`, the pinned Windows seed as `XAX_MCP_TEST_COMPILER`): 43 passed,
2 skipped (no mcp 2.x SDK client; XAX-MCP no longer commits the seed PE).

The pin's compiler tree is checked with `fingerprint.py`:

```powershell
python -B compiler/integration/mcp/fingerprint.py D:\GitHub\XAX
```

## What is still Python

`chain.py`, `bench.py`, `fingerprint.py` and the test client remain Python while they are ported to XAX programs;
they are build/test tooling, never part of a deployed artifact. `chain.py` goes once the server's
`xax_transaction` accepts a native batch (`R <root>`, `F0`, `const N0 41` makes the same store as its record, byte
for byte); that is a transaction on XAX-MCP's server store.
