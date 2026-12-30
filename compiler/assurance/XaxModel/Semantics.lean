import XaxModel.Syntax

/-! Small-step semantics. It does not consult the checker: every operation tests at run time whether it is allowed and
steps to `ub` when it is not, so a program the checker rejects can be run and seen to misbehave. A call pushes the
caller on a stack and a return pops it. -/

namespace Xax

/-- Why a step is undefined behavior. -/
inductive Bad
  /-- access outside the pointer's view or its storage (G1) -/
  | bounds
  /-- access without the permission it needs (G2) -/
  | permission
  /-- use of storage after its lifetime ended, or a function ending storage of a caller (G3) -/
  | lifetime
  /-- read of a byte never written (G4) -/
  | uninit
  /-- a linear token used twice or taken from a caller, or left over when its function returns (G6) -/
  | linear
  /-- no rule applies: a missing value, a value of the wrong kind, a missing block -/
  | stuck
deriving DecidableEq, Repr

/-- A run-time value. `own` and `tok` carry an identity, which is how a second use or a drop is seen. `ptr` holds the
storage, the byte offset in it, the length of the view from that offset, and the permission. -/
inductive Val
  | int (n : Nat)
  | ptr (s off ext : Nat) (perm : Perm)
  | own (id : Nat) (s : Option Nat)
  | tok (id s : Nat)
deriving DecidableEq, Repr

def Val.ty : Val → Ty
  | .int _ => .int
  | .ptr .. => .ptr
  | .own .. => .own
  | .tok .. => .tok

/-- The identity of a linear value. -/
def Val.linId : Val → Option Nat
  | .own id _ => some id
  | .tok id _ => some id
  | _ => none

/-- One storage object: its bytes (`none` = never written) and whether its lifetime is running. -/
structure Cell where
  bytes : List (Option Nat)
  live : Bool
deriving DecidableEq, Repr

/-- A caller waiting at a call node. -/
structure Frame where
  fn : Func
  block : Nat
  pc : Nat
  env : List Val
  base : Nat
  memBase : Nat
  /-- for each input of the function it called, the storage lent to it -/
  lent : List (Option Nat)
deriving DecidableEq, Repr

structure State where
  /-- current block and next node -/
  block : Nat
  pc : Nat
  env : List Val
  mem : List Cell
  /-- number of linear values created so far -/
  next : Nat
  /-- linear values consumed so far -/
  used : List Nat
  /-- the function that runs -/
  fn : Func
  /-- the first linear value of this call: those before it belong to callers -/
  base : Nat
  /-- the first storage object of this call: those before it belong to callers -/
  memBase : Nat
  /-- the callers, the nearest first -/
  stack : List Frame
deriving DecidableEq, Repr

/-- The two ways one operation can fail to continue. -/
inductive Fault
  | trap
  | ub (why : Bad)
deriving DecidableEq, Repr

inductive Config
  | run (s : State)
  | done (s : State)
  | trapped
  | ub (why : Bad)
deriving DecidableEq, Repr

abbrev M := Except Fault

def stuck {α} : M α := .error (.ub .stuck)

def getVal (s : State) (i : Nat) : M Val :=
  match s.env[i]? with
  | some v => .ok v
  | none => stuck

def getInt (s : State) (i : Nat) : M Nat :=
  match s.env[i]? with
  | some (.int n) => .ok n
  | _ => stuck

def getPtr (s : State) (i : Nat) : M (Nat × Nat × Nat × Perm) :=
  match s.env[i]? with
  | some (.ptr st off ext perm) => .ok (st, off, ext, perm)
  | _ => stuck

def getOwn (s : State) (i : Nat) : M (Nat × Nat) :=
  match s.env[i]? with
  | some (.own id (some st)) => .ok (id, st)
  | _ => stuck

def getTok (s : State) (i : Nat) : M Nat :=
  match s.env[i]? with
  | some (.tok id _) => .ok id
  | _ => stuck

/-- Storage that must be alive. -/
def cellFor (s : State) (st : Nat) : M Cell :=
  match s.mem[st]? with
  | some c => if c.live then .ok c else .error (.ub .lifetime)
  | none => stuck

def need (ok : Bool) (why : Bad) : M Unit :=
  if ok then .ok () else .error (.ub why)

/-- Consume one linear value. A second consumption, or consuming a caller's value, is undefined behavior. -/
def consume (s : State) (id : Nat) : M State :=
  if s.used.contains id || decide (id < s.base) then .error (.ub .linear) else .ok { s with used := id :: s.used }

