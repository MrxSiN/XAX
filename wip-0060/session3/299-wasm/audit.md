# Issue #299 audit (native Wasm lowering, base driver root f408969b)

jsonmin (benchmarks/jsonmin.py) needs: constant, add/sub/mul.wrap, int.compare, bit.and (bits1 too), bit.or, udiv,
urem, int.truncate, int.zero.extend, rotate.right (bits64 by 32), checked.load/store.bits.le on byte views,
store/load.bits.le, address.offset, pointer.cast/address/rebase, heap.view, stack.alloc/end (entry only),
call.direct, call.group.member (value/array/object recursion, no stack slots), call.foreign, two 16 MiB buffers.

Native Wasm family today (EXECUTED probes, S/rev-dll/c11/c1):
- A target that lists them already lowers xor, and, or, udiv, urem, truncate, zero-extend (no compiler change).
- rotate.right listed: decline, exit 2. No lowering -> step 1.
- There is no sign-extension operation (XAX_SPEC 4.2: it is a composition).
- heap.view: not lowered. A pointer extent comes only from stack.alloc/address.offset/pointer.cast/rebase.
- A function returns at most one machine value (WASM-ABI-VALUE); jsonmin's parser returns seven values.
- Memory: static slots from byte 16, limit 65536 (WASM-STATIC-MEMORY-LIMIT), memory section `01 00 01`
  (1 page minimum, no maximum), no allocator, no shadow stack; recursion with stack slots is WASM-REENTRANT-FRAME.
- Constant data: XAX constants are bits, float and null link values only; no target emits a data section.
  Step 2 therefore has nothing to emit.
- Widths above 64 bits decline (exit 2) for every operation in the family (pre-existing).

Steps: 1 rotate.right (done); 3 heap.view + extents + an allocation declaration + memory.grow; multi-value
returns; 4 jsonmin. jsonmin does not need a shadow stack (its recursive functions have no stack slots).
