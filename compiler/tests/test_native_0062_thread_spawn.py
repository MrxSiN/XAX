"""ADR-545: a foreign call starts a thread with one moved heap view and another one joins it.

The reference verifier has neither these rules nor operations 79 to 95, so the build requests are written without it; the
compiler under test is ``$XAXC``, else the pinned Linux seed. A seed of a release before 0062 does not have the rules, so
without ``XAXC`` the test is not run until such a seed is pinned. Accepted programs are built and run: the Linux image
here, the Windows image when this Linux can start Windows programs (WSL)."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import xax_build
from xax_compiler import (
    ForeignAllocatorContract, ForeignDeallocatorContract, Kind, Operation, Permission, ResourceFlags, bits_type, call_contract, float_type, FloatFormat, SemanticObject,
    foreign_function_symbol, function_pointer_type, heap_view_type, call_interface_type, call_interface_pointer_type, lend_entry_code_type, lend_entry_pointer_type, opaque_type, OpaqueKind, array_type, link_type, sum_type, tuple_type, object_with_refs, opaque_identity_type, pointer_type,
    resource_type, stack_owner_type, write_store, x86_64_linux_dynamic_exec_target, x86_64_windows_pe_target,
    aarch64_linux_exec_target, x86_64_linux_exec_target,
)
from xax_graph_builder import GraphBuilder
from xax_linux import linux_api
from xax_platform import win32_kernel32_api
from xax_selfhost_diagnostics import decode_record

BOOTSTRAP = Path(__file__).resolve().parents[1] / "bootstrap"

B32, B64 = bits_type(32), bits_type(64)
F64 = float_type(FloatFormat.BINARY64)
SUB_CHECKED_U, ADD_CHECKED_U = 81, 79  # ADR-498: operations the reference vocabulary does not name
COUNT = 16
EXTENT = 8 * COUNT
BOUNDED_STACK = SemanticObject.create(Kind.TARGET, bytes([20]) + b"xax-bounded-stack-v1")  # ADR-499
ELEMENTS = pointer_type(B64, Permission.READ_WRITE, 8, space=2)
FLOATS = pointer_type(F64, Permission.READ_WRITE, 8, space=2)
POINTERS = pointer_type(ELEMENTS, Permission.READ_WRITE, 8, space=2)  # a view that holds pointers must not cross
SECRET = SemanticObject.create(Kind.TYPE, bytes([12]) + B64.body[1:], (B64.cid,))  # secret<bits<64>> (form 12)
SECRETS = pointer_type(SECRET, Permission.READ_WRITE, 8, space=2)  # nor one of secret memory
VIEW = heap_view_type(EXTENT)
RAW_VIEW = heap_view_type(EXTENT, initialized=False)
OTHER_VIEW = heap_view_type(2 * EXTENT)
SLOT = pointer_type(B64, Permission.READ_WRITE, 8)
OWNER = stack_owner_type()
THREAD = resource_type(0x104, 1, flags=ResourceFlags.CONTRACT_OWNED)
PREFIX = b"code-entry:thread-v1:"
FOREVER = 0xFFFFFFFF
# thread k writes element i = (i + 1) * SCALE[k]; the run sums both views and exits with the sum mod 251
SCALE = (3, 5)
STATUS = sum((i + 1) * s for s in SCALE for i in range(COUNT)) % 251


def thread_entry_type(view_pointer=ELEMENTS, view=VIEW):
    code = opaque_identity_type(PREFIX + view_pointer.cid + view.cid)
    return code, pointer_type(code, Permission.READ, 8)


class Program:
    """Two heap views, one thread for each; ``main`` joins both, sums them and exits with the sum."""

    def __init__(self, windows, breach=None):
        self.windows, self.breach = windows, breach
        self.target = x86_64_windows_pe_target() if windows else x86_64_linux_dynamic_exec_target()
        if windows:
            self.api = win32_kernel32_api()
            self.memory, self.process = self.api.memory_effect, self.api.process_effect
            self.heap, self.raw = self.api.heap_resource, self.api.heap_ptr_rw
            self.alloc, self.exit = self.api.virtual_alloc, self.api.exit_process
        else:
            self.api = linux_api()
            self.memory, self.process = self.api.memory_effect, self.api.process_effect
            self.heap, self.raw = self.api.heap_owner, self.api.bytes_rw
            self.alloc, self.exit = self.api.mmap_anonymous, self.api.exit_group
        self.extra = []
        self.more = ()  # the types of further spawn operands
        self.members = []  # further module members: functions that nothing calls
        self.ends = []  # storage that such an operand needed, ended at the end of main

    def keep(self, *objects):
        self.extra.extend(objects)
        return objects[0]

    def symbol(self, name, inputs, outputs, deallocator=None, allocator=None):
        library, abi = (b"kernel32.dll", b"win64-c") if self.windows else (b"libc.so.6", b"sysv-x86_64-c")
        return self.keep(foreign_function_symbol(library, name, inputs, outputs, abi=abi, deallocator=deallocator, allocator=allocator))

    # -- the thread function ---------------------------------------------------------------------------------
    def fill(self, scale, pointer=ELEMENTS, view=VIEW, shape=None, nap=False):
        """``(pointer, view, memory) -> (pointer, view, memory)``: element i becomes (i + 1) * scale."""
        m = self.memory
        g = GraphBuilder()
        extra = (B64,) if shape == "scalar" else ()
        start = g.block(*extra, pointer, view, m)
        base, token, memory = start.params[len(extra):]
        if nap:  # longer than the join of the "timeout" program waits
            declared = self.symbol(b"Sleep", (B32,), ())
            start.op(Operation.CALL_FOREIGN, (start.const(B32, 1000),), (), entity=declared)
        if shape in ("nested", "nested_first", "nested_unjoined"):
            start, base, token, memory = self.nested(g, start, scale, base, token, memory, shape)
        elif shape == "swap":
            base, token, memory = self.swapped(start, base, token, memory)
        elif pointer == ELEMENTS:
            for i in range(COUNT):
                at = base if not i else start.op1(Operation.ADDRESS_OFFSET, (base,), pointer, attributes=(8 * i,))
                memory = start.op1(Operation.STORE_BITS_LE, (at, start.const(B64, (i + 1) * scale), memory), m, attributes=(8, 8))
        start.ret(base, token, memory)
        function = g.function((*extra, pointer, view, m), (pointer, view, m))
        self.keep(function, *g.objects.values())
        return function

    def release(self, block, pointer, token, memory):
        """The release of one heap view; returns the memory effect that is left."""
        if self.windows:
            free = self.keep(self.api.virtual_free_view(VIEW, ELEMENTS))
            args = (pointer, block.const(B64, 0), block.const(B32, 0x8000), token, memory)
            return block.op(Operation.CALL_FOREIGN, args, (B32, self.memory), entity=free)[1]
        free = self.keep(self.api.munmap_view(ELEMENTS, EXTENT))
        return block.op(Operation.CALL_FOREIGN, (pointer, token, memory), (B64, self.memory), entity=free)[1]

    def mapping(self, block, memory):
        if self.windows:
            args = (block.const(B64, 0), block.const(B64, EXTENT), block.const(B32, 0x3000), block.const(B32, 4), memory)
        else:
            args = (block.const(B64, EXTENT), memory)
        return block.op(Operation.CALL_FOREIGN, args, (self.raw, self.heap, self.memory), entity=self.alloc)

    def swapped(self, block, base, token, memory):
        """Releases the view that the thread was given and returns a new one of the same types."""
        memory = self.release(block, base, token, memory)
        raw, owner, memory = self.mapping(block, memory)
        base, token, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (ELEMENTS, VIEW, self.memory), attributes=(EXTENT, 8))
        return base, token, memory

    def nested(self, g, block, scale, base, token, memory, shape):
        """The view this thread was given moves on to a second thread, which fills it. "nested_first" puts the node
        that the join reaches back to (the spawn, on Linux the slot address) first in its block."""
        m = self.memory
        code, kind = thread_entry_type()
        self.keep(code, kind)
        entry = block.op1(Operation.FUNCTION_ADDRESS, (), kind, entity=self.fill(scale))
        declaration = self.spawn_declaration(kind)
        first = shape == "nested_first"
        zero = block.const(B64, 0)
        zero32 = None if first else block.const(B32, 0)  # a constant cannot be passed on: it is made where it is used
        if self.windows:
            if first:
                later = g.block(kind, B64, B32, ELEMENTS, VIEW, m)
                block.br(later, entry, zero, block.const(B32, 0), base, token, memory)
                block, (entry, zero, flags, base, token, memory) = later, later.params
            else:
                flags = zero32
            handle, thread = block.op(Operation.CALL_FOREIGN, (zero, zero, entry, base, flags, zero, token, memory), (B64, THREAD), entity=declaration)
            if first:
                zero32 = block.const(B32, 0)
        else:
            slot, owner, slot_memory = block.op(Operation.STACK_ALLOC, (), (SLOT, OWNER, m), attributes=(8, 8))
            slot_memory = block.op1(Operation.STORE_BITS_LE, (slot, zero, slot_memory), m, attributes=(8, 8))
            if first:
                later = g.block(kind, B64, ELEMENTS, VIEW, m, SLOT, OWNER, m)
                block.br(later, entry, zero, base, token, memory, slot, owner, slot_memory)
                block, (entry, zero, base, token, memory, slot, owner, slot_memory) = later, later.params
            where = block.op1(Operation.POINTER_ADDRESS, (slot,), B64, attributes=(1,))
            if first:
                zero32 = block.const(B32, 0)
            status, thread, slot_memory = block.op(Operation.CALL_FOREIGN, (where, zero, entry, base, token, slot_memory, memory), (B32, THREAD, m), entity=declaration)
            block.op1(SUB_CHECKED_U, (zero32, status), B32)
            handle, slot_memory = block.op(Operation.LOAD_BITS_LE, (slot, slot_memory), (B64, m), attributes=(8, 8))
        if shape != "nested_unjoined":
            wait = block.const(B32, FOREVER)
            args = (handle, wait, thread) if self.windows else (handle, zero, thread)
            status, token, memory = block.op(Operation.CALL_FOREIGN, args, (B32, VIEW, m), entity=self.join_declaration(VIEW))
            block.op1(SUB_CHECKED_U, (zero32, status), B32)
        if not self.windows:
            block.op(Operation.STACK_END, (owner, slot_memory), ())
        return block, base, token, memory

    # -- declarations ----------------------------------------------------------------------------------------
    def spawn_declaration(self, entry, view_pointer=ELEMENTS):
        """CreateThread(0, 0, entry, view, 0, 0, view token, memory) -> (handle, thread);
        pthread_create(&slot, 0, entry, view, view token, slot memory, view memory) -> (status, thread, slot memory)."""
        m, breach = self.memory, self.breach
        if self.windows:
            inputs = [B64, B64, entry, view_pointer, B32, B64, VIEW, m]
            outputs = [B64, THREAD]
            release = (3, 6)
        else:
            inputs = [B64, B64, entry, view_pointer, VIEW, m, m]
            outputs = [B32, THREAD, m]
            release = (3, 4)
        if breach == "slot_pointer":  # pthread's out-parameter as a pointer into the stack
            inputs[0] = SLOT
        if breach == "other_pointer":  # CreateThread's thread id pointer into the other view
            inputs[5 if self.windows else 1] = ELEMENTS
        if breach == "two_threads":
            outputs.append(THREAD)
        if breach == "no_release":
            release = None
        if breach == "keeps_memory":  # the view's memory effect comes back from the spawn
            outputs.append(m)
        allocator = None
        if breach == "allocates":  # a release beside an allocator contract
            outputs += [self.raw, self.heap]
            allocator = ForeignAllocatorContract((0,), len(outputs) - 2, len(outputs) - 1, 16, False)
        if breach == "keeps_view":  # no release, and the view comes straight back
            release = None
        if breach in ("keeps_view", "keeps_token"):  # "keeps_token": the release, and a view and memory result
            outputs += [VIEW, m]
        inputs.extend(self.more)
        name = b"CreateThread" if self.windows else b"pthread_create"
        return self.symbol(name, inputs, outputs, None if release is None else ForeignDeallocatorContract(*release), allocator)

    def join_declaration(self, view):
        if self.windows:
            return self.symbol(b"WaitForSingleObject", (B64, B32, THREAD), (B32, view, self.memory))
        return self.symbol(b"pthread_join", (B64, B64, THREAD), (B32, view, self.memory))

    # -- one more spawn operand, built around memory that the spawner keeps ------------------------------------
    def other_operand(self, block, shape, pointer):
        """``pointer`` is the base of the other view, which the spawner goes on using."""
        m = self.memory
        zero = block.const(B64, 0)
        make = lambda kind, *values: block.op1(Operation.AGGREGATE_MAKE, values, self.keep(kind))
        pair = tuple_type((ELEMENTS, B64))
        if shape == "tuple":
            return pair, make(pair, pointer, zero)
        if shape == "nested":
            self.keep(pair)
            outer = tuple_type((pair, B64))
            return outer, make(outer, make(pair, pointer, zero), zero)
        if shape == "array":
            array = array_type(ELEMENTS, 1)
            return array, make(array, pointer)
        if shape == "sum":
            either = self.keep(sum_type((ELEMENTS, B64)))
            return either, block.op1(Operation.SUM_MAKE, (pointer,), either, attributes=(0,))
        if shape == "stack":
            slot, owner, memory = block.op(Operation.STACK_ALLOC, (), (SLOT, OWNER, m), attributes=(8, 8))
            self.ends.append(("stack", owner, memory))
            boxed = tuple_type((SLOT, B64))
            return boxed, make(boxed, slot, zero)
        if shape in ("link", "link_tuple"):
            link = self.keep(link_type())
            record = self.keep(tuple_type((B64, link)))
            records = self.keep(pointer_type(record, Permission.READ_WRITE, 16, space=2))
            table = self.keep(heap_view_type(64))
            args = (block.const(B64, 0), block.const(B64, 64), block.const(B32, 0x3000), block.const(B32, 4)) if self.windows else (block.const(B64, 64),)
            other = self.memories[2]
            raw, owner, memory = block.op(Operation.CALL_FOREIGN, (*args, other), (self.raw, self.heap, m), entity=self.alloc)
            first, token, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (records, table, m), attributes=(64, 16))
            self.ends.append(("records", first, records, token, memory))
            made = block.op1(Operation.LINK_MAKE, (first,), link)
            if shape == "link":
                return link, made
            boxed = tuple_type((link, B64))
            return boxed, make(boxed, made, zero)
        if shape in ("opaque_cast", "function_cast"):  # memory in the shape of a foreign handle
            if shape == "opaque_cast":
                opaque = self.keep(opaque_identity_type(b"probe:handle"))
                disguised = pointer_type(opaque, Permission.READ_WRITE, 8, space=2)
            else:
                self.keep(opaque_type(OpaqueKind.FUNCTION))
                disguised = function_pointer_type()
            return disguised, block.op1(Operation.POINTER_CAST, (pointer,), self.keep(disguised))
        if shape == "interface":  # a second code address, of a function that call.indirect can call
            g = GraphBuilder()
            body = g.block(B64)
            body.ret(*body.params)
            callee = self.keep(g.function((B64,), (B64,)))
            self.keep(*g.objects.values())
            kind = call_interface_pointer_type((B64,), (B64,))
            self.keep(call_interface_type((B64,), (B64,)))
            return kind, block.op1(Operation.FUNCTION_ADDRESS, (), self.keep(kind), entity=callee)
        if shape == "lend_entry":  # a second code address, of a lend entry over the view's types
            read = self.keep(pointer_type(B64, Permission.READ, 8, space=2))
            self.keep(lend_entry_code_type(read, VIEW), B32)
            kind = lend_entry_pointer_type(read, VIEW)
            g = GraphBuilder()
            body = g.block(read, VIEW, m)
            body.ret(body.const(B32, 0), *body.params)
            callee = self.keep(g.function((read, VIEW, m), (B32, read, VIEW, m)))
            self.keep(*g.objects.values())
            return kind, block.op1(Operation.FUNCTION_ADDRESS, (), self.keep(kind), entity=callee)
        raise ValueError(shape)

    # -- main ------------------------------------------------------------------------------------------------
    def harness(self):
        m, p, breach = self.memory, self.process, self.breach
        g = GraphBuilder()
        extra = shape_of = None
        if breach and breach.startswith("operand_"):
            shape_of = breach[len("operand_"):]
        block = g.block(p, m, m, *((m,) if shape_of and shape_of.startswith("link") else ()))
        process, *memories = block.params
        self.memories = memories
        views = []
        for k in range(2):
            if self.windows:
                args = (block.const(B64, 0), block.const(B64, EXTENT), block.const(B32, 0x3000), block.const(B32, 4), memories[k])
            else:
                args = (block.const(B64, EXTENT), memories[k])
            raw, owner, memory = block.op(Operation.CALL_FOREIGN, args, (self.raw, self.heap, m), entity=self.alloc)
            pointer_kind = ELEMENTS
            if not k and breach == "entry_secret":
                pointer_kind = self.keep(SECRETS)
                self.keep(SECRET)
            cast = None if k else {"view_cast_pointers": POINTERS, "view_cast_secret": SECRETS, "view_cast_floats": FLOATS}.get(breach)
            if cast:
                pointer_kind = self.keep(cast)
                self.keep(SECRET, F64)
            made = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (pointer_kind, VIEW, m), attributes=(EXTENT, 8))
            if cast:  # the view's elements, taken as plain bits
                made = (block.op1(Operation.POINTER_CAST, (made[0],), ELEMENTS), *made[1:])
            views.append(made)
        code, entry_type = thread_entry_type()
        self.keep(code, entry_type)
        threads = []
        for k, (pointer, token, view_memory) in enumerate(views):
            first = k == 0
            kind = entry_type
            if first and breach in ("entry_scalar", "entry_uninitialized", "entry_floats", "entry_pointers", "entry_secret"):
                shape, view_pointer, view = {"entry_scalar": ("scalar", ELEMENTS, VIEW), "entry_uninitialized": (None, ELEMENTS, RAW_VIEW),
                                             "entry_floats": (None, FLOATS, VIEW), "entry_pointers": (None, POINTERS, VIEW),
                                             "entry_secret": (None, SECRETS, VIEW)}[breach]
                code, kind = thread_entry_type(view_pointer, view)
                self.keep(code, kind, F64, view_pointer, view)
                function = self.fill(SCALE[k], view_pointer, view, shape)
            else:
                shape = breach if first and breach in ("nested", "nested_first", "nested_unjoined") else None
                if first and breach == "entry_swaps_view":
                    shape = "swap"
                function = self.fill(SCALE[k], shape=shape, nap=breach == "timeout")
            entry = block.op1(Operation.FUNCTION_ADDRESS, (), kind, entity=function)
            if first and breach == "entry_in_tuple":
                pair = self.keep(self.api_tuple(kind))
                block.op1(Operation.AGGREGATE_MAKE, (entry, block.const(B64, 0)), pair)
            if first and breach == "entry_cast":
                narrow = self.keep(pointer_type(code, Permission.READ, 4))
                block.op1(Operation.POINTER_CAST, (entry,), narrow)
            if first and breach == "entry_indirect":  # a function pointer that foreign code gave out
                callee_type = self.keep(function_pointer_type())
                self.keep(opaque_type(OpaqueKind.FUNCTION))
                lookup = self.symbol(b"GetProcAddress" if self.windows else b"dlsym", (B64,), (callee_type,))
                callee = block.op1(Operation.CALL_FOREIGN, (block.const(B64, 0),), callee_type, entity=lookup)
                contract = self.keep(call_contract((entry_type,), (), may_return=True, may_trap=True))
                block.op(Operation.CALL_INDIRECT, (callee, entry), (), entity=contract)
            if first and breach == "entry_stored":
                where_type = self.keep(pointer_type(kind, Permission.READ_WRITE, 8))
                cell, _cell_owner, cell_memory = block.op(Operation.STACK_ALLOC, (), (where_type, OWNER, m), attributes=(8, 8))
                block.op1(Operation.STORE_BITS_LE, (cell, entry, cell_memory), m, attributes=(8, 8))
            if first and breach == "entry_in_helper":  # a helper passes its parameter on through a block, then hands it out
                declared = self.symbol(b"Sleep" if self.windows else b"free", (kind,), ())
                helper_graph = GraphBuilder()
                head, tail = helper_graph.block(kind), helper_graph.block(kind)
                head.br(tail, head.params[0])
                tail.op(Operation.CALL_FOREIGN, (tail.params[0],), (), entity=declared)
                tail.ret()
                helper = self.keep(helper_graph.function((kind,), ()))
                self.keep(*helper_graph.objects.values())
                block.op(Operation.CALL_DIRECT, (entry,), (), entity=helper)
            spawn_pointer, spawn_token = pointer, token
            if first and breach == "interior":
                spawn_pointer = block.op1(Operation.ADDRESS_OFFSET, (pointer,), ELEMENTS, attributes=(8,))
            if first and breach == "other_token":
                spawn_token = views[1][1]
            more = ()
            if first and shape_of == "view":  # the other view itself: its token and its base pointer
                self.more, more = (VIEW, ELEMENTS), (views[1][1], views[1][0])
            elif first and shape_of == "entry":  # the entry a second time
                self.more, more = (kind,), (entry,)
            elif first and shape_of:
                added, value = self.other_operand(block, shape_of, views[1][0])
                self.more, more = (self.keep(added),), (value,)
            declaration = self.spawn_declaration(kind, SECRETS if first and breach == "entry_secret" else ELEMENTS)
            self.more = ()
            outputs = [B64 if self.windows else B32, THREAD]
            if not self.windows:
                outputs.append(m)
            if breach == "two_threads":
                outputs.append(THREAD)
            if first and breach in ("keeps_view", "keeps_token"):
                outputs += [VIEW, m]
            if first and breach == "keeps_memory":
                outputs.append(m)
            if first and breach == "allocates":
                outputs += [self.raw, self.heap]
            zero, nothing = block.const(B64, 0), block.const(B32, 0)  # made first: the check is the node after the spawn
            if self.windows:
                identity = views[1][0] if breach == "other_pointer" else zero
                out = block.op(Operation.CALL_FOREIGN, (zero, zero, entry, spawn_pointer, block.const(B32, 0), identity, spawn_token, view_memory, *more),
                               outputs, entity=declaration)
                handle = None
            else:
                slot, slot_owner, slot_memory = block.op(Operation.STACK_ALLOC, (), (SLOT, OWNER, m), attributes=(8, 8))
                slot_memory = block.op1(Operation.STORE_BITS_LE, (slot, zero, slot_memory), m, attributes=(8, 8))
                where = slot if breach == "slot_pointer" else block.op1(Operation.POINTER_ADDRESS, (slot,), B64, attributes=(1,))
                attributes = views[1][0] if breach == "other_pointer" else zero
                if first and breach == "handle_before_spawn":
                    early, slot_memory = block.op(Operation.LOAD_BITS_LE, (slot, slot_memory), (B64, m), attributes=(8, 8))
                out = block.op(Operation.CALL_FOREIGN, (where, attributes, entry, spawn_pointer, spawn_token, slot_memory, view_memory, *more),
                               outputs, entity=declaration)
                if not (first and breach == "spawn_unchecked"):
                    block.op1(SUB_CHECKED_U, (nothing, out[0]), B32)
                slot_memory = out[2]
                if first and breach == "handle_before_spawn":
                    handle = early
                else:
                    if first and breach == "handle_copied_first":
                        _copy, slot_memory = block.op(Operation.LOAD_BITS_LE, (slot, slot_memory), (B64, m), attributes=(8, 8))
                    handle, slot_memory = block.op(Operation.LOAD_BITS_LE, (slot, slot_memory), (B64, m), attributes=(8, 8))
                if first and breach in ("handle_copied", "handle_copied_first"):  # the slot read twice
                    if breach == "handle_copied":
                        _copy, slot_memory = block.op(Operation.LOAD_BITS_LE, (slot, slot_memory), (B64, m), attributes=(8, 8))
                    block.op(Operation.CALL_FOREIGN, (_copy,), (B32,), entity=self.symbol(b"pthread_detach", (B64,), (B32,)))
                threads_slot = (slot, slot_owner, slot_memory)
            if first and breach == "second_spawn":
                again = (zero, zero, entry, spawn_pointer, block.const(B32, 0), zero, spawn_token, view_memory) if self.windows else (
                    where, attributes, entry, spawn_pointer, spawn_token, slot_memory, view_memory)
                block.op(Operation.CALL_FOREIGN, again, outputs, entity=declaration)
            threads.append((pointer, out[1], out[0] if self.windows else handle, None if self.windows else threads_slot))
            if first and breach == "access_while_moved":
                block.op(Operation.LOAD_BITS_LE, (pointer, view_memory), (B64, m), attributes=(8, 8))
            if first and breach == "pointer_while_moved":
                declared = self.symbol(b"Sleep" if self.windows else b"free", (ELEMENTS,), ())
                block.op(Operation.CALL_FOREIGN, (pointer,), (), entity=declared)
            if first and breach == "other_view_used":  # accepted: a different storage stays usable while a thread runs
                other, _token, other_memory = views[1]
                views[1] = (other, _token, block.op1(Operation.STORE_BITS_LE, (other, block.const(B64, 7), other_memory), m, attributes=(8, 8)))
        if breach == "join_other_block":
            later = g.block(p, B64, THREAD, B64, THREAD, ELEMENTS, ELEMENTS)
            (first, t0, h0, _), (second, t1, h1, _) = threads
            block.br(later, process, h0, t0, h1, t1, first, second)
            block = later
            process, h0, t0, h1, t1, first, second = later.params
            threads = [(first, t0, h0, None), (second, t1, h1, None)]
        back = []
        for k, (pointer, thread, handle, slot) in enumerate(threads):
            first = k == 0
            view = OTHER_VIEW if first and breach == "join_other_view" else VIEW
            declaration = self.join_declaration(view)
            if first and breach == "other_handle":
                handle = threads[1][2]
            if first and breach == "constant_handle":
                handle = block.const(B64, 1)
            if first and breach == "other_slot":  # the other spawn's slot, loaded again
                slot_pointer, owner, memory = threads[1][3]
                handle, memory = block.op(Operation.LOAD_BITS_LE, (slot_pointer, memory), (B64, m), attributes=(8, 8))
                threads[1] = (*threads[1][:3], (slot_pointer, owner, memory))
            if k == 1 and breach == "no_join":
                continue
            if first and breach in ("handle_closed", "handle_detached"):  # the handle value goes to other foreign code
                name = b"CloseHandle" if self.windows else b"pthread_detach"
                block.op(Operation.CALL_FOREIGN, (handle,), (B32,), entity=self.symbol(name, (B64,), (B32,)))
            if first and breach == "handle_kept":
                block.op1(Operation.AGGREGATE_MAKE, (handle, block.const(B64, 0)), self.keep(tuple_type((B64, B64))))
            wait = block.const(B32, 0 if breach == "timeout" else FOREVER)
            args = (handle, wait, thread) if self.windows else (handle, block.const(B64, 0), thread)
            zero32, one32 = block.const(B32, 0), block.const(B32, 1)
            status, token, view_memory = block.op(Operation.CALL_FOREIGN, args, (B32, view, m), entity=declaration)
            if first and breach == "load_before_check":
                block.op(Operation.LOAD_BITS_LE, (pointer, view_memory), (B64, m), attributes=(8, 8))
            if not (first and breach == "unchecked"):
                minuend = one32 if first and breach == "check_one" else zero32
                checked = zero32 if first and breach == "check_constant" else status
                operation = ADD_CHECKED_U if first and breach == "check_add" else SUB_CHECKED_U
                block.op1(operation, (minuend, checked), B32)
            if first and breach == "handle_closed_late":  # accepted: after its join the handle is the program's
                block.op(Operation.CALL_FOREIGN, (handle,), (B32,), entity=self.symbol(b"CloseHandle", (B64,), (B32,)))
            if first and breach == "double_join":
                block.op(Operation.CALL_FOREIGN, args, (B32, view, m), entity=declaration)
            back.append((pointer, token, view_memory))
        total = block.const(B64, 0)
        summed = []
        for k, (pointer, token, view_memory) in enumerate(back):
            for i in range(0 if not k and breach == "entry_secret" else COUNT):  # a secret is not summed
                at = pointer if not i else block.op1(Operation.ADDRESS_OFFSET, (pointer,), ELEMENTS, attributes=(8 * i,))
                value, view_memory = block.op(Operation.LOAD_BITS_LE, (at, view_memory), (B64, m), attributes=(8, 8))
                total = block.op1(Operation.ADD_WRAP, (total, value), B64)
            summed.append((pointer, token, view_memory))
        ended = []
        for k, (pointer, token, view_memory) in enumerate(summed):
            released = SECRETS if not k and breach == "entry_secret" else ELEMENTS
            if self.windows:
                free = self.keep(self.api.virtual_free_view(VIEW, released))
                args = (pointer, block.const(B64, 0), block.const(B32, 0x8000), token, view_memory)
                ended.append(block.op(Operation.CALL_FOREIGN, args, (B32, m), entity=free)[1])
            else:
                free = self.keep(self.api.munmap_view(released, EXTENT))
                ended.append(block.op(Operation.CALL_FOREIGN, (pointer, token, view_memory), (B64, m), entity=free)[1])
        for kind, *what in self.ends:
            if kind == "stack":
                block.op(Operation.STACK_END, tuple(what), ())
                continue
            pointer, records, token, view_memory = what
            if self.windows:
                free = self.keep(self.api.virtual_free_view(heap_view_type(64), records))
                args = (pointer, block.const(B64, 0), block.const(B32, 0x8000), token, view_memory)
                ended.append(block.op(Operation.CALL_FOREIGN, args, (B32, m), entity=free)[1])
            else:
                free = self.keep(self.api.munmap_view(records, 64))
                ended.append(block.op(Operation.CALL_FOREIGN, (pointer, token, view_memory), (B64, m), entity=free)[1])
        for thread in threads:
            if thread[3] is not None:
                _slot, owner, memory = thread[3]
                block.op(Operation.STACK_END, (owner, memory), ())
        status = block.op1(Operation.INT_TRUNCATE, (block.op1(Operation.UREM, (total, block.const(B64, 251)), B64),), B32)
        process = block.op1(Operation.CALL_FOREIGN, (status, process), p, entity=self.exit)
        block.ret(process, *ended)
        entry = g.function((p, m, m), (p, *(m for _ in ended)))
        types = (bits_type(8), p, m, self.heap, self.raw, ELEMENTS, VIEW, SLOT, OWNER, THREAD, B32, B64, self.alloc, self.exit)
        return entry, (*types, *self.extra, *g.objects.values(), entry)

    def api_tuple(self, kind):
        from xax_compiler import tuple_type

        return tuple_type((kind, B64))

    def store(self) -> bytes:
        """The build request: what ``verify``, ``resolve`` and ``build`` take."""
        entry, objects = self.harness()
        with mock.patch.object(xax_build, "verify_object", lambda *a, **k: None), mock.patch.object(xax_build, "verify_store", lambda *a, **k: None):
            carriers = (*((BOUNDED_STACK,) if self.breach == "bounded_stack" else ()), *self.members)
            module = object_with_refs(Kind.MODULE, (entry, *carriers))
            app = xax_build.package(b"app", (module,), build_entries=((b"image", entry),))
            profile = xax_build.build_profile()
            request = xax_build.build_request(app, b"image", self.target, profile)
            available = {item.cid: item for item in (*objects, *carriers, entry, self.target, module, app, profile, request)}
            reachable, pending = {}, [request.cid]
            while pending:
                cid = pending.pop()
                if cid not in reachable:
                    reachable[cid] = available[cid]
                    pending.extend(reachable[cid].references)
            return write_store(request.cid, tuple(reachable.values()))


ACCEPTED = (None, "other_view_used", "nested", "nested_first")
CONTRACT, INTERFACE, SEND = "THREAD-SPAWN-CONTRACT", "THREAD-ENTRY-INTERFACE", "THREAD-SEND"
JOIN, TRAPS, USE = "THREAD-JOIN-RETURNS", "THREAD-JOIN-TRAPS", "THREAD-ENTRY-USE"
STARTED = "THREAD-SPAWN-TRAPS"
# breach -> the rule that rejects it, on both platforms
REJECTED = {
    "entry_scalar": INTERFACE, "entry_uninitialized": INTERFACE, "entry_floats": SEND, "entry_pointers": SEND, "entry_secret": "SECRET-CALL", "entry_stored": USE, "entry_in_helper": CONTRACT,
    "second_spawn": "MEMORY-LIFETIME-LIVE", "keeps_token": "FOREIGN-CALL-CONTRACT", "nested_unjoined": "HEAP-VIEW-RETURN-WHOLE",
    "no_release": CONTRACT, "allocates": CONTRACT, "keeps_view": CONTRACT, "two_threads": CONTRACT, "other_pointer": CONTRACT,
    "interior": "HEAP-DEALLOCATE-VIEW-BASE", "other_token": "HEAP-DEALLOCATE-VIEW-BASE",
    "entry_in_tuple": USE, "entry_cast": USE, "entry_indirect": USE,
    "access_while_moved": "MEMORY-LIFETIME-LIVE", "pointer_while_moved": "MEMORY-LIFETIME-LIVE",
    "join_other_block": JOIN, "join_other_view": JOIN, "other_handle": JOIN, "constant_handle": JOIN,
    "no_join": "RESOURCE-LINEAR-CONTINUATION",
    "unchecked": TRAPS, "load_before_check": TRAPS, "check_one": TRAPS, "check_constant": TRAPS, "check_add": TRAPS,
    "handle_kept": JOIN,
    # the join gives back the view of the spawn, so the thread function must return the view that it was given
    "entry_swaps_view": "HEAP-VIEW-RETURN-ORDER",
    # a view of another element type taken as plain bits; a second join (its handle was already taken)
    "view_cast_secret": "SECRET-MEMORY", "double_join": JOIN,
    # under a bounded stack these declarations state no stack need (ADR-547); no address either, see below
    "bounded_stack": "STACK-BOUND-FOREIGN",
}
# one more spawn operand around memory that the spawner keeps
OPERANDS = ("view", "entry", "interface", "tuple", "nested", "array", "sum", "stack", "link", "link_tuple", "opaque_cast", "function_cast")
# A cast cannot give memory the type of a foreign handle, or a view of pointers or floats the type of plain integer
# bits: the verifier declines the store (no verdict, no artifact).
DECLINED = ("operand_opaque_cast", "operand_function_cast", "view_cast_pointers", "view_cast_floats")
REJECTED.update({f"operand_{shape}": CONTRACT for shape in OPERANDS if f"operand_{shape}" not in DECLINED})
WINDOWS_ONLY = {"handle_closed": JOIN}
LINUX_ONLY = {"operand_lend_entry": CONTRACT, "handle_detached": JOIN, "slot_pointer": CONTRACT, "handle_before_spawn": JOIN, "other_slot": JOIN, "handle_copied": JOIN, "handle_copied_first": JOIN, "spawn_unchecked": STARTED, "keeps_memory": "FOREIGN-CALL-CONTRACT"}


def cases():
    for windows in (False, True):
        prefix = "windows" if windows else "linux"
        for breach in ACCEPTED:
            yield f"{prefix}-{breach or 'two_threads_run'}", windows, breach, None
        for breach, rule in {**REJECTED, **(WINDOWS_ONLY if windows else LINUX_ONLY)}.items():
            yield f"{prefix}-{breach}", windows, breach, rule
        for breach in DECLINED:
            yield f"{prefix}-{breach}", windows, breach, DECLINED
    yield "windows-handle_closed_late", True, "handle_closed_late", None
    yield "windows-timeout", True, "timeout", None  # verifies; the join's check stops the process


class EntryAddress(Program):
    """``main`` only takes the address of a thread function, for a target of the caller's choice."""

    def __init__(self, target):
        super().__init__(False)
        self.target = target

    def harness(self):
        m, p = self.memory, self.process
        g = GraphBuilder()
        block = g.block(p, m)
        code, kind = thread_entry_type()
        self.keep(code, kind)
        block.op1(Operation.FUNCTION_ADDRESS, (), kind, entity=self.fill(SCALE[0]))
        block.ret(*block.params)
        entry = g.function((p, m), (p, m))
        return entry, (bits_type(8), p, m, ELEMENTS, VIEW, B64, *self.extra, *g.objects.values(), entry)


