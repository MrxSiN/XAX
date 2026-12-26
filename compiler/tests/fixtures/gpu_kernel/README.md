# GPU kernel fixtures (`spirv-vulkan-compute-v1`)

The kernel part of the GPU subset of
[ADR-493](../../../../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23).
Each file is a batch (`docs/09_AI_PROTOCOL.md` section 16) on `benchmarks/vulkan_gpu/kernel_base_request.xax`
(parent root `e6892316…`) that replaces its kernel. The rules are those of
[`XAX_SPEC.md` section 21.9f](../../../../XAX_SPEC.md#219f-spir-v-compute-for-vulkan).

| Batch | Kernel | `xaxc verify` | `xaxc build` |
|---|---|---|---|
| `accept.batch` | `x[i] = x[i] * 3 + 1` | accepts | exit 0, a SPIR-V module |
| `race.batch` | every invocation writes `x[0]` | accepts | exit 1, `SPIRV-KERNEL-OWN-ELEMENT` |
| `map.batch` | `out[i] = in[i] * 2654435761 + i`, two views | accepts | exit 0, a SPIR-V module |
| `stride.batch` | the same, reading `in[2 * i]`: a failed checked access at run time from `i` = 8192 | accepts | exit 0, a SPIR-V module |
| `entry.batch` | one parameter more than the view triples | accepts | exit 1, `SPIRV-KERNEL-ENTRY-CONTRACT` |

`tests/test_xax_gpu_kernel_fixtures.py` runs `accept`, `race` and `entry` with the pinned Linux seed. The two
rejections come from the build, not from `verify`. `map` and `stride` are the kernels of the device runs of
[`xax.gpu.launch`](../../../stdlib/README.md#xaxgpulaunch); `tests/test_xax_gpu_launch.py` builds them.
