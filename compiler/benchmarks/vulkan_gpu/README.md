# A Vulkan host in XAX: a SPIR-V kernel on GPU hardware (`gpu-spirv-cuda-metal-dxil`)

`../vulkan_gpu_evidence.json` is the record. Everything here is a native batch (`docs/09_AI_PROTOCOL.md` section 16)
applied with the Windows seed `../../bootstrap/windows/xaxc-windows-x86_64.exe`; no Python, shell or C is in this
directory.

- `hash_records.batch`: the kernel. A batch on `kernel_base_request.xax` that defines a record-fingerprint function
  (16384 records of 16 words, one invocation per record, rotate/multiply mixing) and replaces the base kernel `F0`
  with it. The SPIR-V target, entry contract and bindings are the production `spirv-vulkan-compute-v1` profile.
- `kernel_base_request.xax`: the collatz kernel's SPIR-V build request (2,662 bytes). It was made with the Python
  reference constructors (`benchmarks.spirv_kernels.collatz_kernel`, `build_request`) because the native edit
  interface cannot give a request a non-Windows target (`replace` takes a function). Only its target, package and
  profile are used.
- `vkhost.batch`: the host. A batch on `../../integration/windows_helpers/hash_request.xax` (root `7afd44ec...`) that
  supplies 29 `vulkan-1.dll` declarations, `RtlMoveMemory`, two `VirtualFree` forms and a `WriteFile` form as
  objects (`win64-c`; handles, sizes and struct addresses are `bits64`/`bits32`, structs are built with checked
  stores into one 1.1 MiB view, addresses come from `pointer_address`), and replaces the BLAKE3 host's entry `F1`.
  It reads the SPIR-V module from standard input, generates the input words (LCG, `x = x * 1664525 + 1013904223`
  from 12345), selects physical device index 0, runs the dispatch and writes 67,584 bytes to standard output:
  `VkPhysicalDeviceProperties` (824 bytes), the kernel's trap-status word at offset 0x400 and the 16384 result
  words at 0x800. The exit status is the OR of every `VkResult` (2 to 6: a checked step failed).
- `vkhost_device1.batch`: two `const` edits of the host store (`N81` and `N87`): device index 1.

## Run (Windows 11, PowerShell, from this directory)

```text
$x = ..\..\bootstrap\windows\xaxc-windows-x86_64.exe
& $x edit kernel_base_request.xax hash_records.batch k.xax ; & $x verify k.xax k.diag
& $x resolve k.xax ks.xax ; & $x build ks.xax hash.spv k.prov              # 3,784 bytes
& $x edit ..\..\integration\windows_helpers\hash_request.xax vkhost.batch h.xax ; & $x verify h.xax h.diag
& $x resolve h.xax hs.xax ; & $x build hs.xax vkhost0.exe h.prov           # 6,656 bytes, device index 0
& $x edit h.xax vkhost_device1.batch h1.xax ; & $x resolve h1.xax h1s.xax ; & $x build h1s.xax vkhost1.exe h1.prov
Start-Process .\vkhost0.exe -RedirectStandardInput hash.spv -RedirectStandardOutput out0.bin -Wait -NoNewWindow
```

Use `Start-Process` redirection: with `cmd /c "x.exe < f > g"` the existing BLAKE3 host also fails here (exit -1).

## Check

The results at 0x800 must equal this CPU computation (32-bit wrap; `rotr` is rotate right):

```text
x = 12345 ; word[j] = (x = x * 1664525 + 1013904223)             for j in 0 .. 262143
h = 0x811C9DC5 ; for w in word[16r .. 16r+15]: h = rotr(h ^ w, 13) * 0x85EBCA6B + 0xC2B2AE35
out[r] = (h ^= rotr(h, 16) ; h *= 0x27D4EB2F ; h ^ rotr(h, 15))   for r in 0 .. 16383
```

The SHA-256 of the 65,536 result bytes is `1b7baa11...604fe` (`../vulkan_gpu_evidence.json`). On 2026-11-13 both the
RTX 3060 Laptop GPU (index 1) and the AMD Radeon iGPU (index 0) matched it, 3 runs each. A one-constant native edit
of the kernel (`const N11 3266489910`) makes 16383 records differ, so the check can fail.

## `vkbench`: the timing host (XAX_BENCHMARKS.md 15.0g)

