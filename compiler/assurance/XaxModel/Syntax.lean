/-! Programs of the core calculus: the memory subset of an XAX function graph, and modules of such functions that call
each other.

A value is named by its position in the current block's environment: the block parameters first, then each node's
results in order. There is no use of a value from another block. -/

namespace Xax

/-- Pointer permission (`ptr<space,T,permission,alignment>`): may read, may write. -/
structure Perm where
  read : Bool
  write : Bool
deriving DecidableEq, Repr

namespace Perm
abbrev ro : Perm := ⟨true, false⟩
abbrev wo : Perm := ⟨false, true⟩
abbrev rw : Perm := ⟨true, true⟩
/-- What both permissions grant. -/
def inter (a b : Perm) : Perm := ⟨a.read && b.read, a.write && b.write⟩
end Perm

/-- Value types. `own` (a `resource<K,state>`) and `tok` (an `effect<memory>` token) are linear. -/
inductive Ty | int | ptr | own | tok
deriving DecidableEq, Repr

/-- Operations. Natural-number fields are environment positions unless named `size`, `k` or `n`. -/
inductive Node
  /-- integer constant -/
  | const (n : Nat)
  /-- any other operation on integers: it takes integers and gives one integer of any value -/
  | prim (args : List Nat)
  /-- integer addition (not wrapping) -/
  | add (a b : Nat)
  /-- `1` if `a < b`, else `0` -/
  | lt (a b : Nat)
  /-- `stack.alloc`: `size` bytes, uninitialized. Results: pointer, owner, memory token. -/
  | alloc (size : Nat) (perm : Perm)
  /-- `address.offset` by the constant `k` -/
  | offset (p k : Nat)
  /-- `pointer.cast` to permission `perm` -/
  | cast (p : Nat) (perm : Perm)
  /-- `load.bits.le`: statically proved access. Results: integer, token. -/
  | load (p t size : Nat)
  /-- `store.bits.le`: statically proved access. Result: token. -/
  | store (p v t size : Nat)
  /-- `checked.load.bits.le` at the dynamic byte offset `i`; traps when out of bounds. Results: integer, token. -/
  | loadAt (p i t size : Nat)
  /-- `checked.store.bits.le`; traps when out of bounds. Result: token. -/
  | storeAt (p i v t size : Nat)
  /-- `stack.end`: consumes the owner and the token. -/
  | endLife (o t : Nat)
  /-- a direct call of function `f` of the module. `args` follow its inputs: one value for an integer, pointer, owner
  and token for a lent view. Results: as `f` declares them. -/
  | call (f : Nat) (args : List Nat)
deriving DecidableEq, Repr

/-- A control edge: target block and the arguments bound to its parameters. -/
structure Edge where
  target : Nat
  args : List Nat
deriving DecidableEq, Repr

inductive Term
  | br (e : Edge)
  | cbr (c : Nat) (t f : Edge)
  | ret (vals : List Nat)
  | trap
deriving DecidableEq, Repr

structure Block where
  params : List Ty
  nodes : List Node
  term : Term
deriving DecidableEq, Repr

/-- A function input. -/
inductive Input
  /-- one integer parameter -/
  | int
  /-- one linear parameter with no storage (a generic linear resource) -/
  | linear
  /-- storage the caller lends: an optional pointer of permission `ptr`, then its owner, then its memory token.
  The function must give the owner and the token back. `init` says the caller initialized all `size` bytes. -/
  | storage (size : Nat) (ptr : Option Perm) (init : Bool)
  /-- a heap view the caller lends: as `storage`, but a `trap` need not give it back. `init` says the view type
  declares all `size` bytes initialized. -/
  | view (size : Nat) (ptr : Option Perm) (init : Bool)
deriving DecidableEq, Repr

structure Program where
  inputs : List Input
  blocks : List Block
  entry : Nat
deriving DecidableEq, Repr

/-- A declared result of a function that can be called. -/
inductive Output
  | int
  /-- lent view `input` given back: its base pointer with permission `perm`, its owner and its token -/
  | view (input : Nat) (perm : Perm)
deriving DecidableEq, Repr

structure Func where
  body : Program
  outputs : List Output
deriving DecidableEq, Repr

/-- The functions that can be called, by number. `none` is a function that is not available: a call of it is rejected. -/
abbrev Module := Array (Option Func)

def Module.fn (M : Module) (f : Nat) : Option Func := (M[f]?).join

end Xax
