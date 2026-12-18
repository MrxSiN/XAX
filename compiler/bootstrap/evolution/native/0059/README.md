# Release 0059 ledgers

## Ledgers 0059-pe-subsystem: the Windows PE subsystem (ADR-486, issue #444)

| Batch | Store | Replaced |
|---|---|---|
| `0059-pe-subsystem.batch` | the driver | F391 `pe2` (the PE writer wrapper of ledger 0056-pe-icon) |
| `0059-pe-subsystem-x86-64.batch` | `xax_x86_64_general.xax` | F108 (the same function) |

Each batch adds two functions and replaces `pe2` with the wrapper (ADR-400's pattern), as ledger 0056-pe-icon did:

- `pe3()` runs `pe2`. On success it looks at every reference-free TARGET whose identity starts with
  `windows-pe-subsystem-v1`. None: `pe2`'s image is unchanged. One, with identity length 24 and last byte 2 or 3: the
  byte goes into the optional header's `Subsystem` field (image byte 156; the writer's image is one byte per word and
  `e_lfanew` is 64). More than one: `PE-SUBSYS-UNIQUE` with the count. Another byte or length: `PE-SUBSYS-VALUE` with
  the byte (0 when the length is not 24).
- `subrej(k, which, n)` writes the rejection as `icorej` does: code `XAX.WINDOWS.SUBSYSTEM`, the carrier's CID, the
  rule, the expected text and the number.

The batches were written by a scratch generator from each store's `pe2` and `icorej` views (not committed); the
stores are the source from now on.

**Evidence (EXECUTED, 2026-12-18, Windows 11, C1 = the 0058 Windows seed's build of the candidate request).** The
stores here are ledger 0056's `pe-icon.xax` (an executable whose `main` exits 42, with an icon) plus carriers as
module members:

- `pe-subsystem-gui.xax` (byte 2): `Subsystem` 2; runs and exits 42. `pe-subsystem-con.xax` (byte 3): `Subsystem` 3,
  byte-identical to `pe-icon.xax`'s image. `pe-subsystem-other.xax` (identity `windows-pe-subsystemX`, not a carrier):
  byte-identical to `pe-icon.xax`'s image.
- Rejections: `pe-subsystem-bad.xax` (byte 7) `PE-SUBSYS-VALUE` actual 7; `pe-subsystem-short.xax` (no byte) and
  `pe-subsystem-long.xax` (two bytes) `PE-SUBSYS-VALUE` actual 0; `pe-subsystem-two.xax` `PE-SUBSYS-UNIQUE` actual 2.
- Both batches apply and verify; C2 equals C1 (the driver holds no carrier).

## Ledgers 0059-service-subclass: a declared service may extend NotificationListenerService (ADR-487, issue #443)

| Batch | Store | Replaced |
|---|---|---|
| `0059-service-subclass-managed-rules.batch` | `xax_android_managed_rules.xax` | F17, the platform-problems function |
| `0059-service-subclass-android.batch` | `xax_android.xax` | F230, its instance |
| `0059-service-subclass.batch` | the driver | F960, its copy |

Each batch defines `same_super(super, expected)`: the store's text comparison (F18, F339, F643), or 1 when `super`
is `Landroid/service/notification/NotificationListenerService;` and `expected` is `Landroid/app/Service;`, both
compared word for word (length, then one byte per word) against constants. The platform-problems function's one
superclass comparison (`N4738`) calls it instead; nothing else changes. The template's component batch
(`components/xax_android_managed_rules/xax_android.batch`) now names the new root; its instance's 27 functions are in
`xax_android.xax`.

**Evidence (EXECUTED, 2026-12-18).** All three batches apply and verify. On WSL 2,
`tests/test_xax_selfhost_android_managed_rules.py` passes (the native program and the reference agree on 17 cases,
two new): a listener declared as a service builds (34,068 bytes); declared as a receiver it is rejected.

## Ledgers 0059-listener-permission: a notification listener service declares its bind permission (ADR-488, issue #443)

| Batch | Store | Replaced |
|---|---|---|
| `0059-listener-permission-resources.batch` | `xax_android_resources.xax` | F0 (`ar_manifest`, the mode-0 writer) and F6 (the frontend) |
| `0059-listener-permission-android.batch` | `xax_android.xax` | F94 and F379, their instances |
| `0059-listener-permission-writer.batch` | the driver | F1084, its copy of the writer |
| `0059-listener-permission.batch` | the driver | its copy of the frontend (F522 after the previous batch) |

The template's two functions are what the resources program's builder (frozen at `7cf040a5`, which still regenerates
the committed store byte for byte) writes with three changes: `permission` (`0x01010006`, used only) joins the
resource-map candidates after `name`; three constant texts (`permission`, the permission and the listener action) are
appended after the others, so no existing text address moves; and a service's action loop compares each action with the
listener action and, on a match, adds the attribute to the service element (the element writer sorts attributes).
The frontend then takes back ledger `0056-wp1-input-at-android-resources`'s input reader (`ia`). The writer is
`e0fbd43a…`, the same CID the builder writes.

The instance is the template after its component batch (now naming the new root and handles), and `xax_android.xax`
holds its functions. The driver's copies are the template's in the driver's form (workspace bound 2^30, `bit.or` in
place of `int.truncate`), with the driver's two extra calls in the writer and its own input read at the end of the
frontend; the same procedure applied to the old template functions gives the driver's current functions exactly. The
driver's two functions are two transactions because one `xaxc edit` batch replacing both crashed the edit engine
(reported separately).

