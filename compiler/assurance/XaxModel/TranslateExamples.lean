import XaxModel.Translate

/-! Negative and positive cases for the translator: store graphs written as data, translated and checked at build time.
The model's own rules are tested in `Examples.lean`; this file is about what the translator keeps of a graph. -/

namespace Xax.TranslateExamples
open Xax.Store Xax.Translate

def id_ (n : UInt8) : ByteArray := ⟨#[n]⟩

/-- 1 `bits<64>`; 2, 3 heap pointer read-write and read-only; 4, 5 an initialized and an uninitialized 16-byte view;
6 `effect<memory>`; 7 stack pointer; 8 stack owner; 9 `bits<8>`; 10 pointer to 2 (another element type); 11 a memory
token of instance 1. -/
def os : Objects := Std.HashMap.ofList <| [
    (1, #[], #[1, 64]), (2, #[1], #[2, 2, 0, 3, 1]), (3, #[1], #[2, 2, 0, 1, 1]),
    (4, #[], #[4, 0x81, 0x02, 1, 0, 16, 0]), (5, #[], #[4, 0x81, 0x02, 2, 0, 16, 0]), (6, #[], #[3, 1]),
    (7, #[1], #[2, 1, 0, 3, 1]), (8, #[], #[4, 1, 1]), (9, #[], #[1, 8]), (10, #[2], #[2, 2, 0, 3, 1]),
    (11, #[], #[3, 1, 1])
  ].map fun (n, refs, body) => (id_ n, ⟨id_ n, 4, refs.map id_, ⟨body⟩⟩)

/-- parameter `i` of block `b` -/
def par (b i : Nat) : Value := ⟨false, b, i, 0⟩
/-- result `r` of node `i` of block `b` -/
def res (b i : Nat) (r : Nat := 0) : Value := ⟨true, b, i, r⟩

def node (op : Nat) (operands : Array Value) (results : Array UInt8) (attrs : Array Nat := #[]) : Store.Node :=
  ⟨op, none, 0, operands, results.map id_, attrs⟩

def const := node 6 #[] #[1]
/-- checked load of 8 bytes at offset node 0 of block `b`, with token `t` -/
def load (b : Nat) (t : Value) := node 38 #[par b 0, res b 0, t] #[1, 6] #[8, 1]

/-- Functions 100, 101, ... that the examples call, as parameters and results: one view; two views; a view and an
integer back; a view that does not come back. -/
def lib : Array (Array UInt8 × Array UInt8) :=
  #[(#[2, 4, 6], #[2, 4, 6]), (#[2, 4, 6, 2, 4, 6], #[2, 4, 6, 2, 4, 6]), (#[2, 4, 6], #[1, 2, 4, 6]),
    (#[2, 4, 6], #[1])]

def fnOf (f : Array UInt8 × Array UInt8) : Fn := ⟨f.1.map id_, f.2.map id_, ⟨0, #[]⟩⟩

/-- what a caller sees of them -/
def declared : Module := lib.map fun f =>
  match signature os (fnOf f) with
  | .ok (ins, outs) => some ⟨⟨ins, [], 0⟩, outs⟩
  | .error _ => none

def callee (c : ByteArray) : Option Callee :=
  (List.range lib.size).findSome? fun k =>
    if c == id_ (100 + k.toUInt8) && (declared.fn k).isSome then
      lib[k]?.map fun f => ⟨k, (fnOf f).params.toList, (fnOf f).results.toList⟩
    else none

def run (params results : Array UInt8) (blocks : Array Store.Block) : String :=
  match program os callee ⟨params.map id_, results.map id_, ⟨0, blocks⟩⟩ with
  | .ok f => (rejectsIn declared (some f.outputs) f.body).getD "accepted"
  | .error (.against w) => w
  | .error (.outside w) => "outside: " ++ w
  | .error .depends => "depends"
  | .error (.unread w) => "unread: " ++ w

/-- a function on one lent view: it takes and gives back pointer, view and token -/
def verdict (ptr view : UInt8) (blocks : Array Store.Block) : String := run #[ptr, view, 6] #[ptr, view, 6] blocks

def one (nodes : Array Store.Node) (ret : Array Value) (ptr : UInt8 := 2) (view : UInt8 := 4) : String :=
  verdict ptr view #[⟨#[id_ ptr, id_ view, id_ 6], nodes, .ret ret⟩]

def back (e : Value) : Array Value := #[par 0 0, par 0 1, e]

#guard one #[const, load 0 (par 0 2)] (back (res 0 1 1)) == "accepted"
#guard one #[const, load 0 (par 0 2), load 0 (par 0 2)] (back (res 0 2 1)) == "MEMORY-EFFECT-LINEAR"
#guard one #[const, load 0 (par 0 2)] (back (res 0 1 1)) (view := 5) == "MEMORY-CHECKED-LOAD-INITIALIZED-VIEW"
#guard one #[const, node 39 #[par 0 0, res 0 0, res 0 0, par 0 2] #[6] #[8, 1]] (back (res 0 1)) == "accepted"
#guard one #[const, node 39 #[par 0 0, res 0 0, res 0 0, par 0 2] #[6] #[8, 1]] (back (res 0 1)) (ptr := 3)
  == "MEMORY-WRITE-PERMISSION"
#guard one #[node 10 #[par 0 0, par 0 2] #[1, 6] #[8, 1]] (back (res 0 0 1)) == "accepted"
#guard one #[node 8 #[par 0 0] #[2] #[12], node 10 #[res 0 0, par 0 2] #[1, 6] #[8, 1]] (back (res 0 1 1))
  == "MEMORY-BOUNDS"
#guard run #[2, 4, 6] #[2] #[⟨#[id_ 2, id_ 4, id_ 6], #[], .ret #[par 0 0]⟩] == "MEMORY-RESOURCE-TRANSFER"
#guard run #[2, 4, 6] #[2, 2, 4, 6] #[⟨#[id_ 2, id_ 4, id_ 6], #[], .ret #[par 0 0, par 0 0, par 0 1, par 0 2]⟩]
  == "outside: result view that was not lent"

/-- a second block that loads with an offset made in the first one: the translator passes it on -/
def across (t : Value) : String :=
  verdict 2 4 #[
    ⟨#[id_ 2, id_ 4, id_ 6], #[const], .br ⟨1, #[par 0 0, par 0 1, par 0 2]⟩⟩,
    ⟨#[id_ 2, id_ 4, id_ 6], #[node 38 #[par 1 0, res 0 0, t] #[1, 6] #[8, 1]],
      .ret #[par 1 0, par 1 1, res 1 0 1]⟩]

#guard across (par 1 2) == "accepted"
#guard across (par 0 2) == "a linear value is used in another block"

/-- a stack allocation in a function that lends nothing -/
def stack (nodes : Array Store.Node) : String :=
  run #[] #[] #[⟨#[], node 7 #[] #[7, 8, 6] #[8, 8] :: nodes.toList |>.toArray, .ret #[]⟩]

def use (t : Value) := node 10 #[res 0 0, t] #[1, 6] #[8, 1]
def fill := node 9 #[res 0 0, res 0 1, res 0 0 2] #[6] #[8, 1]

#guard stack #[const, fill, use (res 0 2), node 11 #[res 0 0 1, res 0 3 1] #[]] == "accepted"
#guard stack #[use (res 0 0 2), node 11 #[res 0 0 1, res 0 1 1] #[]] == "MEMORY-INITIALIZED"
#guard stack #[const, fill, node 11 #[res 0 0 1, res 0 2] #[], use (res 0 2)] == "MEMORY-LIFETIME-LIVE"
#guard stack #[] == "MEMORY-LIFETIME-EXPLICIT-END"

/-! ## What the model does not keep

Each case is a fault that the model's program alone would not show. -/

/-- the loaded value's width and element type against the access, on a checked load of 8 bytes -/
def loads (value : UInt8) : String :=
  one #[const, node 38 #[par 0 0, res 0 0, par 0 2] #[value, 6] #[8, 1]] (back (res 0 1 1))

#guard loads 9 == "MEMORY-ACCESS-SIZE"
#guard one #[const, node 39 #[par 0 0, res 0 0, res 0 0, par 0 2] #[6] #[8, 1]] (back (res 0 1)) (ptr := 10)
  == "MEMORY-VALUE-TYPE"
#guard one #[node 10 #[par 0 0, par 0 2] #[1, 6] #[8]] (back (res 0 0 1)) == "unread: attributes"

/-- a store through a pointer that `address.offset` made read-only -/
def narrowed (result : UInt8) (ptr : UInt8 := 2) : String :=
  one #[node 8 #[par 0 0] #[result] #[0], const, node 39 #[res 0 0, res 0 1, res 0 1, par 0 2] #[6] #[8, 1]]
    (back (res 0 2)) ptr

#guard narrowed 2 == "accepted"
#guard narrowed 3 == "MEMORY-WRITE-PERMISSION"
#guard one #[node 8 #[par 0 0] #[2] #[0]] #[par 0 0, par 0 1, par 0 2] (ptr := 3)
  == "MEMORY-POINTER-CAST-NO-AUTHORITY-GAIN"
-- another address space
#guard one #[node 56 #[par 0 0] #[7]] #[par 0 0, par 0 1, par 0 2] == "MEMORY-POINTER-CAST-NO-AUTHORITY-GAIN"

/-- a second block whose parameters are declared as `ptr` and `view` -/
def into (ptr view : UInt8) : String :=
  verdict 3 5 #[
    ⟨#[id_ 3, id_ 5, id_ 6], #[], .br ⟨1, #[par 0 0, par 0 1, par 0 2]⟩⟩,
    ⟨#[id_ ptr, id_ view, id_ 6], #[], .ret #[par 1 0, par 1 1, par 1 2]⟩]

#guard into 3 5 == "accepted"
#guard into 2 5 == "GRAPH-BLOCK-PARAMETERS"
#guard into 3 4 == "GRAPH-BLOCK-PARAMETERS"

-- declared results, and the interface against the entry block
#guard run #[2, 4, 6] #[2, 5, 6] #[⟨#[id_ 2, id_ 4, id_ 6], #[], .ret #[par 0 0, par 0 1, par 0 2]⟩]
  == "GRAPH-RETURN-CONTRACT"
#guard run #[2, 4, 6] #[2, 4, 6] #[⟨#[id_ 2, id_ 5, id_ 6], #[], .ret #[par 0 0, par 0 1, par 0 2]⟩]
  == "GRAPH-ENTRY-CONTRACT"

-- the view comes back with its base pointer, not with one inside it
#guard one #[node 8 #[par 0 0] #[2] #[8]] #[res 0 0, par 0 1, par 0 2] == "MEMORY-RESOURCE-TRANSFER"

/-- two equal views -/
def two (ret : Array Value) : String :=
  run #[2, 4, 6, 2, 4, 6] #[2, 4, 6, 2, 4, 6]
    #[⟨#[id_ 2, id_ 4, id_ 6, id_ 2, id_ 4, id_ 6], #[], .ret ret⟩]

#guard two #[par 0 0, par 0 1, par 0 2, par 0 3, par 0 4, par 0 5] == "accepted"
#guard two #[par 0 3, par 0 4, par 0 5, par 0 0, par 0 1, par 0 2] == "MEMORY-RESOURCE-TRANSFER"
-- the other view's pointer
#guard two #[par 0 3, par 0 1, par 0 2, par 0 0, par 0 4, par 0 5] == "MEMORY-RESOURCE-TRANSFER"

-- a lent view is no stack storage, and `stack.alloc` makes no heap view
#guard run #[2, 4, 6] #[2, 4, 6] #[⟨#[id_ 2, id_ 4, id_ 6], #[node 11 #[par 0 1, par 0 2] #[]], .trap⟩]
  == "MEMORY-OWNER-TYPE"
#guard run #[] #[] #[⟨#[], #[node 7 #[] #[7, 4, 6] #[8, 8]], .trap⟩] == "MEMORY-OWNER-TYPE"
-- a memory token of another instance is another effect
#guard run #[2, 4, 11] #[2, 4, 11] #[⟨#[id_ 2, id_ 4, id_ 11], #[], .ret #[par 0 0, par 0 1, par 0 2]⟩]
  == "outside: pointer parameter that is not a heap view"
#guard one #[node 10 #[par 0 0, par 0 2] #[1, 11] #[8, 1]] (back (res 0 0 1)) == "outside: effect domain 1 instance"

-- a position that does not exist would name the next value
#guard one #[const, const] (back (res 0 0 1)) == "unread: value index"
#guard one #[const] (back (par 0 3)) == "unread: value index"

-- integers are not wrapped: an offset of 2^64 is out of bounds, not 0, and a checked integer operation is `prim`
#guard one #[node 8 #[par 0 0] #[2] #[18446744073709551616]] (back (par 0 2)) == "MEMORY-ADDRESS-BOUNDS"
#guard one #[const, node 79 #[res 0 0, res 0 0] #[1]] (back (par 0 2)) == "accepted"

/-- a value of one branch used after the join -/
def join : String :=
  verdict 2 4 #[
    ⟨#[id_ 2, id_ 4, id_ 6], #[const], .cbr (res 0 0) ⟨1, #[par 0 0, par 0 1, par 0 2]⟩
      ⟨2, #[par 0 0, par 0 1, par 0 2]⟩⟩,
    ⟨#[id_ 2, id_ 4, id_ 6], #[const], .br ⟨2, #[par 1 0, par 1 1, par 1 2]⟩⟩,
    ⟨#[id_ 2, id_ 4, id_ 6], #[node 1 #[res 1 0, res 1 0] #[1]], .ret #[par 2 0, par 2 1, par 2 2]⟩]

#guard join == "GRAPH-SSA-DOMINANCE"

/-! ## Calls -/

/-- a call of function `100 + k` -/
def call (k : UInt8) (operands : Array Value) (results : Array UInt8 := #[2, 4, 6]) : Store.Node :=
  ⟨5, some (id_ (100 + k)), 0, operands, results.map id_, #[]⟩

/-- the three parameters of a function on one view, and the three results of node `i` that gives it back -/
def lent : Array Value := #[par 0 0, par 0 1, par 0 2]
def got (i : Nat) : Array Value := #[res 0 i 0, res 0 i 1, res 0 i 2]

#guard one #[call 0 lent] (got 0) == "accepted"
#guard one #[call 0 lent, node 10 #[res 0 0, res 0 0 2] #[1, 6] #[8, 1]] #[res 0 0, res 0 0 1, res 0 1 1]
  == "accepted"
#guard one #[call 0 lent, call 0 (got 0)] (got 1) == "accepted"
#guard one #[call 2 lent #[1, 2, 4, 6]] #[res 0 0 1, res 0 0 2, res 0 0 3] == "accepted"

-- wrong callee: it takes two views, or there is no such function
#guard one #[call 1 lent] (got 0) == "GRAPH-CALL-CONTRACT"
#guard one #[call 9 lent] (got 0) == "depends"
-- the callee declares other results
#guard one #[call 0 lent #[2, 5, 6]] (got 0) == "GRAPH-CALL-CONTRACT"
-- wrong argument type: a read-only pointer for a read-write one
#guard one #[call 0 lent] (got 0) (ptr := 3) == "GRAPH-CALL-CONTRACT"
#guard one #[node 56 #[par 0 0] #[3], call 0 #[res 0 0, par 0 1, par 0 2]] (got 1) == "GRAPH-CALL-CONTRACT"
-- an uninitialized view for an initialized parameter
#guard one #[call 0 lent] (got 0) (view := 5) == "GRAPH-CALL-CONTRACT"
-- a view lent partially
#guard one #[node 8 #[par 0 0] #[2] #[8], call 0 #[res 0 0, par 0 1, par 0 2]] (got 1) == "HEAP-VIEW-CALL-BASE"
-- a view used after it was lent: the old token, and the old owner in another call
#guard one #[call 0 lent, node 10 #[par 0 0, par 0 2] #[1, 6] #[8, 1]] (got 0) == "MEMORY-EFFECT-LINEAR"
#guard one #[call 0 lent, call 0 lent] (got 1) == "HEAP-VIEW-CALL-OWNER"
#guard one #[call 0 lent] lent == "MEMORY-RESOURCE-TRANSFER"
-- a callee that does not give the view back cannot be called
#guard one #[call 3 lent #[1]] lent == "depends"

/-- a function on two lent views that calls the callee of two views with `operands` -/
def both (operands : Array Value) : String :=
  run #[2, 4, 6, 2, 4, 6] #[2, 4, 6, 2, 4, 6]
    #[⟨#[id_ 2, id_ 4, id_ 6, id_ 2, id_ 4, id_ 6], #[call 1 operands #[2, 4, 6, 2, 4, 6]],
      .ret #[res 0 0 0, res 0 0 1, res 0 0 2, res 0 0 3, res 0 0 4, res 0 0 5]⟩]

#guard both #[par 0 0, par 0 1, par 0 2, par 0 3, par 0 4, par 0 5] == "accepted"
-- the same view twice in one call
#guard both #[par 0 0, par 0 1, par 0 2, par 0 0, par 0 1, par 0 2] == "HEAP-VIEW-CALL-OWNER"

end Xax.TranslateExamples
