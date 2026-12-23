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
| `entry.batch` | one parameter more than the view triples | accepts | exit 1, `SPIRV-KERNEL-ENTRY-CONTRACT` |

`tests/test_xax_gpu_kernel_fixtures.py` runs them with the pinned Linux seed. The two rejections come from the build,
not from `verify`.

These fixtures do not make the GPU row of [`docs/SAFETY_SCOPE.md`](../../../../docs/SAFETY_SCOPE.md) covered. ADR-493
also needs a XAX launch library with fixtures and a run on a physical device, and neither exists. No module here ran on
a GPU, and `spirv-val` was not run.
