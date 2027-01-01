"""ADR-545 step 3: read shares. A foreign call that releases nothing starts a read thread on a view; the view and its
memory effect come straight back and are only read, or shared again, until that thread is joined.

Built and run as ``test_native_0062_thread_spawn.py`` does (same compiler selection and same runner)."""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

import test_native_0062_thread_spawn as spawned
from test_native_0062_thread_spawn import (
    B32, B64, COUNT, ELEMENTS, EXTENT, FOREVER, OTHER_VIEW, OWNER, SLOT, SUB_CHECKED_U, THREAD, VIEW, thread_entry_type,
)
from xax_compiler import (
    AtomicOrder, AtomicRmwKind, AtomicScope, ForeignAllocatorContract, ForeignDeallocatorContract, Operation, Permission, bits_type, call_contract,
    function_pointer_type, foreign_function_symbol, IntCompare, opaque_type, OpaqueKind, pointer_type, tuple_type,
)
from xax_graph_builder import GraphBuilder
from xax_linux import LINUX_X86_64_SYSCALL_ABI, SYS_MUNMAP, encode_syscall_name
from xax_selfhost_diagnostics import decode_record

READS = pointer_type(B64, Permission.READ, 8, space=2)
VALUES = tuple((i + 1) * 3 for i in range(COUNT))
LAST = 200  # element 0 after the joins: the write access that came back
STATUS = (sum(VALUES) - VALUES[0] + LAST) % 251
MOVED_SCALE = 5
# main starts no read thread and releases its first view through a read pointer
NO_READER = ("no_thread_release",)


