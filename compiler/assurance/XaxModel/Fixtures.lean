import XaxModel.Semantics
import XaxModel.Check

/-! Hand translations of the stores in `compiler/tests/fixtures/declared_rejections/` that fall in the subset. Each
`bad` program is rejected with the rule in the store's file name; each `good` program, the same one without the fault,
is accepted. A translation of a callee with a stack-owner entry lists its storage as one input, so the environment
order is pointer, owner, token, then the value parameter. -/

set_option maxRecDepth 20000

namespace Xax.Fixtures
open Xax

/-- A callee on lent 4-byte storage with one integer parameter: 0 ptr, 1 owner, 2 token, 3 value. -/
def callee (perm : Perm) (init : Bool) (nodes : List Node) (vals : List Nat) : Program :=
  ⟨[.storage 4 (some perm) init, .int], [⟨[.ptr, .own, .tok, .int], nodes, .ret vals⟩], 0⟩

def cell : List (Option Nat) := [some 1, some 2, some 3, some 4]
def fresh : List (Option Nat) := [none, none, none, none]

def calleeArgs (bytes : List (Option Nat)) : List Arg := [.storage bytes, .int 9]

/-! e003: load, store, load through a read-only pointer -/
def e003 (perm : Perm) := callee perm true [.load 0 2 4, .store 0 3 5 4, .load 0 6 4] [7, 1, 8]

example : rejects (e003 .ro) = some "MEMORY-WRITE-PERMISSION" := by decide
example : check (e003 .rw) = true := by decide
example : run (e003 .ro) 20 (init (e003 .ro) (calleeArgs cell)) = .ub .permission := by decide

/-! e004: the same through a write-only pointer -/
example : rejects (e003 .wo) = some "MEMORY-READ-PERMISSION" := by decide
example : run (e003 .wo) 20 (init (e003 .wo) (calleeArgs cell)) = .ub .permission := by decide

/-! e007: load through a write-only pointer -/
def e007 (perm : Perm) :=
  (⟨[.storage 4 (some perm) true], [⟨[.ptr, .own, .tok], [.load 0 2 4], .ret [3, 1, 4]⟩], 0⟩ : Program)

example : rejects (e007 .wo) = some "MEMORY-READ-PERMISSION" := by decide
example : check (e007 .ro) = true := by decide

/-! e008: one token used by two loads. The call that initializes the frontier is inlined as its load. -/
def e008 (second : Nat) (tail : List Node) : Program :=
  ⟨[.int], [⟨[.int], [.alloc 4 .rw, .store 1 0 3 4, .load 1 4 4, .load 1 6 4, .load 1 second 4] ++ tail, .ret []⟩], 0⟩

example : rejects (e008 6 []) = some "MEMORY-EFFECT-LINEAR" := by decide
example : check (e008 8 [.endLife 2 10]) = true := by decide
example : run (e008 6 []) 20 (init (e008 6 []) [.int 5]) = .ub .linear := by decide

/-! e010: store through a read-only pointer -/
def e010 (perm : Perm) := callee perm false [.store 0 3 2 4] [1, 4]

example : rejects (e010 .ro) = some "MEMORY-WRITE-PERMISSION" := by decide
example : check (e010 .rw) = true := by decide
example : run (e010 .ro) 20 (init (e010 .ro) (calleeArgs fresh)) = .ub .permission := by decide

/-! e011: store then load, read-only pointer -/
def e011 (perm : Perm) := callee perm false [.store 0 3 2 4, .load 0 4 4] [5, 1, 6]

example : rejects (e011 .ro) = some "MEMORY-WRITE-PERMISSION" := by decide
example : check (e011 .rw) = true := by decide

/-! e012: store then load, write-only pointer -/
example : rejects (e011 .wo) = some "MEMORY-READ-PERMISSION" := by decide
example : run (e011 .wo) 20 (init (e011 .wo) (calleeArgs fresh)) = .ub .permission := by decide

/-! e014: the load reuses the token the store consumed -/
def e014 (t : Nat) := callee .rw false [.store 0 3 2 4, .load 0 t 4] [5, 1, 6]

example : rejects (e014 2) = some "MEMORY-EFFECT-LINEAR" := by decide
example : check (e014 4) = true := by decide
example : run (e014 2) 20 (init (e014 2) (calleeArgs fresh)) = .ub .linear := by decide

/-! e015: load before the store, storage the caller did not initialize -/
def e015bad := callee .rw false [.load 0 2 4, .store 0 3 5 4] [4, 1, 6]
def e015good := callee .rw false [.store 0 3 2 4, .load 0 4 4] [5, 1, 6]

example : rejects e015bad = some "MEMORY-INITIALIZED" := by decide
example : check e015good = true := by decide
example : run e015bad 20 (init e015bad (calleeArgs fresh)) = .ub .uninit := by decide

/-! e017, e018: a callee lent an owner and a token (0 owner, 1 token) drops them on return, or traps -/
def passThrough (term : Term) : Program := ⟨[.storage 1 none false], [⟨[.own, .tok], [], term⟩], 0⟩

example : rejects (passThrough (.ret [])) = some "MEMORY-RESOURCE-TRANSFER" := by decide
example : rejects (passThrough .trap) = some "MEMORY-RESOURCE-TRANSFER" := by decide
example : check (passThrough (.ret [0, 1])) = true := by decide
example : run (passThrough (.ret [])) 20 (init (passThrough (.ret [])) [.storage [none]]) = .ub .linear := by decide

/-! r009, r010, r012: one linear input dropped, returned twice, or left at a trap -/
def oneLinear (term : Term) : Program := ⟨[.linear], [⟨[.own], [], term⟩], 0⟩

example : rejects (oneLinear (.ret [])) = some "RESOURCE-LINEAR-CONTINUATION" := by decide
example : rejects (oneLinear (.ret [0, 0])) = some "RESOURCE-LINEAR-CONTINUATION" := by decide
example : rejects (oneLinear .trap) = some "RESOURCE-LINEAR-CONTINUATION" := by decide
example : check (oneLinear (.ret [0])) = true := by decide
example : run (oneLinear (.ret [])) 20 (init (oneLinear (.ret [])) [.linear]) = .ub .linear := by decide
example : run (oneLinear (.ret [0, 0])) 20 (init (oneLinear (.ret [0, 0])) [.linear]) = .ub .linear := by decide

/-! r011: a conditional branch passes the linear value on one edge only -/
def r011 (other : List Nat) (b2 : Block) : Program :=
  ⟨[.int, .linear], [⟨[.int, .own], [], .cbr 0 ⟨1, [1]⟩ ⟨2, other⟩⟩, ⟨[.own], [], .ret [0]⟩, b2], 0⟩

example : rejects (r011 [] ⟨[], [], .trap⟩) = some "RESOURCE-EACH-CONTROL-PATH" := by decide
example : check (r011 [1] ⟨[.own], [], .ret [0]⟩) = true := by decide

end Xax.Fixtures