**Evidence (2026-12-19).** EXECUTED on Windows 11: the four batches apply and verify; the component instance holds.
NOT RUN locally: `tests/test_xax_selfhost_android_resources.py` (the native writer against the reference, with a new
listener case) needs Linux x86-64, and WSL 2 did not start on this host; it runs in CI's full suite.

## Ledgers 0059-wndproc: a Win64 callback that receives Windows' authority (ADR-489, issue #446)

| Batch | Store | Replaced |
|---|---|---|
| `0059-wndproc-entry.batch` | the driver | F941 `entry_abi` (the x86-64 backend's entry classifier) |
| `0059-wndproc.batch` | the driver | F235 (after the previous batch), the facts engine's `function.address` rule |
| `0059-wndproc-x86-64.batch` | `xax_x86_64_general.xax` | F19 `entry_abi`, the same function |
| `0059-wndproc-typing.batch` | `xax_op_typing.xax` | F32, the same rule (node ids 289 below the driver's) |

**Classifier.** When the identity after `code-entry:` is not `win64-c`, two new blocks test for 14 bytes that are
`win64-c` followed by `-effect` and return the Win64 class (3), so the entry gets no adapter and other ABI profiles
reject it as `WIN64-ENTRY-TARGET`, as for `win64-c`.

**Rule.** The block that builds the list of known ABIs also tests the identity for `win64-c-effect` and adds it to the
list. A new loop before the parameters' proof check counts the leading parameters that are non-memory effects and
equal the result at the same index; it is the browser entry's per-index test (`wasm32-browser-event`) and stops at the
first index that fails it. It runs only for `win64-c-effect`, and the proof checks over parameters and results then
start after that run, so any effect or resource later in either list, a memory effect, or an effect that is not
returned in place rejects as `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY`. The rejection text is unchanged.

**Fixtures.** `wndproc-static.xax` makes a hidden `STATIC` window, installs an XAX procedure with
`SetWindowLongPtrA(GWLP_WNDPROC)`, sends it `WM_USER + 1` with 20 and 22, and destroys the window. The procedure calls
`DefWindowProcA` with the window effect for every message and answers `WM_USER + 1` with `wparam + lparam`; the exit
code is that reply plus `DestroyWindow`'s TRUE. `wndproc-effect-{ok,memory,late,dropped}.xax` take the address of a
`(window, b64) -> (window, b64)` entry, of the same with a memory effect, of `(b64, window) -> (b64, window)`, and of
`(window, b64) -> (b64)`.

**Evidence (2026-12-19).** EXECUTED on Windows 11: the four batches apply and verify, and every component instance
holds. C1 built from the changed driver builds itself again byte for byte (C1 = C2 = `6c569cfc…`). C1 builds
`wndproc-static.xax` (through `request.sh` and `resolve`), and the program exits 43. The seed rejects all four
`wndproc-effect` stores; C1 accepts `ok` and rejects the other three with `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY`.
`tests/test_xax_pe.py` builds the same program with the reference and runs it (exit 43), and checks the same four
interfaces.