class Shares(spawned.Program):
    def __init__(self, windows, breach=None):
        super().__init__(windows, None)
        self.case = breach

    # -- the read thread -------------------------------------------------------------------------------------
    def reader(self, expected=sum(VALUES), breach=None):
        """``(read pointer, view, memory) -> the same``; traps unless the elements sum to ``expected``."""
        m = self.memory
        g = GraphBuilder()
        block = g.block(READS, VIEW, m)
        base, token, memory = block.params
        if breach == "writes":
            memory = block.op1(Operation.STORE_BITS_LE, (base, block.const(B64, 1), memory), m, attributes=(8, 8))
        if breach == "casts":
            block.op1(Operation.POINTER_CAST, (base,), ELEMENTS)
        if breach == "checked_store":
            memory = block.op1(Operation.CHECKED_STORE_BITS_LE, (base, block.const(B64, 0), block.const(B64, 1), memory), m, attributes=(8, 1))
        if breach == "rebases":  # a writable pointer from the read one and its address
            where = block.op1(Operation.POINTER_ADDRESS, (base,), B64, attributes=(1,))
            block.op1(Operation.POINTER_REBASE, (base, where), ELEMENTS, attributes=(8,))
        if breach == "atomic_store":
            attributes = (AtomicOrder.RELAXED, AtomicScope.SYSTEM, 8)
            memory = block.op1(Operation.ATOMIC_STORE, (base, block.const(B64, 1), memory), m, attributes=attributes)
        if breach == "atomic_add":
            attributes = (AtomicRmwKind.ADD_WRAP, AtomicOrder.RELAXED, AtomicScope.SYSTEM, 8)
            _old, memory = block.op(Operation.ATOMIC_RMW, (base, block.const(B64, 1), memory), (B64, m), attributes=attributes)
        if breach == "releases":  # the view goes while other threads may read it
            self.gone(g, block, base, token, memory)
        elif breach == "releases_stack_pointer":  # the release names a writable pointer that is not the view's
            slot, _owner, _slot_memory = block.op(Operation.STACK_ALLOC, (), (SLOT, OWNER, m), attributes=(8, 8))
            self.gone(g, block, slot, token, memory, SLOT)
        elif breach == "releases_foreign_pointer":
            made = self.symbol(b"GetProcessHeap" if self.windows else b"sbrk", (B64,), (ELEMENTS,))
            pointer = block.op1(Operation.CALL_FOREIGN, (block.const(B64, 0),), ELEMENTS, entity=made)
            self.gone(g, block, pointer, token, memory, ELEMENTS)
        elif breach == "gives_away":  # the view goes to a function that releases it
            status = block.op1(Operation.CALL_DIRECT, (base, token, memory), self.status(), entity=self.consumer())
            forever = g.block(self.status())
            block.br(forever, status)
            forever.br(forever, forever.params[0])
        elif breach == "gives_foreign":  # the view goes to a foreign call that does not give it back
            take = self.symbol(b"takes", (READS, VIEW, m), (B32,))
            status = block.op1(Operation.CALL_FOREIGN, (base, token, memory), B32, entity=take)
            forever = g.block(B32)
            block.br(forever, status)
            forever.br(forever, forever.params[0])
        elif breach == "releases_returned":  # the view that a helper gave back is still the one the thread was given
            same_graph = GraphBuilder()
            head = same_graph.block(READS, VIEW, m)
            head.ret(*head.params)
            same = self.keep(same_graph.function((READS, VIEW, m), (READS, VIEW, m)))
            self.keep(*same_graph.objects.values())
            self.gone(g, block, *block.op(Operation.CALL_DIRECT, (base, token, memory), (READS, VIEW, m), entity=same))
        elif breach == "helper_releases":  # the same in a function that the thread calls
            helper_graph = GraphBuilder()
            head = helper_graph.block(READS, VIEW, m)
            self.gone(helper_graph, head, *head.params)
            helper = self.keep(helper_graph.function((READS, VIEW, m), (READS, VIEW, m)))
            self.keep(*helper_graph.objects.values())
            block.ret(*block.op(Operation.CALL_DIRECT, (base, token, memory), (READS, VIEW, m), entity=helper))
        else:
            if breach == "shares":  # the thread shares what it was given with one more thread
                zero32 = block.const(B32, 0)
                _code, kind = self.entry_type()
                entry = block.op1(Operation.FUNCTION_ADDRESS, (), kind, entity=self.reader())
                thread, handle, token, memory, slot = self.share(block, entry, base, token, memory, kind)
                self.join(block, handle, thread, zero32)
                self.end_slot(block, slot)
            total = block.const(B64, 0)
            for i in range(COUNT):
                at = base if not i else block.op1(Operation.ADDRESS_OFFSET, (base,), READS, attributes=(8 * i,))
                value, memory = block.op(Operation.LOAD_BITS_LE, (at, memory), (B64, m), attributes=(8, 8))
                total = block.op1(Operation.ADD_WRAP, (total, value), B64)
            block.op1(SUB_CHECKED_U, (total, block.const(B64, expected)), B64)
            block.op1(SUB_CHECKED_U, (block.const(B64, expected), total), B64)
            block.ret(base, token, memory)
        function = g.function((READS, VIEW, m), (READS, VIEW, m))
        self.keep(function, *g.objects.values())
        return function

    def consumer(self, through=False, traps=False, returns=True):
        """``(read pointer, view, memory) -> status``: releases the view, itself or through one more function, as a
        library function that consumes the view it was given. ``traps``: one path ends in a trap, as the failure path
        of a function that grows a buffer does. ``returns=False``: it loops instead."""
        m, status = self.memory, self.status()
        g = GraphBuilder()
        block = g.block(READS, VIEW, m)
        if through:
            value = block.op1(Operation.CALL_DIRECT, block.params, status, entity=self.consumer())
        else:
            value = self.consume(block, *block.params)
        if not returns:
            forever = g.block(status)
            block.br(forever, value)
            forever.br(forever, forever.params[0])
        elif traps:
            back, stop = g.block(status), g.block()
            block.cbr(self.truth(block), back, (value,), stop, ())
            back.ret(back.params[0])
            stop.trap()
        else:
            block.ret(value)
        function = self.keep(g.function((READS, VIEW, m), (status,)))
        self.keep(*g.objects.values())
        return function

    def truth(self, block):
        zero, bit = block.const(B64, 0), self.keep(bits_type(1))
        return block.op1(Operation.INT_COMPARE, (zero, zero), bit, attributes=(IntCompare.EQ,))

    def releases_then_traps(self):
        """``(read pointer, view, memory) -> same``: releases the view that it received on a path that ends in a trap.
        Its results give the view back, so it borrows it."""
        m = self.memory
        g = GraphBuilder()
        block = g.block(READS, VIEW, m)
        back, stop = g.block(READS, VIEW, m), g.block(READS, VIEW, m)
        block.cbr(self.truth(block), back, block.params, stop, block.params)
        back.ret(*back.params)
        self.drop(stop, *stop.params)
        stop.trap()
        function = self.keep(g.function((READS, VIEW, m), (READS, VIEW, m)))
        self.keep(*g.objects.values())
        return function

    def status(self):
        return B32 if self.windows else B64

    def consume(self, block, pointer, token, memory):
        """A release of a read view through a declaration with no memory result: the call takes the memory too."""
        contract = ForeignDeallocatorContract(0, 3 if self.windows else 1)
        if self.windows:
            free = self.symbol(b"VirtualFree", (READS, B64, B32, VIEW, self.memory), (B32,), contract)
            args = (pointer, block.const(B64, 0), block.const(B32, 0x8000), token, memory)
        else:
            free = self.keep(foreign_function_symbol(
                b"linux", encode_syscall_name(SYS_MUNMAP, ("$0", EXTENT)), (READS, VIEW, self.memory), (B64,),
                abi=LINUX_X86_64_SYSCALL_ABI, deallocator=contract))
            args = (pointer, token, memory)
        return block.op1(Operation.CALL_FOREIGN, args, self.status(), entity=free)

    def lends_own_view(self, **shape):
        """``(pointer, view, memory, memory) -> (pointer, view, memory)``: makes a view of its own from the last
        effect and gives it to a function that consumes it."""
        m = self.memory
        g = GraphBuilder()
        block = g.block(ELEMENTS, VIEW, m, m)
        pointer, token, memory, spare = block.params
        mine, my_token, my_memory = self.view(block, spare, VALUES)
        reads = block.op1(Operation.POINTER_CAST, (mine,), self.keep(READS))
        block.op1(Operation.CALL_DIRECT, (reads, my_token, my_memory), self.status(), entity=self.consumer(**shape))
        block.ret(pointer, token, memory)
        function = self.keep(g.function((ELEMENTS, VIEW, m, m), (ELEMENTS, VIEW, m)))
        self.keep(*g.objects.values())
        return function

    def borrows_and_gives_away(self, pointer):
        """``(pointer, view, memory) -> same``: gives the view that it received to a function that consumes it, and
        never returns."""
        m, status = self.memory, self.status()
        g = GraphBuilder()
        block = g.block(pointer, VIEW, m)
        value = block.op1(Operation.CALL_DIRECT, block.params, status, entity=self.consumer())
        forever = g.block(status)
        block.br(forever, value)
        forever.br(forever, forever.params[0])
        function = self.keep(g.function((pointer, VIEW, m), (pointer, VIEW, m)))
        self.keep(*g.objects.values())
        return function

    def gone(self, graph, block, pointer, token, memory, kind=READS):
        """Releases the view and never returns."""
        memory = self.drop(block, pointer, token, memory, kind)
        forever = graph.block(self.memory)
        block.br(forever, memory)
        forever.br(forever, forever.params[0])

    def drop(self, block, pointer, token, memory, kind=READS):
        """A release through a pointer of type ``kind``."""
        if self.windows:
            free = self.keep(self.api.virtual_free_view(VIEW, kind))
            args = (pointer, block.const(B64, 0), block.const(B32, 0x8000), token, memory)
            return block.op(Operation.CALL_FOREIGN, args, (B32, self.memory), entity=free)[1]
        free = self.keep(self.api.munmap_view(kind, EXTENT))
        return block.op(Operation.CALL_FOREIGN, (pointer, token, memory), (B64, self.memory), entity=free)[1]

    def entry_type(self, pointer=READS):
        code, kind = thread_entry_type(pointer)
        self.keep(code, kind, pointer)
        return code, kind

    # -- the declarations of a read thread: no release -------------------------------------------------------
    def read_declaration(self, kind, pointer=READS):
        """CreateThread(0, 0, entry, view, 0, 0, token, memory) -> (handle, thread, token, memory);
        pthread_create(&slot, 0, entry, view, token, slot memory, memory) -> (status, thread, slot memory, token, memory)."""
        m, case = self.memory, self.case
        if self.windows:
            inputs, outputs = [B64, B64, kind, pointer, B32, B64, VIEW, m], [B64, THREAD, VIEW, m]
        else:
            inputs, outputs = [B64, B64, kind, pointer, VIEW, m, m], [B32, THREAD, m, VIEW, m]
        inputs.extend(self.more)
        allocator = None
        outputs += [m] * self.more.count(m)
        if case == "no_view_back":
            outputs.remove(VIEW)
        if case == "allocates":
            outputs += [self.raw, self.heap]
            allocator = ForeignAllocatorContract((0,), len(outputs) - 2, len(outputs) - 1, 16, False)
        name = b"CreateThread" if self.windows else b"pthread_create"
        return self.symbol(name, inputs, outputs, None, allocator)

    def share(self, block, entry, pointer, token, memory, kind, pointer_kind=READS, more=()):
        """Spawns one read thread: (thread, handle, token, memory, slot)."""
        m = self.memory
        zero, zero32 = block.const(B64, 0), block.const(B32, 0)
        self.more = tuple(t for t, _value in more)
        declaration = self.read_declaration(kind, pointer_kind)
        self.more = ()
        values = tuple(value for _t, value in more)
        outputs = [B64, THREAD, VIEW, m] if self.windows else [B32, THREAD, m, VIEW, m]
        further = sum(t == m for t, _value in more)
        outputs += [m] * further
        if self.case == "no_view_back":
            outputs.remove(VIEW)
        if self.case == "allocates":
            outputs += [self.raw, self.heap]
        if self.windows:
            out = block.op(Operation.CALL_FOREIGN, (zero, zero, entry, pointer, zero32, zero, token, memory, *values), outputs, entity=declaration)
            self.further = out[4] if further else None
            if self.case == "no_view_back":
                return out[1], out[0], token, out[2], None
            return out[1], out[0], out[2], out[3], None
        slot, owner, slot_memory = block.op(Operation.STACK_ALLOC, (), (SLOT, OWNER, m), attributes=(8, 8))
        slot_memory = block.op1(Operation.STORE_BITS_LE, (slot, zero, slot_memory), m, attributes=(8, 8))
        where = block.op1(Operation.POINTER_ADDRESS, (slot,), B64, attributes=(1,))
        out = block.op(Operation.CALL_FOREIGN, (where, zero, entry, pointer, token, slot_memory, memory, *values), outputs, entity=declaration)
        block.op1(SUB_CHECKED_U, (zero32, out[0]), B32)
        self.further = out[5] if further else None
        handle, slot_memory = block.op(Operation.LOAD_BITS_LE, (slot, out[2]), (B64, m), attributes=(8, 8))
        if self.case == "no_view_back":
            return out[1], handle, token, out[3], (owner, slot_memory)
        return out[1], handle, out[3], out[4], (owner, slot_memory)

    def join(self, block, handle, thread, zero32, operands=(), results=()):
        """A read thread's join: (handle, ..., thread) -> status."""
        wait = block.const(B32, FOREVER) if self.windows else block.const(B64, 0)
        types = [B64, B32 if self.windows else B64, THREAD, *(t for t, _v in operands)]
        name = b"WaitForSingleObject" if self.windows else b"pthread_join"
        declaration = self.symbol(name, types, (B32, *results))
        out = block.op(Operation.CALL_FOREIGN, (handle, wait, thread, *(v for _t, v in operands)), (B32, *results), entity=declaration)
        block.op1(SUB_CHECKED_U, (zero32, out[0]), B32)
        return out

    def end_slot(self, block, slot):
        if slot is not None:
            block.op(Operation.STACK_END, slot, ())

    # -- main ------------------------------------------------------------------------------------------------
    def view(self, block, memory, values):
        m = self.memory
        if self.windows:
            args = (block.const(B64, 0), block.const(B64, EXTENT), block.const(B32, 0x3000), block.const(B32, 4), memory)
        else:
            args = (block.const(B64, EXTENT), memory)
        raw, owner, memory = block.op(Operation.CALL_FOREIGN, args, (self.raw, self.heap, m), entity=self.alloc)
        pointer, token, memory = block.op(Operation.HEAP_VIEW, (raw, owner, memory), (ELEMENTS, VIEW, m), attributes=(EXTENT, 8))
        for i, value in enumerate(values):
            at = pointer if not i else block.op1(Operation.ADDRESS_OFFSET, (pointer,), ELEMENTS, attributes=(8 * i,))
            memory = block.op1(Operation.STORE_BITS_LE, (at, block.const(B64, value), memory), m, attributes=(8, 8))
        return pointer, token, memory

    def harness(self):
        m, p, case = self.memory, self.process, self.case
        g = GraphBuilder()
        block = g.block(p, m, m)
        process, first_memory, second_memory = block.params
        pointer, token, memory = self.view(block, first_memory, VALUES)
        other, other_token, other_memory = self.view(block, second_memory, VALUES)
        shared = block.op1(Operation.POINTER_CAST, (pointer,), self.keep(READS))
        pointer_kind = READS
        if case == "writable_pointer":  # the pointer of the thread entry can write
            pointer_kind, shared = ELEMENTS, pointer
        zero32 = block.const(B32, 0)
        _code, kind = self.entry_type(pointer_kind if case == "writable_pointer" else READS)
        inner = {"reader_writes": "writes", "reader_casts": "casts", "reader_releases": "releases",
                 "reader_helper_releases": "helper_releases", "nested": "shares", "reader_checked_store": "checked_store",
                 "reader_atomic_store": "atomic_store", "reader_rebases": "rebases", "reader_atomic_add": "atomic_add",
                 "reader_releases_stack_pointer": "releases_stack_pointer",
                 "reader_releases_foreign_pointer": "releases_foreign_pointer", "reader_releases_returned": "releases_returned", "reader_gives_away": "gives_away",
                 "reader_gives_foreign": "gives_foreign"}.get(case)
        if case == "writable_pointer":
            function = self.fill(1)
        else:
            function = self.reader(sum(VALUES) + (case == "reader_mismatch"), inner)
        entry = None if case in NO_READER else block.op1(Operation.FUNCTION_ADDRESS, (), kind, entity=function)
        if case == "own_view_beside_parameter":  # a member that nothing calls is verified like every function
            self.members.append(self.own_view())
        consumed = {"consumed_by_helper": {}, "consumed_through_two": {"through": True}, "consumed_then_trap": {"traps": True},
                    "consumer_without_return": {"returns": False}}
        if case in consumed:
            self.members.append(self.lends_own_view(**consumed[case]))
        if case == "helper_releases_then_traps":
            self.members.append(self.releases_then_traps())
        if case == "helper_gives_away_read":  # no thread runs it: a function gives away the view that it was given
            self.members.append(self.borrows_and_gives_away(READS))

        def write(at_pointer, at_memory, value):
            return block.op1(Operation.STORE_BITS_LE, (at_pointer, block.const(B64, value), at_memory), m, attributes=(8, 8))

        def held(memory, token):
            """What the spawner does while its read threads run."""
            nonlocal other_memory
            if case == "write_other_memory":
                other_memory = write(pointer, other_memory, 7)
            if case == "checked_reads":  # both loads hand the memory effect on to the next share
                _value, memory = block.op(Operation.CHECKED_LOAD_BITS_LE, (pointer, block.const(B64, 8), memory), (B64, m), attributes=(8, 1))
                _value, memory = block.op(Operation.LOAD_BITS_LE, (pointer, memory), (B64, m), attributes=(8, 8))
            if case == "write_stale_memory":
                memory = write(pointer, before, 7)
            if case == "write_slot_memory":
                write(pointer, live[0][2][1], 7)
            if case == "write_further_memory":
                other_memory = write(pointer, other_memory, 7)
            if case in ("write_held", "write_between_spawns", "write_between_joins"):
                memory = write(pointer, memory, 7)
            if case == "owner_reads":
                _value, memory = block.op(Operation.LOAD_BITS_LE, (pointer, memory), (B64, m), attributes=(8, 8))
            if case == "release_held":
                free = self.keep(self.api.virtual_free_view(VIEW, ELEMENTS) if self.windows else self.api.munmap_view(ELEMENTS, EXTENT))
                if self.windows:
                    memory = block.op(Operation.CALL_FOREIGN, (pointer, block.const(B64, 0), block.const(B32, 0x8000), token, memory), (B32, m), entity=free)[1]
                else:
                    memory = block.op(Operation.CALL_FOREIGN, (pointer, token, memory), (B64, m), entity=free)[1]
            if case == "release_token_only":  # a release that takes no memory effect
                declared = self.symbol(b"free", (ELEMENTS, VIEW), (), ForeignDeallocatorContract(0, 1))
                block.op(Operation.CALL_FOREIGN, (pointer, token), (), entity=declared)
            if case == "drop_token":
                memory = block.op1(Operation.RESOURCE_RELEASE, (token, memory), m)
            if case == "effect_step":
                memory = block.op1(Operation.EFFECT_STEP, (memory,), m)
            if case == "call_writes":
                helper_graph = GraphBuilder()
                head = helper_graph.block(ELEMENTS, VIEW, m)
                at, view, inner = head.params
                head.ret(at, view, head.op1(Operation.STORE_BITS_LE, (at, head.const(B64, 7), inner), m, attributes=(8, 8)))
                helper = self.keep(helper_graph.function((ELEMENTS, VIEW, m), (ELEMENTS, VIEW, m)))
                self.keep(*helper_graph.objects.values())
                _at, token, memory = block.op(Operation.CALL_DIRECT, (pointer, token, memory), (ELEMENTS, VIEW, m), entity=helper)
            if case == "call_unrelated":  # refused too: a read thread is live, so no other call
                helper_graph = GraphBuilder()
                helper_graph.block().ret()
                helper = self.keep(helper_graph.function((), ()))
                self.keep(*helper_graph.objects.values())
                block.op(Operation.CALL_DIRECT, (), (), entity=helper)
            if case in ("foreign_pointer", "call_indirect"):
                if case == "foreign_pointer":
                    declared = self.symbol(b"Sleep" if self.windows else b"free", (ELEMENTS,), ())
                    block.op(Operation.CALL_FOREIGN, (pointer,), (), entity=declared)
                else:
                    callee_type = self.keep(function_pointer_type())
                    self.keep(opaque_type(OpaqueKind.FUNCTION))
                    lookup = self.symbol(b"GetProcAddress" if self.windows else b"dlsym", (B64,), (callee_type,))
                    callee = block.op1(Operation.CALL_FOREIGN, (block.const(B64, 0),), callee_type, entity=lookup)
                    contract = self.keep(call_contract((), (), may_return=True, may_trap=True))
                    block.op(Operation.CALL_INDIRECT, (callee,), (), entity=contract)
            return memory, token

        readers = 0 if case in NO_READER else {"one_reader": 1, "three_readers": 3}.get(case, 2)
        live = []
        if case == "after_foreign_call":  # a foreign call that releases nothing ends what is known of the view
            declared = self.symbol(b"touch", (ELEMENTS, VIEW, m), (VIEW, m))
            token, memory = block.op(Operation.CALL_FOREIGN, (pointer, token, memory), (VIEW, m), entity=declared)
        if case == "split_token":
            token, _second = block.op(Operation.RESOURCE_SPLIT, (token,), (VIEW, VIEW))
        if case in ("two_views", "moved_join_between"):
            _c, other_kind = self.entry_type(READS if case == "two_views" else ELEMENTS)
            function = self.reader(sum(VALUES)) if case == "two_views" else self.fill(MOVED_SCALE)
            other_entry = block.op1(Operation.FUNCTION_ADDRESS, (), other_kind, entity=function)
        if case == "moved_join_between":
            declaration = self.spawn_declaration(other_kind, ELEMENTS)
            between = self.spawn_moved(block, declaration, other_entry, other, other_token, other_memory)
        if case == "share_after_moved_spawn":
            _c, moved_kind = self.entry_type(ELEMENTS)
            moved_entry = block.op1(Operation.FUNCTION_ADDRESS, (), moved_kind, entity=self.fill(MOVED_SCALE))
            if self.windows:
                inputs, outputs = [B64, B64, moved_kind, ELEMENTS, B32, B64, VIEW, m], [B64, THREAD, VIEW, m]
                args = lambda zero, zero32: (zero, zero, moved_entry, pointer, zero32, zero, token, memory)
                release = ForeignDeallocatorContract(3, 6)
            else:
                inputs, outputs = [B64, B64, moved_kind, ELEMENTS, VIEW, m, m], [B32, THREAD, m, VIEW, m]
                release = ForeignDeallocatorContract(3, 4)
            declared = self.symbol(b"CreateThread" if self.windows else b"pthread_create", inputs, outputs, release)
            zero, zero32 = block.const(B64, 0), block.const(B32, 0)
            if self.windows:
                out = block.op(Operation.CALL_FOREIGN, args(zero, zero32), outputs, entity=declared)
                token, memory = out[2], out[3]
            else:
                slot, _owner, slot_memory = block.op(Operation.STACK_ALLOC, (), (SLOT, OWNER, m), attributes=(8, 8))
                slot_memory = block.op1(Operation.STORE_BITS_LE, (slot, zero, slot_memory), m, attributes=(8, 8))
                where = block.op1(Operation.POINTER_ADDRESS, (slot,), B64, attributes=(1,))
                out = block.op(Operation.CALL_FOREIGN, (where, zero, moved_entry, pointer, token, slot_memory, memory), outputs, entity=declared)
                block.op1(SUB_CHECKED_U, (zero32, out[0]), B32)
                token, memory = out[3], out[4]
        before = memory
        first_token = token
        for k in range(readers):
            spawn_pointer, spawn_token, more = shared, token, ()
            if k and case == "old_token":
                spawn_token = first_token
            if not k and case == "interior":
                spawn_pointer = block.op1(Operation.ADDRESS_OFFSET, (shared,), READS, attributes=(8,))
            if not k and case == "other_pointer":
                more = ((ELEMENTS, other),)
            if not k and case == "extra_writable":  # the declaration gets a writable pointer of the shared view too
                more = ((ELEMENTS, pointer),)
            if not k and case in ("further_memory", "write_further_memory"):
                more = ((m, other_memory),)
            thread, handle, token, memory, slot = self.share(block, entry, spawn_pointer, spawn_token, memory, kind, pointer_kind, more)
            live.append((thread, handle, slot))
            if more and more[0][0] == m:
                other_memory = self.further
            if not k and case in ("write_between_spawns", "checked_reads"):
                memory, token = held(memory, token)
        if case == "two_views":  # a second view is shared while the first one is
            thread, handle, other_token, other_memory, slot = self.share(block, other_entry, block.op1(Operation.POINTER_CAST, (other,), READS), other_token, other_memory, other_kind)
            between = thread, handle, slot
        if case == "moved_pointer_of_shared":  # a moved thread on the other view is handed the shared pointer too
            _c, moved_kind = self.entry_type(ELEMENTS)
            moved_entry = block.op1(Operation.FUNCTION_ADDRESS, (), moved_kind, entity=self.fill(MOVED_SCALE))
            self.more = (ELEMENTS,)
            declaration = self.spawn_declaration(moved_kind, ELEMENTS)
            self.more = ()
            self.spawn_moved(block, declaration, moved_entry, other, other_token, other_memory, (pointer,))
        if case == "moved_again":  # a moved thread on the view that two read threads hold
            moved = self.spawn_declaration(kind, READS)
            self.spawn_moved(block, moved, entry, block.op1(Operation.POINTER_CAST, (pointer,), READS), token, memory)
        if case not in ("write_between_spawns", "write_between_joins", "checked_reads"):
            memory, token = held(memory, token)
        other_thread = None
        if case in ("moved_other", "moved_read_pointer"):  # a moved thread on the other view
            moved_pointer, moved_kind = other, None
            if case == "moved_read_pointer":
                _c, moved_kind = self.entry_type(READS)
                moved_pointer = block.op1(Operation.POINTER_CAST, (other,), READS)
                function = self.reader(sum(VALUES))
            else:
                _c, moved_kind = self.entry_type(ELEMENTS)
                function = self.fill(MOVED_SCALE)
            moved_entry = block.op1(Operation.FUNCTION_ADDRESS, (), moved_kind, entity=function)
            declaration = self.spawn_declaration(moved_kind, READS if case == "moved_read_pointer" else ELEMENTS)
            other_thread = self.spawn_moved(block, declaration, moved_entry, moved_pointer, other_token, other_memory)
        if case == "other_written":
            other_memory = write(other, other_memory, 7)

        if case == "moved_join_between":
            o_thread, o_handle, o_slot = between
            zero, zero32 = block.const(B64, 0), block.const(B32, 0)
            args = (o_handle, block.const(B32, FOREVER), o_thread) if self.windows else (o_handle, zero, o_thread)
            status, other_token, other_memory = block.op(Operation.CALL_FOREIGN, args, (B32, VIEW, m), entity=self.join_declaration(VIEW))
            block.op1(SUB_CHECKED_U, (zero32, status), B32)
            self.end_slot(block, o_slot)
        if case == "aggregate_share":
            packed_type = self.keep(tuple_type((THREAD,)))
            packed = block.op1(Operation.AGGREGATE_MAKE, (live[0][0],), packed_type)
            live[0] = (block.op1(Operation.AGGREGATE_GET, (packed,), THREAD, attributes=(0,)), *live[0][1:])

        order = list(range(readers))
        if case == "reverse_joins":
            order.reverse()
        if case == "join_other_block":  # everything that the rest of main uses goes to the next block
            (t0, h0, s0), (t1, h1, s1) = live
            values = [process, h0, t0, h1, t1, pointer, token, memory, other, other_token, other_memory, *(s0 or ()), *(s1 or ())]
            kinds = [p, B64, THREAD, B64, THREAD, ELEMENTS, VIEW, m, ELEMENTS, VIEW, m, *((OWNER, m, OWNER, m) if s0 else ())]
            later = g.block(*kinds)
            block.br(later, *values)
            block = later
            process, h0, t0, h1, t1, pointer, token, memory, other, other_token, other_memory, *slots = later.params
            live = [(t0, h0, tuple(slots[:2]) or None), (t1, h1, tuple(slots[2:]) or None)]
        for position, k in enumerate(order):
            thread, handle, slot = live[k]
            if k == 1 and case == "no_join":
                continue
            if k == 1 and case == "drop_share":  # the second share is dropped instead of joined
                other_memory = block.op1(Operation.RESOURCE_RELEASE, (thread, other_memory), m)
                continue
            if not k and case == "other_handle":
                handle = live[1][1]
            operands, results = (), ()
            if not k and case == "join_pointer":
                operands = ((ELEMENTS, pointer),)
            if not k and case == "join_memory":
                operands, results = ((m, memory),), (m,)
            if not k and case == "join_returns_view":
                results = (VIEW, m)
            zero32 = block.const(B32, 0)
            out = self.join(block, handle, thread, zero32, operands, results)
            if not k and case == "join_returns_view":
                token, memory = out[1], out[2]
            if not k and case == "join_memory":
                memory = out[1]
            if not k and case == "double_join":
                self.join(block, handle, thread, zero32)
            if not position and case == "write_between_joins":
                memory, token = held(memory, token)

        if case == "two_views":
            o_thread, o_handle, o_slot = between
            self.join(block, o_handle, o_thread, block.const(B32, 0))
            self.end_slot(block, o_slot)
        if other_thread is not None:
            o_thread, o_handle, o_slot = other_thread
            wait = block.const(B32, FOREVER)
            zero, zero32 = block.const(B64, 0), block.const(B32, 0)
            args = (o_handle, wait, o_thread) if self.windows else (o_handle, zero, o_thread)
            status, other_token, other_memory = block.op(Operation.CALL_FOREIGN, args, (B32, VIEW, m), entity=self.join_declaration(VIEW))
            block.op1(SUB_CHECKED_U, (zero32, status), B32)
            self.end_slot(block, o_slot)

        if case == "shares_again":  # a second round, after the first one came back
            _code2, kind2 = self.entry_type(READS)
            entry2 = block.op1(Operation.FUNCTION_ADDRESS, (), kind2, entity=self.reader())
            thread, handle, token, memory, slot = self.share(block, entry2, shared, token, memory, kind2)
            zero32 = block.const(B32, 0)
            self.join(block, handle, thread, zero32)
            self.end_slot(block, slot)
        for _thread, _handle, slot in live:
            self.end_slot(block, slot)

        memory = write(pointer, memory, LAST)  # every share is back: the view is writable again
        total = block.const(B64, 0)
        for i in range(COUNT):
            at = pointer if not i else block.op1(Operation.ADDRESS_OFFSET, (pointer,), ELEMENTS, attributes=(8 * i,))
            value, memory = block.op(Operation.LOAD_BITS_LE, (at, memory), (B64, m), attributes=(8, 8))
            total = block.op1(Operation.ADD_WRAP, (total, value), B64)
        if case == "helper_releases_read":  # no thread runs it: a function releases the view that it was given
            helper_graph = GraphBuilder()
            head = helper_graph.block(READS, VIEW, m)
            self.gone(helper_graph, head, *head.params)
            helper = self.keep(helper_graph.function((READS, VIEW, m), (READS, VIEW, m)))
            self.keep(*helper_graph.objects.values())
            _at, token, memory = block.op(Operation.CALL_DIRECT, (shared, token, memory), (READS, VIEW, m), entity=helper)
        ended = []
        for k in range(2):
            at_pointer, at_token, at_memory = (pointer, token, memory) if not k else (other, other_token, other_memory)
            if at_pointer is pointer and case == "release_other_pointer":  # the other view's pointer, this view's token
                ended.append(self.release(block, other, at_token, at_memory))
            elif at_pointer is pointer and case in ("release_read_pointer", *NO_READER):
                ended.append(self.drop(block, shared, at_token, at_memory))
            else:
                ended.append(self.release(block, at_pointer, at_token, at_memory))
        status = block.op1(Operation.INT_TRUNCATE, (block.op1(Operation.UREM, (total, block.const(B64, 251)), B64),), B32)
        process = block.op1(Operation.CALL_FOREIGN, (status, process), p, entity=self.exit)
        block.ret(process, *ended)
        entry = g.function((p, m, m), (p, m, m))
        types = (bits_type(8), p, m, self.heap, self.raw, ELEMENTS, READS, VIEW, SLOT, OWNER, THREAD, B32, B64, self.alloc, self.exit)
        return entry, (*types, *self.extra, *g.objects.values(), entry)

    def own_view(self):
        """``(pointer, view, memory, memory) -> (pointer, view, memory, memory)``: makes a view of its own from the
        last effect and releases it through a read pointer, beside a view parameter of the same type."""
        m = self.memory
        g = GraphBuilder()
        block = g.block(ELEMENTS, VIEW, m, m)
        pointer, token, memory, spare = block.params
        mine, my_token, my_memory = self.view(block, spare, VALUES)
        spare = self.drop(block, block.op1(Operation.POINTER_CAST, (mine,), self.keep(READS)), my_token, my_memory)
        block.ret(pointer, token, memory, spare)
        function = self.keep(g.function((ELEMENTS, VIEW, m, m), (ELEMENTS, VIEW, m, m)))
        self.keep(*g.objects.values())
        return function

    def spawn_moved(self, block, declaration, entry, pointer, token, memory, values=()):
        """Step 2's spawn: (thread, handle, slot)."""
        m = self.memory
        zero, zero32 = block.const(B64, 0), block.const(B32, 0)
        if self.windows:
            handle, thread = block.op(Operation.CALL_FOREIGN, (zero, zero, entry, pointer, zero32, zero, token, memory, *values), (B64, THREAD), entity=declaration)
            return thread, handle, None
        slot, owner, slot_memory = block.op(Operation.STACK_ALLOC, (), (SLOT, OWNER, m), attributes=(8, 8))
        slot_memory = block.op1(Operation.STORE_BITS_LE, (slot, zero, slot_memory), m, attributes=(8, 8))
        where = block.op1(Operation.POINTER_ADDRESS, (slot,), B64, attributes=(1,))
        status, thread, slot_memory = block.op(Operation.CALL_FOREIGN, (where, zero, entry, pointer, token, slot_memory, memory, *values), (B32, THREAD, m), entity=declaration)
        block.op1(SUB_CHECKED_U, (zero32, status), B32)
        handle, slot_memory = block.op(Operation.LOAD_BITS_LE, (slot, slot_memory), (B64, m), attributes=(8, 8))
        return thread, handle, (owner, slot_memory)


