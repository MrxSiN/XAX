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
