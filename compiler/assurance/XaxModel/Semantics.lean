import XaxModel.Syntax

/-! Small-step semantics. It does not consult the checker: every operation tests at run time whether it is allowed and
steps to `ub` when it is not, so a program the checker rejects can be run and seen to misbehave. -/

namespace Xax

/-- Why a step is undefined behavior. -/
inductive Bad
  /-- access outside the pointer's view or its storage (G1) -/
  | bounds
  /-- access without the permission it needs (G2) -/
  | permission
  /-- use of storage after its lifetime ended (G3) -/
  | lifetime
  /-- read of a byte never written (G4) -/
  | uninit
  /-- a linear token used twice, or left over when the function returns (G6) -/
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

/-- Consume one linear value; a second consumption is undefined behavior. -/
def consume (s : State) (id : Nat) : M State :=
  if s.used.contains id then .error (.ub .linear) else .ok { s with used := id :: s.used }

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
      let tid ← getTok s t
      let s' ← consume s oid
      let s'' ← consume s' tid
      .ok (push { s'' with mem := s''.mem.set st { c with live := false } } [])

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

/-- Return: the returned linear values are consumed, and then none may be left over. -/
def ret (vals : List Nat) (s : State) : M State := do
  let vs ← vals.mapM (getVal s)
  let s' ← consumeAll s (linIds vs)
  need ((List.range s'.next).all (fun id => s'.used.contains id)) .linear
  .ok s'

def Config.ofFault {α} (k : α → Config) : M α → Config
  | .ok a => k a
  | .error .trap => .trapped
  | .error (.ub why) => .ub why

def execTerm (p : Program) (t : Term) (s : State) : Config :=
  match t with
  | .br e => .ofFault .run (jump p e s)
  | .cbr c t f => .ofFault .run (do
      let x ← getInt s c
      jump p (if x ≠ 0 then t else f) s)
  | .ret vals => .ofFault .done (ret vals s)
  | .trap => .trapped

/-- One step. `done`, `trapped` and `ub` are final. `chosen` is the result of a `prim` node at this step. -/
def step (p : Program) (c : Config) (chosen : Nat := 0) : Config :=
  match c with
  | .run s =>
      match p.blocks[s.block]? with
      | none => .ub .stuck
      | some b =>
        match b.nodes[s.pc]? with
        | some n => .ofFault .run (exec n s chosen)
        | none => execTerm p b.term s
  | c => c

/-- `n` steps. `choose` gives the result of each `prim` node, so a theorem about every `choose` is about every value
such an operation can give. -/
def run (p : Program) (n : Nat) (c : Config) (choose : Nat → Nat := fun _ => 0) : Config :=
  match n with
  | 0 => c
  | n + 1 => run p n (step p c (choose n)) choose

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

def init (p : Program) (args : List Arg) : Config :=
  .run (initFrom ⟨p.entry, 0, [], [], 0, []⟩ p.inputs args)

end Xax
