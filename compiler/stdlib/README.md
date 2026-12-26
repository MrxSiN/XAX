# Standard library stores

Each `.xax` store here is a library family or a program that exercises one. Families and their instances are
[ADR-464](../../XAX_DECISIONS.md#adr-464--library-instances-are-native-workspace-transactions-on-template-stores-issue-336-release-0055-2026-12-11) (spec section 21.10). This file records the stores made by a committed batch.

## `xax.crypto.ct`

Constant-time primitives over bytes ([ADR-505](../../XAX_DECISIONS.md#adr-505--secrets-a-constant-time-library-now-the-secret-qualifier-and-its-rules-are-designed-not-implemented-issue-351-release-0060-2026-12-23)). Guarantee: platform library, by construction,
for the builds checked below. It is not a verifier property: nothing stops a caller from branching on a secret.

| Export | Parameters | Result |
|---|---|---|
| `equal` | `n`, view `a`, view `b` | 1 when the first `n` bytes are equal, else 0; then both triples |
| `select` | `c`, `x`, `y` | `x` when bit 0 of `c` is 1, else `y` |
| `cmov` | `c`, `n`, destination view, source view | copies `n` bytes when bit 0 of `c` is 1; both triples |
| `cswap` | `c`, `n`, view `a`, view `b` | swaps `n` bytes when bit 0 of `c` is 1; both triples |

`n` is public and at most the view extent (64); a larger `n` traps. `c` and the view contents may be secret. Another
extent is one batch that replaces the view type (ADR-464).

### Stores and batches

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.crypto.ct.harness.xax` | `xax.crypto.ct.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `a7565eda…`; verify accepts |
| `xax.crypto.ct.xax` | the harness's four functions, packaged by `xax_build.package` (the ADR-465 step) | harness `a7565eda…` | root `c43dfb41…`; verify accepts |
| (not committed) | `xax.crypto.ct.aarch64.batch` on the harness | `a7565eda…` | root `831c374b…`; the AArch64 harness |
| (not committed) | `xax.crypto.ct.mutant.batch` on the harness | `a7565eda…` | root `74c279e7…`; `equal` returns at the first difference |

The harness reads 131 bytes from standard input (`n`, `c` for select and cmov, `c2` for cswap, `a[64]`, `b[64]`) and
writes 194 bytes: `equal(n, a, b)`, `select(c, a[0], b[0])`, `a` after `cmov(c, n, a, b)`, then `a` and `b` after
`cswap(c2, n, a, b)`. `tests/test_xax_crypto_ct.py` compares the output with that model and runs the trace checks.

### Build and check

Run from `compiler` with `S=bootstrap/seed/xaxc-linux-x86_64`; `in` is one 131-byte input.

```sh
$S resolve stdlib/xax.crypto.ct.harness.xax ct.snap && $S build ct.snap ct.bin ct.prov && chmod +x ct.bin
valgrind --tool=lackey --trace-mem=yes --log-file=trace ./ct.bin < in > /dev/null
grep -E '^(I| [LSM])' trace | sha256sum
llvm-objdump -d --no-show-raw-insn ct.bin | grep -B1 -wE 'j(a|ae|b|be|e|ne)' | grep -wE 'cmpq|testq'
llvm-objdump -d --no-show-raw-insn ct.bin | grep -oE '\(%[a-z0-9]+(,%[a-z0-9]+)?\)' | sort | uniq -c
```

- Trace: for one `n`, the hash of all instruction and data addresses is the same for every `c`, `c2`, `a` and `b`.
- Listing: every conditional branch follows a compare of a loop counter with `n` or with the view extent, or a check of
  an `mmap` result. Every memory operand is a base pointer with a loop counter, or a stack slot.
- Mutant: the listing gains `cmpq %rax, %r10` (two loaded bytes) before a `jne`, and the trace hashes differ.

For AArch64, apply `xax.crypto.ct.aarch64.batch` to the harness with `$S edit`, then resolve and build the result:

```sh
qemu-aarch64 -one-insn-per-tb -d exec,nochain -D trace ./ct.bin < in > /dev/null
sed -n 's|^Trace .*\[[0-9a-f]*/\([0-9a-f]*\)/.*|\1|p' trace | sha256sum
llvm-objdump -d --no-show-raw-insn ct.bin | grep -B1 -wE 'b\.[a-z]+|cbn?z|tbn?z'
llvm-objdump -d --no-show-raw-insn ct.bin | grep -oE '\[[^]]*\]' | sort | uniq -c
```

The qemu trace holds instruction addresses only. Data addresses on AArch64 are checked from the listing, not traced.

### Limits

- The checked builds are those of the pinned Linux seed for `x86_64` and `aarch64` Linux. Another backend, another
  compiler version or an inlining change needs the checks again. Windows and Android: NOT RUN.
- The processor's data-independent timing modes (Intel DOITM, Arm DIT) are not set. Real hardware timing is NOT RUN.
- The harness itself is a test program. It does not erase its buffers (`xax.platform.random` has `zeroize`).

## `xax.ipc.request_reply`

A two-party channel for one 8-byte request and one 8-byte reply over a Linux x86-64 `AF_UNIX` stream socket pair
(the distributed subset of
[ADR-493](../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23),
described in [ADR-513](../../XAX_DECISIONS.md#adr-513--safety-scope-pieces-gpu-kernel-fixtures-a-two-party-channel-and-a-thermal-gate-issue-462-release-0060-2026-12-23)).

Each end of the channel is a linear resource with one type for each protocol step: the client end has kind 3001 and the
server end kind 3002, each with states 1, 2 and 3. As [ADR-508](../../XAX_DECISIONS.md#adr-508--typestate-protocols-are-resource-states-moved-by-declared-calls-issue-458-release-0060-2026-12-23) describes for typestate protocols, the
types have the contract-owned flag ([ADR-503](../../XAX_DECISIONS.md#adr-503--a-target-or-platform-contract-can-own-a-resource-type-release-0060-2026-12-23)) and no transitions. A step is a foreign
declaration of the system call that takes the end in one state and returns it in the next; the exports wrap these
declarations. A call with an end in another state is a type error that `xaxc verify` rejects. So are
`resource.transition` and `resource.release` of a channel end, and `resource.acquire` of a channel type.

| Export | Takes end | Gives end | Result |
|---|---|---|---|
| `pair` | none | client 1, server 1 | 0, or a negative errno; the two descriptors are written to the view |
| `send_request`, `send_reply` | client 1, server 2 | client 2, server 3 | 0, or 2 when the peer is gone (no `SIGPIPE`) |
| `recv_request`, `recv_reply` | server 1, client 2 | server 2, client 3 | 0, 1 for a short message, 2 when the peer is gone |
| `close_client`, `close_server` | state 3 | none | the `close` result |
| `drop_client`, `drop_server` | state 1 | none | the `close` result (the other process's end after `fork`) |

A step that fails still advances the state, so every path reaches the close. The message is the whole view (8 bytes);
the family parameter is the view extent.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.ipc.request_reply.harness.xax` | `xax.ipc.request_reply.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `cbdd6c2a…`; two processes, exit 0 |
| `xax.ipc.request_reply.xax` | the harness's nine functions, packaged by `xax_build.package` | harness | root `16045f04…`; verify accepts |
| (not committed) | `…out_of_order.batch` on the harness | `cbdd6c2a…` | `xaxc verify` rejects with `GRAPH-CALL-CONTRACT`: receive before send |
| (not committed) | `…generic_release.batch` | `cbdd6c2a…` | rejects with `RESOURCE-TERMINAL-ALLOWED`: an end ended without its close |
| (not committed) | `…generic_transition.batch` | `cbdd6c2a…` | rejects with `RESOURCE-STATE-TRANSITION`: state 2 without a send |
| (not committed) | `…generic_acquire.batch` | `cbdd6c2a…` | rejects with `RESOURCE-ACQUIRE-ALLOWED`: an end out of nothing |
| (not committed) | `…short.batch` on the harness | `cbdd6c2a…` | exit 18: a 3-byte message is short (1), the reply finds the peer gone (2) |
| (not committed) | `…closed.batch` on the harness | `cbdd6c2a…` | exit 34: send and receive both report the gone peer (2) |

`tests/test_xax_request_reply.py` runs these with the pinned Linux seed.

Limits: the operating system's transport and the foreign declarations (which state a call takes and gives) are
trusted, the peer is not trusted for shape, and the two descriptors are assumed below 65,536. A state is not tied to a
descriptor: the caller passes each end with its own descriptor. The fixtures show mistakes a program can make with these
exports; they are not a proof that no program can send or receive out of order.
No authentication, encryption, timeout, reconnection or third party; a silent peer blocks the receive. The distributed
row of [`docs/SAFETY_SCOPE.md`](../../docs/SAFETY_SCOPE.md) stays not covered: the two ends are written separately, not
built from one protocol declaration, and typestate through callbacks
([#458](https://github.com/MrxSiN/XAX/issues/458)) is not part of this.

## `xax.thread`

Threads and one-value locks for Linux x86-64 (`libc.so.6` and system calls) and Windows x86-64 (`kernel32.dll`)
([ADR-545](../../XAX_DECISIONS.md#adr-545--threads-an-agent-with-the-states-free-and-holding-one-agent-for-a-thread-and-a-windows-form-issues-350-and-456-release-0062-2026-12-26),
which amends [ADR-530](../../XAX_DECISIONS.md#adr-530--the-first-thread-library-structured-start-and-join-and-a-mutex-whose-value-is-copied-issue-350-release-0062-2026-12-25)).
A program that uses it builds for `x86_64-linux-elf-dynexec-v1` or `x86_64-windows-pe-v1`. No verifier rule is new.

A **thread function** is `(bits<64>) -> bits<64>`, taken as a `code-entry:sysv-x86_64-c` address (Windows:
`code-entry:win64-c`). Its result is ignored. An **agent** is the calling thread's right to block: a linear value in the
state free or holding. A **cell** holds one 8-byte value outside the program's memory; `lock` and `unlock` copy it, so no
memory is shared.

| Export | Takes | Gives |
|---|---|---|
| `begin` | none | free agent; ends the process if this thread already has one |
| `end` | free agent | none |
| `new` | value, free agent | cell handle, free agent |
| `lock` | cell, free agent | value, holding agent; blocks while another thread holds the cell |
| `unlock` | cell, value, holding agent | free agent; ends the process unless the thread holds this cell |
| `both` | thread function, argument, thread function, argument, free agent | free agent, after both threads have returned |

Every operation that waits takes a free agent and a thread has at most one, so a thread waits for nothing while it holds
a cell. `both` starts two threads and joins them before it returns, so no thread handle is an XAX value and no thread
outlives the call. A thread function may call `begin` and `both`. Every failed check or call ends the process with status
134.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.thread.harness.xax` | `xax.thread.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `2ac6ea99…`; exit 0 |
| `xax.thread.xax` | the harness's six library functions, packaged by `xax_build.package` | harness | root `06b545aa…`; verify accepts |
| (not committed) | `xax.thread.windows.batch` on the request store | `b3e6c029…` | root `c918146c…`; exit 0 on Windows |
| (not committed) | `xax.thread.<case>.batch` on the harness | `2ac6ea99…` | the rule or exit status below |
| (not committed) | `xax.thread.windows.<case>.batch` on the Windows harness | `c918146c…` | the exit status below |

The harness starts two threads that each start two workers. Every worker adds `2^32` to the cell, waits until all four
have arrived, and then adds 1 a thousand times. The exit status is 0 when the cell ends at `4 * 2^32 + 4000`.

| Case | What the program does | Result of `verify` |
|---|---|---|
| `takes_view` | a thread function with a heap view and its memory | `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY` |
| `takes_lock` | a thread function with a holding agent | `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY` |
| `returns_lock` | a thread function that returns a holding agent | `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY` |
| `takes_pointer` | a load through a pointer received as the argument | `MEMORY-PROVENANCE-PROVEN` |
| `lock_while_holding` | a second `lock` with the holding agent | `GRAPH-CALL-CONTRACT` |
| `join_while_holding` | `both` with the holding agent | `GRAPH-CALL-CONTRACT` |
| `end_while_holding` | `end` of a holding agent | `GRAPH-CALL-CONTRACT` |
| `unlock_free` | `unlock` with a free agent | `GRAPH-CALL-CONTRACT` |
| `no_unlock` | a path that returns with the cell held | `RESOURCE-LINEAR-CONTINUATION` |
| `unlock_twice` | two unlocks for one lock | `RESOURCE-LINEAR-CONTINUATION` |
| `release_lock` | `resource.release` of a holding agent | `RESOURCE-TERMINAL-ALLOWED` |
| `transition_agent` | `resource.transition` from holding to free | `RESOURCE-STATE-TRANSITION` |
| `forge_lock` | `resource.acquire` of a holding agent | `RESOURCE-ACQUIRE-ALLOWED` |
| `forge_agent` | `resource.acquire` of a free agent | `RESOURCE-ACQUIRE-ALLOWED` |
| `internal_address` | `both` with the address of a function that is not a foreign entry | `GRAPH-CALL-CONTRACT` |

| Case | What the program does | Exit status on Linux and Windows |
|---|---|---|
| `right_cell` | locks and unlocks two cells, one after the other | 0 |
| `agent_after_end` | `begin`, `end`, `begin` | 0 |
| `second_agent` | `begin` twice | 134 |
| `agent_in_callee` | calls, on the same thread, a function that calls `begin` | 134 |
| `wrong_cell` | locks one cell and unlocks another | 134 |

`tests/test_xax_thread.py` runs these with the pinned Linux seed; the Windows images run where the host starts PE files.

A thread function has the shape above. The type of its address does not record the shape, and the guarantee covers
only this one.

Trusted: the foreign declarations; thread creation and join; on Linux the socket pair of a cell (one reader gets the one
value, 8 bytes are not split) and glibc's thread cancel state, which holds the one bit that says a thread has an agent;
on Windows the mutex and pipe of a cell and the fiber state of a thread. A program that changes the cancel state, or uses
fibers, breaks or meets `begin`.
Limits: a cell handle is an integer, so a program can pass one that no `new` made (it reaches that descriptor or handle,
not memory, and the guarantee about cells does not cover it). A holder that never returns keeps its cell, and a program's
own blocking declarations can wait while it holds one. Cells are never closed. No channel, no detached thread, two
threads for each `both`. A program's own foreign declarations, raw access and exposed addresses are outside every
guarantee here.

## `xax.actuator.interlock`

An interlock for one actuator on Linux x86-64 (the physical subset of
[ADR-493](../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23),
described in [ADR-537](../../XAX_DECISIONS.md#adr-537--protocols-and-callbacks-and-an-actuator-interlock-library-issues-458-and-462-release-0062-2026-12-25)). The actuator is a
contract-owned linear resource of kind 462: state 1 disarmed, state 2 armed. The device is a descriptor that reads
two-byte messages: an operation (0 disarm, 1 arm, 2 command) and a value.

Every export but `detach` takes the descriptor, an 8-byte message view and the device effect, and returns a status (0
written, 2 not written completely), the view and the effect.

| Export | Takes | Gives | Effect on the device |
|---|---|---|---|
| `attach` | none | 1 | writes disarm |
| `arm` | 1 | 2 | writes arm |
| `command` | 2, value | 2 | writes the value when it is at most 100; else status 1 and nothing is written |
| `disarm` | 2 | 1 | writes disarm |
| `detach` | 1 | none | closes the descriptor; the result is the `close` result |

A state advances whatever the status. After a failed `arm` the program still has to disarm; after a failed `attach` or
`disarm` only the device can make itself safe. The limit 100 is a constant in `command`; another limit is one batch that
replaces the function (ADR-464).

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.actuator.interlock.harness.xax` | `xax.actuator.interlock.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `74e2c747…`; verify accepts |
| `xax.actuator.interlock.xax` | the harness's five functions, packaged by `xax_build.package` | harness | root `841e99aa…`; verify accepts |
| (not committed) | `…control.batch` on the harness | `74e2c747…` | exit 50: one command, written correctly |
| (not committed) | `…unarmed.batch` | `74e2c747…` | rejects with `GRAPH-CALL-CONTRACT`: command after `disarm`, with the disarmed value |
| (not committed) | `…after_disarm.batch` | `74e2c747…` | rejects with `RESOURCE-LINEAR-CONTINUATION`: command with the value `disarm` took |
| (not committed) | `…detach_armed.batch` | `74e2c747…` | rejects with `GRAPH-CALL-CONTRACT` |
| (not committed) | `…no_disarm.batch` | `74e2c747…` | rejects with `RESOURCE-EACH-CONTROL-PATH`: one path returns armed |
| (not committed) | `…generic_release.batch` | `74e2c747…` | rejects with `RESOURCE-TERMINAL-ALLOWED` |
| (not committed) | `…generic_transition.batch` | `74e2c747…` | rejects with `RESOURCE-STATE-TRANSITION` |
| (not committed) | `…generic_acquire.batch` | `74e2c747…` | rejects with `RESOURCE-ACQUIRE-ALLOWED` |
| (not committed) | `…windows.batch` | `74e2c747…` | `xaxc build` rejects with `NATIVE-FOREIGN-ABI` |

The harness reads three bytes (a value, then a 16-bit value) and uses standard output as the device. It commands both
values and disarms; when the first is not written it disarms at once and exits with 16 plus the status.
`tests/test_xax_actuator.py` checks every byte written.

Limits: the hardware side is trusted, the device's interlock and watchdog included. A trap, fault, hang, process exit or
power loss runs no disarm. A state is not tied to a descriptor, and `attach` may be called twice. A program that calls
the package's declarations itself gets neither the states nor the limit. No actuator hardware has run it. The physical
row of [`docs/SAFETY_SCOPE.md`](../../docs/SAFETY_SCOPE.md) stays not covered: there is no actuator target package.

## `xax.platform.thermal`

A gate before each unit of work (the energy and thermal subset of
[ADR-493](../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23),
[ADR-513](../../XAX_DECISIONS.md#adr-513--safety-scope-pieces-gpu-kernel-fixtures-a-two-party-channel-and-a-thermal-gate-issue-462-release-0060-2026-12-23)),
for Linux x86-64.

`gate(limit, path view, buffer view, filesystem)` reads the platform's thermal report from the named file and returns
0 (start the unit), 1 (the report is above `limit`) or 2 (no report: the file cannot be opened or read, or it is not 1
to 15 bytes of decimal digits with an optional final newline). The caller must stop on 1 and 2.

The report is a throttling level the platform publishes as a number, for example
`/sys/class/thermal/cooling_device<n>/cur_state`. What the levels mean belongs to the platform. A temperature is not a
report in this sense: ADR-493 excludes temperatures. A test source (any regular file) is an injected source.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.platform.thermal.harness.xax` | `xax.platform.thermal.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `66a74d6c…`; verify accepts |
| `xax.platform.thermal.xax` | the harness's `gate`, packaged by `xax_build.package` | harness | root `ab4e56fb…`; verify accepts |
| (not committed) | `xax.platform.thermal.windows.batch` on the harness | `66a74d6c…` | `xaxc build` rejects with `NATIVE-FOREIGN-ABI` |

The harness reads a mode byte and a path from standard input, runs up to four units with limit 1, and exits with
16 times the verdict plus the number of units run. In mode 1 the third unit writes `3` to the source.
`tests/test_xax_thermal.py` covers: all units under the limit; no unit over the limit, at the start and after a change;
no unit after a failed query; and the Windows rejection. The run against the real platform report is skipped on a host
with no cooling device. On 2026-12-25 the real query ran under WSL 2 (kernel 6.18, `cooling_device0`, type
`Processor`, `cur_state` 0): verdict 0, four units. That is a virtual machine's report, not hardware evidence.

The energy and thermal row of [`docs/SAFETY_SCOPE.md`](../../docs/SAFETY_SCOPE.md) stays not covered: no report of physical
hardware has let a unit run yet (NOT RUN). Joules, watts, temperatures and the heat of one unit are excluded.
