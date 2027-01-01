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

## `xax.ipc.reservation`

One declaration of a three-step protocol between two Linux x86-64 processes, from which both ends are built
([ADR-553](../../XAX_DECISIONS.md#adr-553--protocols-that-callbacks-continue-one-declaration-for-both-ends-and-two-parsers-issues-458-and-462-release-0062-2026-12-26); the distributed subset of
[ADR-493](../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23)). No verifier rule is new.

| Step | Sender | Value |
|---|---|---|
| `reserve` | client | the quantity asked, 1 to 100 |
| `grant` | server | 0 to the quantity asked |
| `commit` | client | 0 (give up) or 1 (take it) |

Each step is **one function that both ends call**: its sending role, message and range are constants in it, so the two
ends cannot differ in order of fields, shape or range. The order of the steps is the state of a contract-owned channel
resource, 1 to 4, which `xaxc verify` checks in each process.

| Export | Takes | Gives |
|---|---|---|
| `pair` | effect | the pair word, channel 1, channel 1, effect |
| `client_end`, `server_end` | the pair word | an end word |
| `reserve` | end, value, channel 1, effect | result, channel 2, effect |
| `grant` | end, value, quantity asked, channel 2, effect | result, channel 3, effect |
| `commit` | end, value, channel 3, effect | result, channel 4, effect |
| `close` | end, channel 4, effect | the `close` result, effect |
| `drop` | end, channel 1, effect | the `close` result (the other process's end after `fork`) |

A step's result is `status * 2^32 + value`. The end whose role sends passes the value; the other passes any value and
receives it. Status: 0 done; 1 short message; 2 peer gone; 3 wrong protocol, step or reserved bits; 4 value out of
range (and then the value is 0). A sender's value out of range goes out as the message 0, which every receiver refuses
with status 3. A step that fails still advances the state, so every path reaches the close. A message is 8 bytes:
`protocol * 2^32 + step * 2^16 + value`, with bits 24 to 31 zero.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.ipc.reservation.harness.xax` | `xax.ipc.reservation.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `25629df4…`; writes the bytes 0, 0 |
| `xax.ipc.reservation.xax` | the harness's eight library functions, packaged by `xax_build.package` | harness | root `0c8f1b86…`; verify accepts |
| (not committed) | `…<name>.batch` on the harness | `25629df4…` | below |

The harness forks, runs the client in one process and the server in the other, and writes two bytes: each side's code.
`tests/test_xax_reservation.py` states each expected pair. The variants are: the edges of the ranges (`ask_most`,
`over_ask`, `grant_all`, `over_grant`); a peer with its own declarations that sends a short message, another step, a
reserved bit or a value out of range (`short`, `wrong_step`, `reserved`, `out_of_range`, `bad_request`); a peer that
closes at once (`closed`); and six that `xaxc verify` rejects: `out_of_order` and `skipped_step`
(`GRAPH-CALL-CONTRACT`), `no_close` (`RESOURCE-LINEAR-CONTINUATION`) and `generic_acquire`, `generic_release`,
`generic_transition` (`RESOURCE-ACQUIRE-ALLOWED`, `RESOURCE-TERMINAL-ALLOWED`, `RESOURCE-STATE-TRANSITION`).

Trusted: the operating system's transport and the foreign declarations. The peer is not trusted for shape. A state is
not tied to a descriptor, and an end word is an integer: a program that passes another word sends or receives on that
descriptor in that role. The bound of `grant` is the quantity each end passes. The quantity is not authenticated; no
timeout, so a silent peer blocks. Another protocol is another instance of the library with its own steps.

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
row of [`docs/SAFETY_SCOPE.md`](../../docs/SAFETY_SCOPE.md) is met by `xax.ipc.reservation` above, not by this library:
here the two ends are written separately.

## `xax.parse.records` and `xax.parse.uints`

Two parsers for bytes from an untrusted source, for Linux x86-64
([ADR-553](../../XAX_DECISIONS.md#adr-553--protocols-that-callbacks-continue-one-declaration-for-both-ends-and-two-parsers-issues-458-and-462-release-0062-2026-12-26); row 17 of
[#358](https://github.com/MrxSiN/XAX/issues/358)). Every byte read is a checked access of XAX code.

Each library has one export, `parse`. It takes an input view of 16 MiB (pointer, view, memory), an output view of 4,096
bytes (pointer, view, memory), a start offset and a length `n`, and parses exactly the bytes `start` to `start + n - 1`.
It returns the number of entries, or `2^64 - 1` when the input is refused, and the two views. On success word 0 of the
output holds the count and words 1 upward the entries, 8 bytes each. A range outside the input view is refused.

| Library | Accepts, and nothing else | Entry |
|---|---|---|
| `records` | a count byte, then that many records of a tag byte 1 to 3, a little-endian 16-bit length of at most 64 and that many bytes, with nothing after the last one | `tag + length * 2^8 + data offset from start * 2^32` |
| `uints` | `[]`, or `[`, unsigned decimals joined by `,`, `]`: no space, no leading zero, each at most `2^64 - 1`, at most 64 | the value |

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.parse.records.harness.xax`, `xax.parse.uints.harness.xax` | `….batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | roots `0c3e839a…`, `ee73e399…`; verify accepts |
| `xax.parse.records.xax`, `xax.parse.uints.xax` | the harness's `parse`, packaged by `xax_build.package` | harness | roots `1b9794df…`, `fc5b1f78…`; verify accepts |
| (not committed) | `…records.trailing.batch`, `…records.long.batch`, `…uints.overflow.batch`, `…uints.leading_zero.batch` | the harness root | accepted by `verify`; each gives another result than the model |

A harness reads a file of cases from standard input and writes each result. `tests/test_xax_parsers.py` runs 320,319
record cases (3,075 accepted) and 319,709 list cases (4,141 accepted): named empty, truncated, oversized, overlong and
overflowing inputs, each with its stated result; every string of up to six bytes over eight
characters that matter to the format, every limit and one past it, and seeded changes of valid inputs. Its output must
equal, byte for byte, the result of a model written independently in the test. The four mutants show that the corpus
catches a missing check.

The corpus is a test, not a proof that the accepted set is the stated one for every input. Another view extent is one
batch that replaces the view type (ADR-464). AArch64, Windows and Android: NOT RUN.

## `xax.protocol.suspended`

A protocol value suspended into a gate and resumed by a callback of the platform, on Linux x86-64 and Windows x86-64
([ADR-553](../../XAX_DECISIONS.md#adr-553--protocols-that-callbacks-continue-one-declaration-for-both-ends-and-two-parsers-issues-458-and-462-release-0062-2026-12-26)). No verifier rule is new.

The library carries a demonstration protocol: `start` gives **asked**, `answer` turns asked into **answered**, and the
value ends by a `close` or `cancel` declaration. A **gate** is a linear token, empty or armed, that goes with a gate
handle. A **ticket** is an integer that names one suspension of one gate.

| Export | Takes | Gives |
|---|---|---|
| `open` | effect | handle, empty gate, effect |
| `suspend` | handle, empty gate, asked, effect | ticket, armed gate, effect |
| `resume_asked` | ticket, continuation `asked -> answered` | the next ticket, or 1 (no gate) or 2 (not this suspension) |
| `resume_answered` | ticket, continuation `answered -> bits<64>` | 0, or 1 or 2 |
| `settle` | handle, armed gate, effect | 0 (nothing was left), 1 (ended an asked value) or 2 (answered), empty gate, effect |
| `retire` | empty gate | none |
| `start`, `answer` | none; asked | asked; answered |

A callback is an ordinary foreign entry that receives the ticket and calls `resume_asked` or `resume_answered`.
`settle` waits for a callback that is running. A next ticket is at least `2^32`; 1 and 2 are errors.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.protocol.suspended.harness.xax` | `xax.protocol.suspended.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `4238f73e…`; exit 0 |
| `xax.protocol.suspended.windows.harness.xax` | `….windows.batch` on `…/xax_request_windows.xax` | `445fbf6a…` | root `577087fc…`; exit 0 on Windows |
| `xax.protocol.suspended.xax`, `….windows.xax` | the harness's eight library functions, packaged by `xax_build.package` | harness | roots `8031742a…`, `9ff72f40…`; verify accepts |
| (not committed) | `…<breach>.batch` on the harness | the harness root | `xaxc verify` rejects with the rule below |
| (not committed) | `…mutant.batch` on the harness | the harness root | accepted; exits nonzero, because its `resume` takes any message |

| Breach | What the program tries | Rule |
|---|---|---|
| `drops` | the last continuation leaves the value open | `RESOURCE-LINEAR-CONTINUATION` |
| `value_twice` | a continuation uses the resumed value twice | `RESOURCE-LINEAR-CONTINUATION` |
| `used_after_suspend` | the owner uses the value it suspended | `RESOURCE-LINEAR-CONTINUATION` |
| `no_settle` | the owner returns with an armed gate | `RESOURCE-LINEAR-CONTINUATION` |
| `suspend_armed_gate` | a second `suspend` into an armed gate | `GRAPH-CALL-CONTRACT` |
| `wrong_continuation` | a continuation for the other state | `GRAPH-CALL-CONTRACT` |
| `generic_acquire`, `generic_release`, `generic_transition` | the generic resource operations on the protocol value | `RESOURCE-ACQUIRE-ALLOWED`, `RESOURCE-TERMINAL-ALLOWED`, `RESOURCE-STATE-TRANSITION` |

The harness suspends values in two gates. A callback takes one step, and then a second call, a call for the other state,
a call after `settle` and a call with an old ticket each get the error. Four threads with one ticket give one success.
On Linux the callback is called by libc's `dl_iterate_phdr`, once for each loaded object; on Windows it is the start
routine of new threads. `tests/test_xax_suspended.py` runs all of this.

Trusted: the foreign declarations (those of `start`, `answer`, `close`, `cancel` and the resume step make the values),
and the kernel's `eventfd` or completion port. Limits are those of ADR-553.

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
the package's declarations itself gets neither the states nor the limit. No actuator hardware has run it. This
library has no target package; [`xax.board.actuator`](#xaxboardactuator) is the actuator package (the physical row of
[`docs/SAFETY_SCOPE.md`](../../docs/SAFETY_SCOPE.md)).

## `xax.fs.dir`

Files under one open directory, for Linux x86-64 and AArch64 (the storage design of
[ADR-544](../../XAX_DECISIONS.md), row 11 of the replacement matrix). Every export that reaches a file takes a
capability value ([`XAX_SPEC.md` §4.5](../../XAX_SPEC.md), [ADR-550](../../XAX_DECISIONS.md)).

A **directory** is a read-only 8 byte heap view that holds a descriptor. Only `open_root` and `open_sub` make one, each
on memory that was never writable to the caller, and no function of the library takes a number and gives a directory.
The verifier then refuses a number in its place, a store into it, a cast that adds the write right, other bytes beside
its view, and a view or heap owner made from nothing. So code without a foreign declaration of its own reaches files
only through directories that it was given or that it opened from one.

`open_root` takes the filesystem capability with all rights (state 7) and the process capability: naming a new root is
the program's own authority, which a directory does not include. So a holder of a directory and of filesystem rights,
narrowed or not, but of no process capability, cannot open another root. A holder that narrows to the read right
(state 1) by `resource.split` and `resource.transition` cannot `replace` or `remove`; nothing widens it.

A name is one path component in a 4,096 byte view, ended by NUL within 256 bytes: not empty, not `.` or `..`, no `/`.
Symbolic links are not followed. A refused name or length gives -4097 or -4098 and reaches no system call; a short read
or write gives -4099; any other result above 2^63 - 1 is the negated `errno`.

| Export | Takes besides the views it returns | Gives |
|---|---|---|
| `open_root` | path, filesystem (7), process, memory map | a directory, for any path the holder names |
| `open_sub` | directory, name, filesystem (1), memory map | the directory `name` in it |
| `status` | directory | its descriptor, or the negative result of the open (-100 is kept as -5) |
| `close` | directory, io, memory map | the `close` result; the directory is gone |
| `read` | directory, name, data, filesystem (1), io | the file's size, its bytes in the view; 4,096 bytes or more is refused |
| `replace` | directory, names, data, count, filesystem (7), io | 0 after the steps below |
| `remove` | directory, name, filesystem (7), io | 0 after `unlinkat` and a directory flush |

An open always gives a directory, which must be closed; `status` says whether it works, and the operations on one that
failed give `-EBADF`. `replace` takes both names in one view, the temporary name at offset 0 and the name at offset
256, because the native backend passes at most four values each way.

`replace` creates the temporary file (`O_EXCL`), writes, flushes, closes, renames it onto the name and flushes the
directory. The name holds the old or the new content at every point. A stop before the rename leaves the temporary
file, and the next `replace` with that name gives -17; `remove` clears it. A temporary name equal to the name is
refused. The new file has mode `0600` (before the umask): the old file's mode and owner are not kept. A negative result
of the last directory flush is returned although the name already holds the new content, which a power loss may then
undo.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.fs.dir.harness.xax` | `xax.fs.dir.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `74124a08…`; verify accepts |
| `xax.fs.dir.xax` | the harness's seven exports and the capability carrier, packaged by `xax_build.package` | harness | root `14cad5ac…`; verify accepts, under the capability rules |
| (not committed) | `xax.fs.dir.aarch64.batch` | `74124a08…` | root `7658f937…`; the AArch64 harness |

`tests/test_xax_fs_dir.py` checks, on Linux x86-64 and, where it says so, for AArch64 under qemu-user, an emulator:

| Check | x86-64 | AArch64 (emulator) |
|---|---|---|
| the harness runs; `..`, `../x` and both links are refused | yes | yes |
| `SIGKILL` at every system call stop: the file is the old or the new one; a left temporary file makes the next `replace` fail | yes, and in order | yes; no order, because the emulator makes a different number of calls in each run |
| 15 names through `open_sub`: empty, `.`, `..`, `/`, absolute, inner and last `/`, 255 and 256 bytes, no NUL; `...`, `.x`, `..x` pass | yes | NOT RUN |
| read of 0 to 5,000 bytes, `replace` of 4,096, 4,097 and 2^64 - 1 bytes | yes | NOT RUN |
| built under the capability rules | yes; refused with `CAP-GRANT` without any one of the four import grants | yes, with all four |
| a caller with the read right calls `open_root`, `replace` or `remove`, directly or after widening it | rejected | NOT RUN: no AArch64 library store |
| a caller without the process capability makes one and calls `open_root` | rejected, `CAP-SOURCE` | NOT RUN: no AArch64 library store |
| a made-up directory, six ways | rejected, or declined for the cast | NOT RUN: no AArch64 library store |

Limits:

- The confinement is for code with no foreign declaration of its own. A declaration, also the library's own `mmap` or
  `openat` referenced directly, makes a writable view or opens any path its capability allows. So does another module
  that hands out a writable view of 8 bytes and lets it be cast to read-only.
- A holder of the filesystem capability with all rights and of the process capability can `open_root` any path. Do not
  give a dependency both. `replace` and `remove` need all filesystem rights, because the rules give `openat` with
  `O_CREAT`, `rename` and `unlink` all three (`XAX_SPEC.md` §4.5).
- Resolution is one component for each call with `O_NOFOLLOW`, not `openat2`; a mount or a hard link inside the
  directory is followed.
- Each directory takes one page. An open whose allocation fails ends the process (NOT RUN).
- The stop test ends the process; it does not show what a power loss leaves.
- The packaged store is x86-64; AArch64 has the harness batch only. Windows has no version: a `kernel32.dll` or
  `ntdll.dll` file import needs the capability `all` ([ADR-550](../../XAX_DECISIONS.md)), so a read right could not
  narrow it.

## `xax.net.tcp`

TCP connections over IPv4 for Linux x86-64 and AArch64 (the network design of
[ADR-544](../../XAX_DECISIONS.md), row 13 of the replacement matrix). Every export that opens, binds, connects or sends
takes a capability value ([`XAX_SPEC.md` §4.5](../../XAX_SPEC.md), [ADR-550](../../XAX_DECISIONS.md)).

Each object is a read-only heap view of its own size, so its type says what it is, and only the library makes one:

| Object | View | Holds |
|---|---|---|
| connect endpoint | 16 bytes | one address and port |
| listen endpoint | 24 bytes | one address and port to listen on |
| connecting | 32 bytes | a socket and the address it will use |
| listener | 40 bytes | a listening socket |
| connection, open | 48 bytes | a connected socket |
| connection, answered | 56 bytes | a socket, or a negative result in its place, and the result of the last call |

A view is a linear resource (§5.7): each object is released exactly once, and an operation takes only the state it is
for. These are distinct view types, not a contract-owned protocol of
[ADR-508](../../XAX_DECISIONS.md): a resource value holds no data, so the socket and the result would stay in a view
beside it, and the step of one connection could be taken with the view of another.

**A lost peer must be handled.** `connect_finish`, `accept`, `send` and `receive` give an **answered** connection,
which cannot send or receive. Only two exports leave that state: `close_answered`, and `proceed`, which gives the open
connection when the recorded result is not negative and **traps** otherwise. `status` reads the result without leaving
the state. A program that does not look at a loss therefore cannot go on past it. `proceed` takes no result from the
caller, so no false result can be passed to it. Each change of state takes a new one page block and releases the old
one: one `mmap` and one `munmap` (their cost is NOT MEASURED).

| Export | Takes besides the views it returns | Gives |
|---|---|---|
| `connect_endpoint` | address, port, network (3), process, memory map | a connect endpoint |
| `listen_endpoint` | address, port, network (3), process, memory map | a listen endpoint |
| `drop_connect_endpoint`, `drop_listen_endpoint` | the endpoint, memory map | the endpoint is gone |
| `listen` | listen endpoint, network (2), io, memory map | a listener |
| `listener_status` | listener | its descriptor, or the negative result that took its place |
| `accept` | listener, network (2), memory map | an answered connection |
| `close_listener` | listener, io, memory map | the `close` result; the listener is gone |
| `connect_start` | connect endpoint, network (1), memory map | a connecting value |
| `connect_finish` | connecting value, network (1), io, memory map | an answered connection; the connecting value is gone |
| `abandon` | connecting value, io, memory map | the connecting value is gone |
| `send` | open connection, data, count, network (3), memory map | an answered connection: 0 when all `count` bytes were taken |
| `receive` | open connection, data, io, memory map | an answered connection: the number of bytes read, which are in the view |
| `status` | answered connection | the recorded result |
| `proceed` | answered connection, memory map | the open connection, or a trap |
| `close`, `close_answered` | open or answered connection, io, memory map | the `close` result; the connection is gone |

Naming a new address is the program's own authority: `connect_endpoint` and `listen_endpoint` take both network rights
and the process capability. A holder of an endpoint and of one right reaches that address and no other: it cannot make
an endpoint, and nothing widens its right. `send` needs both network rights, because the rules give `sendto` both
(§4.5); without the process capability that holder still names no address. An address is the 32 bit number whose high
byte is the first byte on the wire, so 127.0.0.1 is `0x7F000001`.

The recorded result of `send` and `receive` is -4100 when the peer has closed or reset the connection, and `send` uses
`MSG_NOSIGNAL`, so no signal ends the process. Other results above 2^63 - 1 are the negated `errno`; `send` also gives
-4098 for more than 4,096 bytes and -4099 for a short write. `proceed` traps on each of these.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.net.tcp.harness.xax` | `xax.net.tcp.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `38260caf…`; verify accepts |
| `xax.net.tcp.xax` | the harness's seventeen exports and the capability carrier, packaged by `xax_build.package` | harness | root `4881d343…`; verify accepts, under the capability rules |
| (not committed) | `xax.net.tcp.aarch64.batch` | `38260caf…` | root `6cd2ad1b…`; the AArch64 harness |

The harness reads two ports from standard input, runs over loopback in one process and exits with the number of the
first check that failed; a `proceed` past a failed result traps. `tests/test_xax_net_tcp.py` checks, on Linux x86-64 and for AArch64 under qemu-user, an
emulator:

| Check | x86-64 | AArch64 (emulator) |
|---|---|---|
| the harness: connect, accept, bytes both ways, refused connection, orderly end, reset, abandon | yes | yes |
| a program that looks at no result: goes on when the peer sent a byte, traps when the peer only closed | yes | NOT RUN |
| a port already taken: the harness traps | yes | NOT RUN |
| built under the capability rules | yes; refused with `CAP-GRANT` without any one of the four import grants | yes, with all four |
| a holder of one connect endpoint and the connect right connects and closes | accepted | NOT RUN: no AArch64 library store |
| ten programs: a new endpoint with a narrowed, a widened and narrowed, or no process capability; a changed address; a listen endpoint to connect; send while connecting; send while answered; use after close; never closed; other bytes beside an endpoint | rejected | NOT RUN: no AArch64 library store |

Limits:

- The confinement is for code with no foreign declaration of its own. A declaration connects anywhere its capability
  allows, and another module that hands out a writable view of an object's size, which can be cast to read-only, forges
  that object.
- A holder of both network rights and of the process capability can name any address. Do not give a dependency both.
- `connect`, `accept` and `receive` block without a time limit: a peer that stays silent is not reported as lost.
- IPv4 and TCP only. `listen` sets no `SO_REUSEADDR`, so a restart may give -98 for a while.
- Each object takes one page. An open whose allocation fails ends the process (NOT RUN).
- The packaged store is x86-64; AArch64 has the harness batch only. Windows has no version.
- The listening `socket` call names protocol 6 and the connecting one 0, which is the same protocol. The committed store
  was made while the native AArch64 backend declined two declarations of one symbol name with different signatures.

## `xax.gpu.launch`

The host side of one Vulkan compute dispatch (the GPU subset of
[ADR-493](../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23),
[ADR-551](../../XAX_DECISIONS.md#adr-551--a-gpu-launch-library-and-a-windows-thermal-gate-issue-462-release-0062-2026-12-26)),
for Windows x86-64. Guarantee: platform library, by construction, for a kernel built by `xaxc build` under
`spirv-vulkan-compute-v1` ([`XAX_SPEC.md` section 21.9f](../../XAX_SPEC.md#219f-spir-v-compute-for-vulkan)) with exactly
two view triples of 65,536 bytes, input then output.

`launch(count, device, length, module triple, input triple, output triple, work triple)` returns one status and the
four triples. Every view is 65,536 bytes. It creates three buffers (input, output, status word), copies the input and
the output view in, dispatches `count` invocations on physical device `device`, waits for the queue to be idle, and
copies the output buffer back only when the wait succeeded and the status word is 0. It then destroys everything it
made. No Vulkan handle or mapped address outlives the call, so there is no launch state for a caller to misuse, and
the output view cannot be read before the wait: the call holds it. The work view is scratch; nothing in it is trusted
on entry, and on return bytes 2048 to 2871 hold the `VkPhysicalDeviceProperties` of the device used (zero vendor and
device identifiers when none was reached).

| Status | Meaning |
|---|---|
| 0 | the dispatch completed and the output view holds the result; an element the kernel did not write is unchanged |
| `0x10000`, `0x20000` | the kernel's status word (section 21.9f); the output view is unchanged |
| `0x80000001` | `count` is 2^30 or more, or needs more workgroups than the device allows |
| `0x80000002` | the module length is not 20 to 65,536 bytes in steps of 4, or the magic word is wrong |
| `0x80000003` | no instance, no such device, no compute queue or no logical device |
| `0x80000004` | creating, recording or submitting failed |
| `0x80000005` | the wait failed: nothing is read and nothing is destroyed, because the queue may still run |

### Stores and batches

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.gpu.launch.harness.xax` | `xax.gpu.launch.batch` on `../integration/windows_helpers/hash_request.xax` | `7afd44ec…` | root `42d05cfa…`; verify accepts |
| `xax.gpu.launch.xax` | the harness's `launch`, packaged by `xax_build.package` | harness | root `6e7b2bfd…`; verify accepts |
| (not committed) | `xax.gpu.launch.control.batch` on the harness | `42d05cfa…` | verify accepts: a minimal correct caller |
| (not committed) | `…same_view.batch` | `42d05cfa…` | rejects with `HEAP-VIEW-CALL-OWNER`: one view as input and output |
| (not committed) | `…work_is_module.batch` | `42d05cfa…` | rejects with `HEAP-VIEW-CALL-OWNER`: one view as module and work view |
| (not committed) | `…early_read.batch` | `42d05cfa…` | rejects with `MEMORY-EFFECT-LINEAR`: the output is read with the memory the launch took |
| (not committed) | `…module_extent.batch`, `…input_extent.batch`, `…output_extent.batch`, `…work_extent.batch` | `42d05cfa…` | reject with `GRAPH-CALL-CONTRACT`: a 2 KiB view |

`tests/test_xax_gpu_launch.py` runs these with the pinned Linux seed, and builds the harness and the two kernels of the
device runs. It runs nothing on a GPU.

### Device runs

The harness reads from standard input four 32-bit words (device index, count, the oracle's stride, 0) and then the
module. It fills the input with `x = x * 1664525 + 1013904223` from 12345 and the output with `j ^ 0xA5A5A5A5`, calls
`launch`, and compares the output with a CPU computation: `in[(j * stride) % 16384] * 2654435761 + j` where `j` is
below `count` and the status is 0, else the pattern. It writes 32 bytes (status, vendor, device identifier, count,
mismatches, device index, module length, 0) and the 256-byte device name. Exit status: 0 equal; 2 the kernel trapped;
3 a mismatch; 10 plus the low bits of the status when the library refused.

```text
$x = "..\bootstrap\windows\xaxc-windows-x86_64.exe"
& $x resolve xax.gpu.launch.harness.xax hs.xax ; & $x build hs.xax h.exe h.prov
$k = "..\tests\fixtures\gpu_kernel\map.batch"          # or stride.batch
& $x edit ..\benchmarks\vulkan_gpu\kernel_base_request.xax $k k.xax
& $x resolve k.xax ks.xax ; & $x build ks.xax k.spv k.prov
$head = [byte[]]::new(16); $i = 0; foreach ($w in 0, 16384, 1, 0) { [BitConverter]::GetBytes([uint32]$w).CopyTo($head, $i); $i += 4 }
[IO.File]::WriteAllBytes("$PWD\in.bin", $head + [IO.File]::ReadAllBytes("$PWD\k.spv"))
(Start-Process .\h.exe -RedirectStandardInput in.bin -RedirectStandardOutput out.bin -Wait -NoNewWindow -PassThru).ExitCode
```

EXECUTED 2026-12-26, Windows 11 Pro 10.0.26300, correctness only, on an NVIDIA GeForce RTX 3060 Laptop GPU
(`10de:2520`, driver 32.0.16.2101, device 1) and an AMD Radeon integrated GPU (`1002:1638`, driver 31.0.21925.1001,
device 0). Compiler: the pinned seeds; the Windows and the Linux seed build the same bytes: `h.exe` `5aa4ca9b…`,
`map.spv` `b004d78a…` (1,780 bytes), `stride.spv` `4e21a0b9…` (1,796 bytes). `spirv-val --target-env vulkan1.1`
(SPIRV-Tools 2022.4) accepts both modules.

| Run, on each device | Exit | Result |
|---|---:|---|
| `map`, count 16384 | 0 | all 16384 words equal the CPU computation |
| `map`, count 100; count 0 | 0 | the other words keep the pattern |
| `map`, count 16385; count 2^30 - 1 | 2 | status `0x20000` (failed checked access); output unchanged |
| `stride` (reads `in[2 * i]`), count 16384 | 2 | status `0x20000`; output unchanged |
| `map`, count 2^30; count 2^32 - 1 | 11 | refused |
| module of 1,779 bytes; of 16 bytes; without the magic word | 12 | refused |
| `map` with the oracle's stride set to 2 (control) | 3 | 16383 mismatches, so the comparison can fail |
| device index 9 (once) | 13 | refused |

The inputs of the matrix were made with a scratch script that is not committed. NOT RUN: a refused count above the
device's workgroup limit (both devices took 2^30 - 1), the statuses `0x80000004` and `0x80000005`, Vulkan validation
layers (not installed), any timing, and any Android device (XAX writes no executable that Android's loader takes and
that can import `libvulkan.so`; an APK host does not exist).

### Limits

- The module is bytes from the caller. The library does not parse it: the guarantee holds only for a module
  `xaxc build` wrote for a kernel of the shape above. A kernel with other views can report status 0 although it
  trapped, or be stopped only by `robustBufferAccess`.
- Views are fixed at 64 KiB. Another extent or view count is a change of the library (ADR-464).
- The status is the only report. A caller that ignores it sees its old output.
- A program that declares the Vulkan functions itself gets none of this.
- Trusted: the Vulkan loader and driver, its shader compiler and the GPU
  ([`docs/TRUST_BOUNDARY.md`](../../docs/TRUST_BOUNDARY.md)).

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

This store's real query has only run in a virtual machine. The row's run on physical hardware is the Windows gate below.

## `xax.platform.thermal.pdh`

The gate of `xax.platform.thermal` for Windows x86-64
([ADR-551](../../XAX_DECISIONS.md#adr-551--a-gpu-launch-library-and-a-windows-thermal-gate-issue-462-release-0062-2026-12-26)). Guarantee: platform
library: a caller that starts a unit only on verdict 0 starts none while the named counter is above its limit or cannot
be read.

`gate(limit, path view, scratch view, platform effect)` reads one Windows performance counter, named in English by a
UTF-16 path in a 512-byte view, and returns a verdict, the two views and the effect. It uses a 4 KiB scratch view and
opens and closes a PDH query on every call.

| Verdict | Meaning |
|---:|---|
| 0 | the report is at most `limit`: start the unit |
| 1 | the report is above `limit` (compared unsigned, so a negative value is above) |
| 2 | no report: the path does not end in the view or holds `*`, the query failed at any step, or the counter's status is not valid data (a rate counter has none after one sample) |

The caller stops on 1 and 2. A platform report here is a counter such as
`\Thermal Zone Information(<zone>)\Throttle Reasons` with limit 0; `typeperf -qx "Thermal Zone Information"` lists
the zones of a host.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.platform.thermal.pdh.harness.xax` | `xax.platform.thermal.pdh.batch` on `../integration/windows_helpers/hash_request.xax` | `7afd44ec…` | root `6d906403…`; verify accepts |
| `xax.platform.thermal.pdh.xax` | the harness's `gate`, packaged by `xax_build.package` | harness | root `e408b80e…`; verify accepts |
| (not committed) | `xax.platform.thermal.pdh.linux.batch` on the harness: the Linux x86-64 target | `6d906403…` | `xaxc build` rejects with `NATIVE-FOREIGN-ABI` |

The harness reads 1,032 bytes from standard input (limit, mode, path A, path B), runs up to four units, and exits with
16 times the verdict plus the number of units run. In mode 1 it replaces path A by path B after the third unit. It
writes the 16-byte value record of the last query.

### Runs

`tests/test_xax_thermal_pdh.py` builds the harness with the Linux seed and runs it on the Windows host behind WSL; it
skips the runs elsewhere. Except for the real query, the counters are **injected** sources, ordinary counters standing
in for a report: the identifiers of the idle process (always 0) and of the system process (always 4).

| Run | Source | Verdict, units |
|---|---|---|
| under the limit, and equal to it | injected | 0, 4 |
| above the limit, at the start; raised after the third unit | injected | 1, 0; 1, 3 |
| absent instance or object, a rate counter, wildcards, empty or unterminated path | injected | 2, 0 |
| the counter disappears after the third unit | injected | 2, 3 |
| `Throttle Reasons` of each zone the host lists, limit 0 | **real** | 0, 4 |

EXECUTED 2026-12-26, Windows 11 Pro 10.0.26300, ASUS ROG Zephyrus G15 GA503QM, one zone (`\_TZ.THRM`): all runs as in
the table; the real query read 0. The Windows seed and the Linux seed build the same harness, `b8b847e9…`.

### What a reading of 0 shows

It shows that, at the moment of the query, Windows answered for that one zone with no reason for throttling. It does not
show that the machine or a part of it is cool: on the run host the same zone's `Temperature` counter read 368 (kelvin,
about 95 °C) together with `Throttle Reasons` 0. It says nothing about other zones, about parts with no zone, about
throttling that firmware or hardware does without reporting it there, or about the time between two queries. No run has
seen this counter above 0, so that this host's zone ever reports a reason is not shown. The report is trusted
([ADR-493](../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23)):
a provider that always answers 0 looks like a cool machine.

Other limits: joules, watts, temperatures and the heat of one unit are excluded. A caller that ignores the verdict, or
names a counter that is not a thermal report, gets nothing. A path of another computer is not refused.

## `xax.board.actuator`

A board package of `aarch64-qemu-virt-v1` with one device contract and one actuator contract (rows 18 and 25 of issue
#358, [ADR-552](../../XAX_DECISIONS.md#adr-552--the-native-compiler-builds-board-images-and-keeps-device-addresses-out-of-the-images-memory-rows-18-and-25-of-issue-358-issue-462-release-0062-2026-12-27), the physical subset of
[ADR-493](../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23)). Both are contract-owned linear resources: only the package's operations make,
move and end them. Every operation takes and returns the device effect.

| Operation | Takes | Gives | Device |
|---:|---|---|---|
| 1 | none | transmitter off (5101, 1) | masks IRQ |
| 2 | `bits<32>`, off | on (5101, 2) | writes PL011 `UARTCR` |
| 3 | `bits<8>`, on | on | writes `UARTDR` |
| 4 | on | off | writes 0 to `UARTCR` |
| 5 | off | none | masks IRQ |
| 11 | none | pins disarmed (5102, 1) | masks IRQ |
| 12 | disarmed | armed (5102, 2) | PL061: all eight pins outputs |
| 13 | `bits<32>`, armed | armed | writes the pins, unchecked |
| 14 | armed | `bits<32>`, armed | reads the pins |
| 15 | armed | disarmed | PL061: all eight pins inputs |
| 16 | disarmed | none | masks IRQ |
| 20 | none | none | PSCI `SYSTEM_OFF` |

`pins_command(value, armed, device)` writes a value of at most 100 (operation 13) and returns status 0; a larger one is
status 1 and nothing is written. The limit is a constant of the function; another limit is one batch that replaces it.
The reset entry commands 65, then 200, and prints each status and the pins: `0A1A`.

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.board.actuator.harness.xax` | `xax.board.actuator.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | `verify` accepts |

The store's own request is the request tool's; `tests/test_xax_board_actuator.py` builds its reset entry for the board,
runs it under QEMU with the values 100 (written), 101, 2^31 and 2^32 - 1 (refused) and 0, and checks the rejections: a
command in the wrong state, a return that keeps the pins armed or the transmitter claimed, and the operations of both
contracts on another target.

Limits: the hardware side is trusted; QEMU's PL011 and PL061 stand for it, and no actuator hardware has run it. The limit
holds only for a program that commands through `pins_command`. A state is not tied to one claim: a program that claims
twice holds two, and an armed state disarmed through one leaves the other's writes to input pins without effect. A trap,
fault, hang or power loss runs no disarm; operation 20 takes no state, so a program can also power the board off while
the pins are armed. No type carries a unit: the limit is a bound on the number. A program that declares its own package over the same addresses gets none of
this.

## `xax.budget`

Limits for steps, heap bytes and output bytes on Linux x86-64, for programs that declare `xax-budget-v1`
([ADR-547 amendment 1](../../XAX_DECISIONS.md#adr-547-amendment-1--the-budget-profile-issue-358-rows-10-and-34-release-0062-2026-12-31)). Guarantee: the profile's verifier rules and this library, which
the compiler pins by the identity of its graphs.

| Export | Parameters after `(state pointer, state view, memory)` | Effect |
|---|---|---|
| `start` | `(process)` only; gives the state triple | reads three little-endian `u64` limits from descriptor 3, closes it, installs a seccomp filter |
| `step` | `process` | takes one step; status 120 when none is left |
| `block` | `process` | gives a zeroed 64 KiB heap view; status 121 when the heap limit is short |
| `release` | block triple, `process` | unmaps the block and gives its bytes back |
| `write` | block triple, `n`, `process` | writes `n` (at most 65,536) bytes to descriptor 1; status 122 when the output limit is short |
| `exit` | `status` (32 bits), `process` | ends the program; a status whose low byte is 120 to 123 traps instead |

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| (not committed) | `xax.budget.allow.batch` on `xax.sandbox.seccomp.xax` | the template | the sandbox instance that allows `write`, `mmap` and `munmap` |
| `xax.budget.xax` | `xax.budget.batch` on that instance | the instance | verify accepts |

The compiler holds the graph identities of `xax.budget.xax`: a change of the store needs a new driver batch.
`tests/test_native_budget.py` builds and runs programs with it.
