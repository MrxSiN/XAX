import XaxModel.Semantics
import XaxModel.Check

/-! Accepted programs, and for each bad behaviour one program the checker rejects and the semantics shows reaching
`ub` when it is run anyway. Every `example` is checked by the Lean kernel (`decide`). -/

set_option maxRecDepth 20000

namespace Xax.Examples
open Xax

/-- One block, no inputs. -/
def line (nodes : List Node) (term : Term) : Program := ⟨[], [⟨[], nodes, term⟩], 0⟩

def outcome (p : Program) (args : List Arg := []) : Config := run #[] 200 (init p args)

def isDone : Config → Bool
  | .done _ => true
  | _ => false

/-! ## Straight-line code -/

/-- allocate, store, load, end. Environment: 0 ptr, 1 owner, 2 token. -/
def storeLoad : Program :=
  line [.alloc 4 .rw, .const 7, .store 0 3 2 4, .load 0 4 4, .endLife 1 6] (.ret [5])

example : check storeLoad = true := by decide
example : isDone (outcome storeLoad) = true := by decide

/-- Out of bounds: 8 bytes read from a 4-byte storage. -/
def readPast : Program := line [.alloc 4 .rw, .load 0 2 8] .trap

example : rejects readPast = some "MEMORY-BOUNDS" := by decide
example : outcome readPast = .ub .bounds := by decide

/-- Out of bounds through a derived pointer. -/
def offsetPast : Program :=
  line [.alloc 4 .rw, .offset 0 4, .const 1, .store 3 4 2 1, .endLife 1 5] (.ret [])

example : rejects offsetPast = some "MEMORY-BOUNDS" := by decide
example : outcome offsetPast = .ub .bounds := by decide

/-- Write through a pointer cast to read-only. -/
def writeRead : Program :=
  line [.alloc 4 .rw, .cast 0 .ro, .const 7, .store 3 4 2 4, .endLife 1 5] (.ret [])

example : rejects writeRead = some "MEMORY-WRITE-PERMISSION" := by decide
example : outcome writeRead = .ub .permission := by decide

/-- A cast cannot give the permission back. -/
def regain : Program :=
  line [.alloc 4 .rw, .cast 0 .ro, .cast 3 .rw, .const 7, .store 4 5 2 4, .endLife 1 6] (.ret [])

example : rejects regain = some "MEMORY-POINTER-CAST-NO-AUTHORITY-GAIN" := by decide
example : outcome regain = .ub .permission := by decide

/-- Use after the lifetime ended. -/
def useAfterEnd : Program :=
  line [.alloc 4 .rw, .const 7, .store 0 3 2 4, .endLife 1 4, .load 0 4 4] (.ret [])

example : rejects useAfterEnd = some "MEMORY-LIFETIME-LIVE" := by decide
example : outcome useAfterEnd = .ub .lifetime := by decide

/-- Lifetime ended twice. -/
def doubleEnd : Program := line [.alloc 4 .rw, .endLife 1 2, .endLife 1 2] (.ret [])

example : rejects doubleEnd = some "MEMORY-LIFETIME-LIVE" := by decide
example : outcome doubleEnd = .ub .lifetime := by decide

/-- Read before any write. -/
def readFresh : Program := line [.alloc 4 .rw, .load 0 2 4, .endLife 1 4] (.ret [3])

example : rejects readFresh = some "MEMORY-INITIALIZED" := by decide
example : outcome readFresh = .ub .uninit := by decide

/-- One token used twice. -/
def tokenTwice : Program :=
  line [.alloc 4 .rw, .const 7, .store 0 3 2 4, .store 0 3 2 4, .endLife 1 5] (.ret [])

example : rejects tokenTwice = some "MEMORY-EFFECT-LINEAR" := by decide
example : outcome tokenTwice = .ub .linear := by decide

/-- Owner and token dropped. -/
def dropped : Program := line [.alloc 4 .rw] (.ret [])

example : rejects dropped = some "MEMORY-LIFETIME-EXPLICIT-END" := by decide
example : outcome dropped = .ub .linear := by decide

/-- A checked access out of bounds is accepted and traps. -/
def trapping : Program :=
  line [.alloc 4 .rw, .const 7, .store 0 3 2 4, .const 4, .loadAt 0 5 4 1, .endLife 1 7] (.ret [6])

example : check trapping = true := by decide
example : outcome trapping = .trapped := by decide

/-! ## Blocks, joins, loops -/