ACCEPTED = (None, "one_reader", "three_readers", "reverse_joins", "owner_reads", "other_written", "moved_other", "nested",
            "shares_again", "two_views", "moved_join_between", "further_memory", "checked_reads",
            # a view that the releasing function made itself is released through any pointer to its base
            "no_thread_release", "release_read_pointer", "moved_read_pointer", "own_view_beside_parameter",
            # a function whose results do not give back the view it was given may release it, and return
            "consumed_by_helper", "consumed_through_two", "consumed_then_trap")
USE, CONTRACT, JOIN, RELEASE = "THREAD-SHARE-USE", "THREAD-SPAWN-CONTRACT", "THREAD-JOIN-RETURNS", "THREAD-SHARE-RELEASE"
DECLINED = spawned.DECLINED  # no verdict and no artifact
REJECTED = {
    # nobody writes or releases the view while a read thread is live
    "write_held": USE, "write_between_spawns": USE, "write_between_joins": USE, "release_held": USE, "release_token_only": USE,
    "drop_token": USE, "effect_step": USE, "call_writes": USE, "call_unrelated": USE, "call_indirect": USE,
    "foreign_pointer": USE, "moved_again": USE, "join_pointer": USE, "join_memory": USE,
    # every read thread is joined here, once, with its own handle, and gives nothing back
    "no_join": USE, "join_other_block": USE, "double_join": JOIN, "other_handle": JOIN, "join_returns_view": JOIN,
    # what starts a read thread
    "writable_pointer": CONTRACT, "interior": CONTRACT, "other_pointer": CONTRACT, "no_view_back": CONTRACT,
    "allocates": CONTRACT,
    "old_token": USE,  # the walk refuses a second share that takes the consumed token before the linear rules see it
    # what else could write or release behind a share: mostly rules that every program meets
    "write_other_memory": "MEMORY-EFFECT-PROVENANCE", "write_stale_memory": "MEMORY-EFFECT-LINEAR",
    "write_slot_memory": "MEMORY-EFFECT-PROVENANCE", "write_further_memory": "MEMORY-EFFECT-PROVENANCE",
    "extra_writable": CONTRACT, "after_foreign_call": "MEMORY-LIFETIME-LIVE", "share_after_moved_spawn": "MEMORY-LIFETIME-LIVE",
    "split_token": "RESOURCE-EFFECT-OP-CONTRACT", "drop_share": USE, "aggregate_share": "TYPE-TUPLE-VALUE-ELEMENT",
    "moved_pointer_of_shared": CONTRACT, "release_other_pointer": "HEAP-DEALLOCATE-VIEW-BASE",
    "reader_checked_store": "MEMORY-WRITE-PERMISSION", "reader_atomic_store": "ATOMIC-WRITE-PERMISSION",
    "reader_atomic_add": "ATOMIC-WRITE-PERMISSION", "reader_releases_stack_pointer": "HEAP-DEALLOCATE-VIEW-BASE",
    "reader_releases_foreign_pointer": "HEAP-DEALLOCATE-VIEW-BASE",
    "reader_rebases": "MEMORY-REBASE-NO-AUTHORITY-GAIN",
    # the thread cannot write, gain a writable pointer or release: only a function that returns, and gives no view of
    # that type back, releases or gives away a view that it was given through a read pointer
    "reader_writes": "MEMORY-WRITE-PERMISSION", "reader_casts": DECLINED,
    "reader_releases": RELEASE, "reader_helper_releases": RELEASE, "reader_releases_returned": RELEASE,
    "helper_releases_read": RELEASE, "reader_gives_away": RELEASE, "reader_gives_foreign": RELEASE, "helper_gives_away_read": RELEASE,
    "consumer_without_return": RELEASE, "helper_releases_then_traps": RELEASE,
}