def readByte (c : Cell) (at_ : Nat) : Option Nat := (c.bytes[at_]?).join

/-- Little-endian read of `size` bytes. -/
def readBytes (c : Cell) (at_ size : Nat) : M Nat :=
  if at_ + size ≤ c.bytes.length then
    if (List.range size).all (fun k => (readByte c (at_ + k)).isSome) then
      .ok ((List.range size).foldr (fun k acc => (readByte c (at_ + k)).getD 0 + 256 * acc) 0)
    else .error (.ub .uninit)
  else .error (.ub .bounds)

def writtenCell (c : Cell) (at_ size v : Nat) : Cell :=
  { c with bytes := c.bytes.mapIdx fun i b =>
      if at_ ≤ i ∧ i < at_ + size then some (v / 256 ^ (i - at_) % 256) else b }

/-- Little-endian write of `size` bytes. -/
def writeBytes (s : State) (st : Nat) (c : Cell) (at_ size v : Nat) : M State :=
  if at_ + size ≤ c.bytes.length then .ok { s with mem := s.mem.set st (writtenCell c at_ size v) }
  else .error (.ub .bounds)

/-- Append results and move to the next node. -/
def push (s : State) (vs : List Val) : State := { s with env := s.env ++ vs, pc := s.pc + 1 }

/-- Append a new memory token for storage `st`. -/
def pushTok (s : State) (vs : List Val) (st : Nat) : State :=
  { push s (vs ++ [.tok s.next st]) with next := s.next + 1 }