/-- A loop that fills eight bytes with checked stores.
Block 1: 0 ptr, 1 owner, 2 token, 3 counter. -/
def fill : Program :=
  ⟨[], [
    ⟨[], [.alloc 8 .rw, .const 0], .br ⟨1, [0, 1, 2, 3]⟩⟩,
    ⟨[.ptr, .own, .tok, .int], [.const 8, .lt 3 4], .cbr 5 ⟨2, [0, 1, 2, 3]⟩ ⟨3, [1, 2]⟩⟩,
    ⟨[.ptr, .own, .tok, .int], [.const 1, .storeAt 0 3 4 2 1, .add 3 4], .br ⟨1, [0, 1, 5, 6]⟩⟩,
    ⟨[.own, .tok], [.endLife 0 1], .ret []⟩],
   0⟩

example : check fill = true := by decide
example : isDone (outcome fill) = true := by decide

/-- A loop that allocates a new storage object at the same site in each iteration. -/
def realloc : Program :=
  ⟨[], [
    ⟨[], [.const 0], .br ⟨1, [0]⟩⟩,
    ⟨[.int], [.alloc 4 .rw, .store 1 0 3 4, .load 1 4 4, .endLife 2 6, .const 1, .add 0 7, .const 3, .lt 8 9],
      .cbr 10 ⟨1, [8]⟩ ⟨2, []⟩⟩,
    ⟨[], [], .ret []⟩],
   0⟩

example : check realloc = true := by decide
example : isDone (outcome realloc) = true := by decide

/-- A branch back to the entry block (ADR-521): count the input up to 10. -/
def entryLoop : Program :=
  ⟨[.int], [
    ⟨[.int], [.const 10, .lt 0 1], .cbr 2 ⟨1, [0]⟩ ⟨2, []⟩⟩,
    ⟨[.int], [.const 1, .add 0 1], .br ⟨0, [2]⟩⟩,
    ⟨[], [], .ret []⟩],
   0⟩

example : check entryLoop = true := by decide
example : isDone (outcome entryLoop [.int 0]) = true := by decide

/-- Initialization is the intersection at a join: one path stores, the other does not. -/
def halfInit : Program :=
  ⟨[.int], [
    ⟨[.int], [.alloc 4 .rw], .cbr 0 ⟨1, [1, 2, 3]⟩ ⟨2, [1, 2, 3]⟩⟩,
    ⟨[.ptr, .own, .tok], [.const 7, .store 0 3 2 4], .br ⟨2, [0, 1, 4]⟩⟩,
    ⟨[.ptr, .own, .tok], [.load 0 2 4, .endLife 1 4], .ret [3]⟩],
   0⟩

example : rejects halfInit = some "MEMORY-INITIALIZED" := by decide
example : outcome halfInit [.int 0] = .ub .uninit := by decide
example : isDone (outcome halfInit [.int 1]) = true := by decide

/-- A token passed to two parameters of a block. -/
def tokenForked : Program :=
  ⟨[], [
    ⟨[], [.alloc 4 .rw], .br ⟨1, [1, 2, 2]⟩⟩,
    ⟨[.own, .tok, .tok], [.endLife 0 1], .ret [2]⟩],
   0⟩

example : rejects tokenForked = some "RESOURCE-LINEAR-CONTINUATION" := by decide
example : outcome tokenForked = .ub .linear := by decide

/-! ## Calls

A module of functions on one lent view of four bytes. -/

def viewIn : Input := .view 4 (some .rw) true

def oneView (nodes : List Node) (term : Term) : Program := ⟨[viewIn], [⟨[.ptr, .own, .tok], nodes, term⟩], 0⟩

def back : List Output := [.view 0 .rw]

/-- 0: read the view and give it back. -/
def reader : Func := ⟨oneView [.load 0 2 4] (.ret [0, 1, 4]), back⟩

/-- 1: calls itself while its first argument is under 3. -/
def countUp : Func :=
  ⟨⟨[.int, viewIn], [
    ⟨[.int, .ptr, .own, .tok], [.const 3, .lt 0 4], .cbr 5 ⟨1, [0, 1, 2, 3]⟩ ⟨2, [1, 2, 3]⟩⟩,
    ⟨[.int, .ptr, .own, .tok], [.const 1, .add 0 4, .call 1 [5, 1, 2, 3]], .ret [6, 7, 8]⟩,
    ⟨[.ptr, .own, .tok], [], .ret [0, 1, 2]⟩],
   0⟩, [.view 1 .rw]⟩

/-- 2: never returns. -/
def spin : Func := ⟨oneView [] (.br ⟨0, [0, 1, 2]⟩), back⟩