`vkhost.batch` above is unchanged. The benchmark declared in
[XAX_BENCHMARKS.md §15.0g](../../../XAX_BENCHMARKS.md#150g-gpu-fingerprint-kernel-xax-against-glslang-and-dxc-on-two-devices-declared-2026-12-24-issue-301-not-run)
uses these files; its commands and the link to its result are there.

- `vkbench.batch`: the host, on the same base as `vkhost.batch`. It reads up to 65,535 bytes of five concatenated SPIR-V
  modules from standard input and splits them at the magic word; creates a query pool, five pipelines and five
  descriptor sets (one output and one status buffer for each arm, one shared input); records one command buffer for each
  rotation of the arms; runs 256 warm-up and 31 timed rounds; checks every arm's output; writes the report; and destroys
  every Vulkan object it created. On a failed step it ends without destroying them.
  Since 2026-12-25 each timestamp pair covers 256 dispatches of the arm, with a compute-to-compute barrier between
  them, because one dispatch took five ticks of the RTX 3060's 1.024 µs timestamp clock. Divide a sample by 256 for one
  dispatch. XAX_BENCHMARKS.md 15.49 used the one-dispatch host of commit `cc1628a0`.
- `vkbench_device1.batch`: one `const` edit of the host store: device index 1.
- `null_kernel.batch`: the kernel's bindings and launch adapter with an empty body (the null arm).
- `hash_records.comp`, `hash_records.hlsl`: the baseline arms. They are GLSL and HLSL because they stand for the vendor
  toolchains the XAX kernel is compared with.

Exit status: 0 every output correct; 2 the input or the report; 3 instance or device; 4 queue family, timestamps or
logical device; 5 creating an object; 6 recording or running; 7 an arm's output or status word is wrong (the report is
still written, with the arm's bit set in `wrong`).

Report, 364,544 bytes, little-endian:

| Offset | Content |
|---|---|
| 0 | 32-bit words: magic `0x42475858`, arms (5), warm-up rounds, timed rounds, device index, memory type index, `timestampValidBits`, device count, `wrong` (bit `a`: arm `a`) |
| 40 | five 32-bit module sizes, in bundle order; then at 60 the memory type's property flags |
| 64 | `VkPhysicalDeviceProperties` (824 bytes; `limits.timestampPeriod` is at 720) |
| 888 | `VkQueueFamilyProperties` of family 0 |
| 2048 | for each of the 287 rounds, five pairs of 64-bit ticks (start, end), by slot; round `k`, slot `s` is arm `(s + k) mod 5` |
| 32768 | five 32-bit status words |
| 36864 | the five 65,536-byte outputs, in bundle order |

The batch was composed with a scratch node-numbering script (not committed), as `vkhost.batch` was with a typing aid.

### Evidence

EXECUTED 2026-12-24, Windows 11 Pro 10.0.26300, correctness only:

- Compiler: the `release/0060` driver built by the 0059 Windows seed (SHA-256 `e0b09258…`). The seed itself builds the
  same host executable (11,776 bytes, `6d081e4b…`), and `vkbench_device1.batch` gives `eda3c3b4…`.
- Modules, all accepted by `spirv-val --target-env vulkan1.1` (NDK 28.2 SPIRV-Tools 2022.4): `xax` 3,484 bytes
  `5b8d37ab…`; `c-glslang` (glslang 16.7.0) 2,848 `7af79d6c…`; `c-glslang_opt` 1,952 `dc92e4f9…`; `dxc` (1.10.2611.19)
  1,784 `4936b004…`; `null` 784 `170bf9fd…`.
- RTX 3060 Laptop GPU and AMD Radeon integrated GPU: exit 0, with and without implicit layers. The four kernel outputs
  equal a CPU computation written separately in scratch Python (SHA-256 `1b7baa11…`), the null output is zero, the
  status words are 0, and both devices chose memory flags 7.
- Controls on the RTX 3060: a one-constant mutation of the XAX kernel in the first or third slot, a working kernel in
  the null slot and the null module in the first slot each exit 7 with that arm's bit; empty input and four modules
  exit 2.

NOT RUN: any timing (no timestamp value is reported or used), Vulkan validation layers (not installed), so object
destruction is checked only by the run ending with status 0.

EXECUTED 2026-12-25, the 256-dispatch host, Windows 11 Pro 10.0.26300, correctness only: built with the Windows seed
(11,776 bytes, device 0 `2218762c…`, device 1 `ebb5fb5b…`), exit 0 on both devices, so every arm's output and status
word passed the host's check. The arms were the seed's `xax`, three scratch GLSL variants built with glslang, and `null`.