/-- One operation. -/
def exec (n : Node) (s : State) (chosen : Nat := 0) : M State :=
  match n with
  | .const k => .ok (push s [.int k])
  | .prim args => do
      let _ ← args.mapM (getInt s)
      .ok (push s [.int chosen])
  | .add a b => do
      let x ← getInt s a
      let y ← getInt s b
      .ok (push s [.int (x + y)])
  | .lt a b => do
      let x ← getInt s a
      let y ← getInt s b
      .ok (push s [.int (if x < y then 1 else 0)])
  | .alloc size perm =>
      let st := s.mem.length
      .ok { push s [.ptr st 0 size perm, .own s.next (some st), .tok (s.next + 1) st] with
        mem := s.mem ++ [⟨List.replicate size none, true⟩], next := s.next + 2 }
  | .offset p k => do
      let (st, off, ext, perm) ← getPtr s p
      .ok (push s [.ptr st (off + k) (ext - k) perm])
  | .cast p q => do
      let (st, off, ext, perm) ← getPtr s p
      -- a cast cannot grant what the source pointer did not have
      .ok (push s [.ptr st off ext (perm.inter q)])
  | .load p t size => do
      let (st, off, ext, perm) ← getPtr s p
      let c ← cellFor s st
      need perm.read .permission
      need (size ≤ ext) .bounds
      let id ← getTok s t
      let s' ← consume s id
      let v ← readBytes c off size
      .ok (pushTok s' [.int v] st)
  | .store p v t size => do
      let (st, off, ext, perm) ← getPtr s p
      let c ← cellFor s st
      need perm.write .permission
      need (size ≤ ext) .bounds
      let x ← getInt s v
      let id ← getTok s t
      let s' ← consume s id
      let s'' ← writeBytes s' st c off size x
      .ok (pushTok s'' [] st)
  | .loadAt p i t size => do
      let (st, off, ext, perm) ← getPtr s p
      let c ← cellFor s st
      need perm.read .permission
      let k ← getInt s i
      if k + size ≤ ext then
        let id ← getTok s t
        let s' ← consume s id
        let v ← readBytes c (off + k) size
        .ok (pushTok s' [.int v] st)
      else .error .trap
  | .storeAt p i v t size => do
      let (st, off, ext, perm) ← getPtr s p
      let c ← cellFor s st
      need perm.write .permission
      let k ← getInt s i
      let x ← getInt s v
      if k + size ≤ ext then
        let id ← getTok s t
        let s' ← consume s id
        let s'' ← writeBytes s' st c (off + k) size x
        .ok (pushTok s'' [] st)
      else .error .trap
  | .endLife o t => do
      let (oid, st) ← getOwn s o
      let c ← cellFor s st
      -- a function can end only the storage its own call made
      need (decide (s.memBase ≤ st)) .lifetime
      let tid ← getTok s t
      let s' ← consume s oid
      let s'' ← consume s' tid
      .ok (push { s'' with mem := s''.mem.set st { c with live := false } } [])
  -- `step` runs a call: it needs the module
  | .call _ _ => stuck

/-- The linear identities among some values. -/
def linIds (vs : List Val) : List Nat := vs.filterMap Val.linId

/-- Follow an edge: the arguments become the whole environment of the target block. Passing one linear value twice
duplicates it. -/
def jump (p : Program) (e : Edge) (s : State) : M State := do
  let vals ← e.args.mapM (getVal s)
  match p.blocks[e.target]? with
  | none => stuck
  | some b =>
    if vals.map Val.ty = b.params then
      need (decide (linIds vals).Nodup && (linIds vals).all (fun id => !s.used.contains id)) .linear
      .ok { s with block := e.target, pc := 0, env := vals }
    else stuck

def consumeAll (s : State) : List Nat → M State
  | [] => .ok s
  | id :: ids => do
      let s' ← consume s id
      consumeAll s' ids

/-- Return: the returned linear values are consumed, and then none of this call's may be left over. -/
def ret (vals : List Nat) (s : State) : M State := do
  let vs ← vals.mapM (getVal s)
  let s' ← consumeAll s (linIds vs)
  need ((List.range s'.next).all (fun id => decide (id < s'.base) || s'.used.contains id)) .linear
  .ok s'

def Config.ofFault {α} (k : α → Config) : M α → Config
  | .ok a => k a
  | .error .trap => .trapped
  | .error (.ub why) => .ub why

/-! ## Calls

A call takes the arguments from the caller and hands the callee new linear values for the same storage; a return does
the reverse. Each side checks what it is given. -/

/-- What passes between a caller and a callee. -/
inductive Item
  | int (n : Nat)
  | view (s size : Nat) (perm : Perm)
deriving DecidableEq, Repr

/-- A token and the storage it is for. -/
def getTokAt (s : State) (i : Nat) : M (Nat × Nat) :=
  match s.env[i]? with
  | some (.tok id st) => .ok (id, st)
  | _ => stuck

def written (c : Cell) : Bool := c.bytes.all (·.isSome)

/-- Take the arguments for the callee's inputs. A lent view must be a whole live storage of the declared size, grant the
declared permission and, if declared initialized, be written; its owner and token are consumed. -/
def lend (s : State) : List Input → List Nat → M (State × List Item)
  | [], [] => .ok (s, [])
  | .int :: is, a :: as => do
      let n ← getInt s a
      let (s', items) ← lend s is as
      .ok (s', .int n :: items)
  | .view size (some perm) init :: is, p :: o :: t :: as => do
      let (st, off, ext, q) ← getPtr s p
      let c ← cellFor s st
      need (off == 0 && ext == size && c.bytes.length == size) .bounds
      need (perm.inter q == perm) .permission
      need (!init || written c) .uninit
      let (oid, ost) ← getOwn s o
      let (tid, tst) ← getTokAt s t
      need (ost == st && tst == st) .linear
      let s₁ ← consume s oid
      let s₂ ← consume s₁ tid
      let (s', items) ← lend s₂ is as
      .ok (s', .view st size perm :: items)
  | _, _ => stuck

/-- Append what was taken as new values. -/
def hand (s : State) : List Item → State
  | [] => s
  | .int n :: items => hand { s with env := s.env ++ [.int n] } items
  | .view st size perm :: items =>
      hand { s with env := s.env ++ [.ptr st 0 size perm, .own s.next (some st), .tok (s.next + 1) st],
                    next := s.next + 2 } items

/-- The storage each item lends. -/
def Item.storage : Item → Option Nat
  | .int _ => none
  | .view s _ _ => some s

def enterCall (md : Module) (f : Nat) (args : List Nat) (s : State) : M State :=
  match md.fn f with
  | none => stuck
  | some g => do
      let (s', items) ← lend s g.body.inputs args
      let inner := hand { s' with fn := g, block := g.body.entry, pc := 0, env := [], base := s'.next,
                                  memBase := s'.mem.length,
                                  stack := ⟨s.fn, s.block, s.pc, s.env, s.base, s.memBase, items.map Item.storage⟩ ::
                                    s.stack } items
      match g.body.blocks[g.body.entry]? with
      | some b => if inner.env.map Val.ty = b.params then .ok inner else stuck
      | none => stuck

/-- What a returning callee gives back, as it declares. A view comes back as the storage that was lent for it. -/
def collect (s : State) (inputs : List Input) (lent : List (Option Nat)) : List Output → List Nat → M (List Item)
  | [], [] => .ok []
  | .int :: os, v :: vs => do
      let n ← getInt s v
      .ok (.int n :: (← collect s inputs lent os vs))
  | .view i perm :: os, p :: o :: t :: vs =>
      match inputs[i]?, (lent[i]?).join with
      | some (.view size _ init), some st => do
          let (pst, off, ext, q) ← getPtr s p
          let c ← cellFor s st
          let (_, ost) ← getOwn s o
          let (_, tst) ← getTokAt s t
          need (pst == st && ost == st && tst == st) .linear
          need (off == 0 && ext == size) .bounds
          need (perm.inter q == perm) .permission
          need (!init || written c) .uninit
          .ok (.view st size perm :: (← collect s inputs lent os vs))
      | _, _ => stuck
  | _, _ => stuck

/-- Return to the caller `F`. -/
def back (F : Frame) (rest : List Frame) (vals : List Nat) (s : State) : M State := do
  let items ← collect s s.fn.body.inputs F.lent s.fn.outputs vals
  let s' ← ret vals s
  .ok (hand { s' with fn := F.fn, block := F.block, pc := F.pc + 1, env := F.env, base := F.base,
                      memBase := F.memBase, stack := rest } items)

def execTerm (t : Term) (s : State) : Config :=
  match t with
  | .br e => .ofFault .run (jump s.fn.body e s)
  | .cbr c t f => .ofFault .run (do
      let x ← getInt s c
      jump s.fn.body (if x ≠ 0 then t else f) s)
  | .ret vals =>
      match s.stack with
      | [] => .ofFault .done (ret vals s)
      | F :: rest => .ofFault .run (back F rest vals s)
  | .trap => .trapped

/-- One step in module `md`. `done`, `trapped` and `ub` are final; a trap in any function ends the program. `chosen` is
the result of a `prim` node at this step. -/
def step (md : Module) (c : Config) (chosen : Nat := 0) : Config :=
  match c with
  | .run s =>
      match s.fn.body.blocks[s.block]? with
      | none => .ub .stuck
      | some b =>
        match b.nodes[s.pc]? with
        | some (.call f args) => .ofFault .run (enterCall md f args s)
        | some n => .ofFault .run (exec n s chosen)
        | none => execTerm b.term s
  | c => c

/-- `n` steps. `choose` gives the result of each `prim` node, so a theorem about every `choose` is about every value
such an operation can give. -/
def run (md : Module) (n : Nat) (c : Config) (choose : Nat → Nat := fun _ => 0) : Config :=
  match n with
  | 0 => c
  | n + 1 => run md n (step md c (choose n)) choose

/-! ## Initial states -/

/-- The argument for one input: the integer, or the bytes of the lent storage. -/
inductive Arg
  | int (n : Nat)
  | linear
  | storage (bytes : List (Option Nat))
deriving DecidableEq, Repr

def Arg.fits : Input → Arg → Prop
  | .int, .int _ => True
  | .linear, .linear => True
  | .storage size _ init, .storage bytes =>
      bytes.length = size ∧ (init = true → ∀ b ∈ bytes, b.isSome = true)
  | .view size _ init, .storage bytes =>
      bytes.length = size ∧ (init = true → ∀ b ∈ bytes, b.isSome = true)
  | _, _ => False

/-- The arguments match the inputs one for one. -/
def Matches : List Input → List Arg → Prop
  | [], [] => True
  | i :: is, a :: as => Arg.fits i a ∧ Matches is as
  | _, _ => False

def initInput (s : State) : Input → Arg → State
  | .int, .int n => { s with env := s.env ++ [.int n] }
  | .linear, .linear => { s with env := s.env ++ [.own s.next none], next := s.next + 1 }
  | .storage size ptr _, .storage bytes
  | .view size ptr _, .storage bytes =>
      let st := s.mem.length
      let ptrs := match ptr with
        | some perm => [Val.ptr st 0 size perm]
        | none => []
      { s with
        env := s.env ++ ptrs ++ [.own s.next (some st), .tok (s.next + 1) st]
        mem := s.mem ++ [⟨bytes, true⟩]
        next := s.next + 2 }
  | _, _ => s

def initFrom (s : State) : List Input → List Arg → State
  | i :: is, a :: as => initFrom (initInput s i a) is as
  | _, _ => s

/-- The state before function `p` runs, called from outside the module. -/
def init (p : Program) (args : List Arg) : Config :=
  .run (initFrom ⟨p.entry, 0, [], [], 0, [], ⟨p, []⟩, 0, 0, []⟩ p.inputs args)

end Xax