/-- 3: traps. -/
def boom : Func := ⟨oneView [] .trap, back⟩

/-- 4: two views. -/
def pair : Func :=
  ⟨⟨[viewIn, viewIn], [⟨[.ptr, .own, .tok, .ptr, .own, .tok], [], .ret [0, 1, 2, 3, 4, 5]⟩], 0⟩,
   [.view 0 .rw, .view 1 .rw]⟩

def lib : Module := #[some reader, some countUp, some spin, some boom, some pair]

example : good lib = true := by decide

def bytes : Arg := .storage [some 1, some 0, some 0, some 0]

def outcomeIn (p : Program) (args : List Arg := [bytes]) : Config := run lib 200 (init p args)

def isRunning : Config → Bool
  | .run _ => true
  | _ => false

/-- A function on one view that returns the results of node 0. -/
def calling (nodes : List Node) (vals : List Nat := [3, 4, 5]) : Program := oneView nodes (.ret vals)

def accepts (p : Program) : Bool := checks lib (some back) p
def why (p : Program) : Option String := rejectsIn lib (some back) p

example : accepts (calling [.call 0 [0, 1, 2]]) = true := by decide
example : isDone (outcomeIn (calling [.call 0 [0, 1, 2]])) = true := by decide

/-- Recursion: every depth checks the same way, by the callee's declaration. -/
def deep : Program := calling [.const 0, .call 1 [3, 0, 1, 2]] [4, 5, 6]

example : accepts deep = true := by decide
example : isDone (outcomeIn deep) = true := by decide

/-- A callee that does not return, and one that traps. -/
example : accepts (calling [.call 2 [0, 1, 2]]) = true := by decide
example : isRunning (outcomeIn (calling [.call 2 [0, 1, 2]])) = true := by decide
example : accepts (calling [.call 3 [0, 1, 2]]) = true := by decide
example : outcomeIn (calling [.call 3 [0, 1, 2]]) = .trapped := by decide

/-- No such function. -/
example : why (calling [.call 9 [0, 1, 2]]) = some "GRAPH-CALL-TARGET" := by decide
example : outcomeIn (calling [.call 9 [0, 1, 2]]) = .ub .stuck := by decide

/-- An integer where the callee takes a view. -/
example : why (calling [.const 0, .call 0 [3, 1, 2]] [4, 5, 6]) = some "GRAPH-OP-TYPE" := by decide
example : outcomeIn (calling [.const 0, .call 0 [3, 1, 2]] [4, 5, 6]) = .ub .stuck := by decide

/-- A view lent partially. -/
example : why (calling [.offset 0 2, .call 0 [3, 1, 2]] [4, 5, 6]) = some "HEAP-VIEW-CALL-BASE" := by decide
example : outcomeIn (calling [.offset 0 2, .call 0 [3, 1, 2]] [4, 5, 6]) = .ub .bounds := by decide

/-- A view without the permission the callee declares. -/
example : why (calling [.cast 0 .ro, .call 0 [3, 1, 2]] [4, 5, 6]) = some "MEMORY-CALL-PERMISSION" := by decide
example : outcomeIn (calling [.cast 0 .ro, .call 0 [3, 1, 2]] [4, 5, 6]) = .ub .permission := by decide

/-- An uninitialized view for an initialized parameter. -/
def lendsFresh : Program :=
  ⟨[.view 4 (some .rw) false], [⟨[.ptr, .own, .tok], [.call 0 [0, 1, 2]], .ret [3, 4, 5]⟩], 0⟩

example : why lendsFresh = some "HEAP-VIEW-CALL-INITIALIZED" := by decide
example : outcomeIn lendsFresh [.storage [none, none, none, none]] = .ub .uninit := by decide

/-- A view lent twice in one call. -/
def twice : Program := calling [.call 4 [0, 1, 2, 0, 1, 2]]

example : why twice = some "HEAP-VIEW-CALL-OWNER" := by decide
example : outcomeIn twice = .ub .linear := by decide

/-- The token of a view that was lent, used after the call. -/
def stale : Program := calling [.call 0 [0, 1, 2], .load 0 2 4]

example : why stale = some "MEMORY-EFFECT-LINEAR" := by decide
example : outcomeIn stale = .ub .linear := by decide

/-- A function that declares a view back and returns the pointer inside it. -/
example : why (calling [.offset 0 2] [3, 1, 2]) = some "MEMORY-RESOURCE-TRANSFER" := by decide

/-- A callee that is not accepted makes its module not good. -/
example : good #[some ⟨calling [] [0, 1], back⟩] = false := by decide

end Xax.Examples