def cases():
    for windows in (False, True):
        prefix = "windows" if windows else "linux"
        for breach in ACCEPTED:
            yield f"{prefix}-{breach or 'two_readers'}", windows, breach, None
        yield f"{prefix}-reader_mismatch", windows, "reader_mismatch", None  # verifies; the thread's check traps
        for breach, rule in REJECTED.items():
            if windows and breach == "write_slot_memory":  # CreateThread has no slot
                continue
            yield f"{prefix}-{breach}", windows, breach, rule


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64", "NOT RUN: Linux x86-64 compiler")
class ThreadShares(unittest.TestCase):
    def test_verdicts_and_runs(self):
        xaxc = spawned.compiler()
        only = os.environ.get("THREAD_CASES")
        with tempfile.TemporaryDirectory() as directory:
            for name, windows, breach, rule in cases():
                if only and only not in name:
                    continue
                with self.subTest(name):
                    store, record = Path(directory) / f"{name}.xax", Path(directory) / f"{name}.rec"
                    store.write_bytes(Shares(windows, breach).store())
                    if rule == DECLINED:
                        done = subprocess.run([xaxc, "verify", store, record], timeout=600, check=False)
                        self.assertEqual((done.returncode, record.exists()), (2, False))
                    elif rule is None:
                        snapshot, image = Path(directory) / f"{name}.res", Path(directory) / (f"{name}.exe" if windows else name)
                        done = subprocess.run([xaxc, "resolve", store, snapshot], timeout=600, check=False)
                        self.assertEqual(done.returncode, 0, "resolve")
                        done = subprocess.run([xaxc, "build", snapshot, image, Path(directory) / f"{name}.prov"], timeout=600, check=False)
                        self.assertEqual(done.returncode, 0, "build")
                        self.run_image(image, windows, breach)
                    else:
                        done = subprocess.run([xaxc, "verify", store, record], timeout=600, check=False)
                        data = record.read_bytes() if record.exists() else b""
                        words = [int.from_bytes(data[k:k + 8], "little") for k in range(0, len(data), 8)]
                        self.assertEqual((done.returncode, decode_record(words).rule if words else None), (1, rule))

    def run_image(self, image, windows, breach):
        if windows and not os.path.exists("/proc/sys/fs/binfmt_misc/WSLInterop"):
            print(f"NOT RUN: {image.name} (no Windows here)")
            return
        image.chmod(0o755)
        keep = os.environ.get("THREAD_IMAGES")
        if keep:
            (Path(keep) / image.name).write_bytes(image.read_bytes())
        mismatch = breach == "reader_mismatch"
        codes = {subprocess.run([image], timeout=60, check=False).returncode for _ in range(5 if mismatch else 100)}
        if mismatch:
            self.assertNotIn(STATUS, codes)
        else:
            self.assertEqual(codes, {STATUS})


if __name__ == "__main__":
    unittest.main()