def compiler():
    given = os.environ.get("XAXC")
    pinned = [line.split()[1] for line in (BOOTSTRAP / "RELEASES").read_text().splitlines() if line.startswith("validated ")]
    if not given and int(pinned[-1].split("-")[0]) < 62:
        raise unittest.SkipTest("NOT RUN: the pinned seed predates release 0062; set XAXC to a compiler with the rules")
    return given or str(BOOTSTRAP / "seed/xaxc-linux-x86_64")


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class ThreadSpawn(unittest.TestCase):
    def test_verdicts_and_runs(self):
        xaxc = compiler()
        only = os.environ.get("THREAD_CASES")
        with tempfile.TemporaryDirectory() as directory:
            for name, windows, breach, rule in cases():
                if only and only not in name:
                    continue
                with self.subTest(name):
                    store, record = Path(directory) / f"{name}.xax", Path(directory) / f"{name}.rec"
                    store.write_bytes(Program(windows, breach).store())
                    snapshot = Path(directory) / f"{name}.res"
                    if rule == DECLINED:
                        done = subprocess.run([xaxc, "verify", store, record], timeout=600, check=False)
                        self.assertEqual((done.returncode, record.exists()), (2, False))
                    elif rule is None:
                        done = subprocess.run([xaxc, "resolve", store, snapshot], timeout=600, check=False)
                        self.assertEqual(done.returncode, 0, "resolve")
                        image = Path(directory) / (f"{name}.exe" if windows else name)
                        done = subprocess.run([xaxc, "build", snapshot, image, Path(directory) / f"{name}.prov"], timeout=600, check=False)
                        self.assertEqual(done.returncode, 0, "build")
                        self.run_image(image, windows, breach)
                    else:
                        done = subprocess.run([xaxc, "verify", store, record], timeout=600, check=False)
                        data = record.read_bytes() if record.exists() else b""
                        words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
                        self.assertEqual((done.returncode, decode_record(words).rule if words else None), (1, rule))

    def test_target_without_a_thread_start(self):
        """Only Linux and Windows x86-64 have a thread entry: an AArch64 build rejects it by name and writes no image."""
        xaxc = compiler()
        with tempfile.TemporaryDirectory() as directory:
            for name, target, rule in (("x86_64", x86_64_linux_exec_target(), None),
                                       ("aarch64", aarch64_linux_exec_target(), "AARCH64-FOREIGN-ENTRY-TARGET"),
                                       ("aarch64-dynamic", aarch64_linux_exec_target(dynamic=True), "AARCH64-FOREIGN-ENTRY-TARGET")):
                with self.subTest(name):
                    store, snapshot, image = (Path(directory) / f"{name}.{end}" for end in ("xax", "res", "bin"))
                    store.write_bytes(EntryAddress(target).store())
                    self.assertEqual(subprocess.run([xaxc, "resolve", store, snapshot], timeout=600, check=False).returncode, 0)
                    done = subprocess.run([xaxc, "build", snapshot, image, Path(directory) / f"{name}.prov"], timeout=600, check=False)
                    data = image.read_bytes() if image.exists() else b""
                    if rule is None:
                        self.assertEqual((done.returncode, len(data) > 0), (0, True))
                    else:
                        words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data) // 8 * 8, 8)]
                        self.assertEqual((done.returncode, decode_record(words).rule if words else None), (1, rule))

    def test_no_thread_under_a_bounded_stack(self):
        """A store that declares a bounded stack has no code address, so no thread and no second stack."""
        xaxc = compiler()
        with tempfile.TemporaryDirectory() as directory:
            store, record = Path(directory) / "bounded.xax", Path(directory) / "bounded.rec"
            program = EntryAddress(x86_64_linux_exec_target())
            program.breach = "bounded_stack"
            store.write_bytes(program.store())
            done = subprocess.run([xaxc, "verify", store, record], timeout=600, check=False)
            data = record.read_bytes() if record.exists() else b""
            words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
            self.assertEqual((done.returncode, decode_record(words).rule if words else None), (1, "STACK-BOUND-CALLBACK"))

    def run_image(self, image, windows, breach):
        if windows and not shutil.which("cmd.exe") and not os.path.exists("/proc/sys/fs/binfmt_misc/WSLInterop"):
            print(f"NOT RUN: {image.name} (no Windows here)")
            return
        image.chmod(0o755)
        keep = os.environ.get("THREAD_IMAGES")
        if keep:
            shutil.copy(image, Path(keep) / image.name)
        codes = {subprocess.run([image], timeout=60, check=False).returncode for _ in range(1 if breach == "timeout" else 100)}
        if breach == "timeout":
            self.assertNotIn(STATUS, codes)
        else:
            self.assertEqual(codes, {STATUS})


if __name__ == "__main__":
    unittest.main()
