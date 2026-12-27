import XaxModel.Syntax

/-! The executable checker, after the reference verifier (`compiler/reference/xax_compiler.py`:
`_verify_memory_node`, `_merge_block_facts`, `_verify_linear_flow`, `_parse_graph_uncached`). It does not import the
semantics. -/

namespace Xax

/-- Where a storage object comes from: a lent input, or a `stack.alloc` node. One site names many storage objects
over a run (a loop allocates again). -/
inductive Site
  | input (i : Nat)
  | node (block index : Nat)
  /-- lent heap view `i`; `full` says all of its bytes are initialized -/
  | view (i : Nat) (full : Bool)
deriving DecidableEq, Repr

/-- Every byte of this storage is initialized, whatever a token fact lists. A view's size can be very large, so its
bytes are not listed one by one. -/
def Site.full : Site → Bool
  | .view _ f => f
  | _ => false

/-- `_PointerFact`: storage, offset in it, proven extent, permission. -/
structure PF where
  site : Site
  off : Nat
  ext : Nat
  perm : Perm
deriving DecidableEq, Repr

/-- What is known about one value of the environment. `none` is a value whose fact a join dropped: it still exists,
and a linear one must still be passed on, but no memory operation accepts it. -/
inductive Fact
  | int
  | ptr (f : Option PF)
  | own (x : Option Site)
  /-- site and the set of initialized byte offsets (`_EffectFact`) -/
  | tok (f : Option (Site × List Nat))
  /-- a linear value already consumed (`effect_consumers`, `owner_consumers`) -/
  | spent
deriving DecidableEq, Repr

def Fact.ty : Fact → Option Ty
  | .int => some .int
  | .ptr _ => some .ptr
  | .own _ => some .own
  | .tok _ => some .tok
  | .spent => none

def Fact.linear : Fact → Bool
  | .own _ => true
  | .tok _ => true
  | _ => false

/-- `_BlockFacts`, plus one fact per value of the environment. `live` holds the allocated sites, `ended` the sites
whose lifetime ended on some path here. -/
structure AState where
  env : List Fact
  live : List Site
  ended : List Site
deriving DecidableEq, Repr

/-- Why the checker rejects. `Rule.name` gives the verifier's rule name. -/
inductive Rule
  | provenance | lifetimeLive | lifetimeEnd | effectLinear | effectProven | effectProvenance | ownerProven | bounds
  | addressBounds | writePermission | readPermission | castGain | initialized | checkedInitialized
  | linearContinuation | eachControlPath | resourceTransfer | blockParameters | branchTarget | cbrCondition
  | valueDefined | opType | fixpoint
deriving DecidableEq, Repr

def Rule.name : Rule → String
  | .provenance => "MEMORY-PROVENANCE-PROVEN"
  | .lifetimeLive => "MEMORY-LIFETIME-LIVE"
  | .lifetimeEnd => "MEMORY-LIFETIME-EXPLICIT-END"
  | .effectLinear => "MEMORY-EFFECT-LINEAR"
  | .effectProven => "MEMORY-EFFECT-PROVEN"
  | .effectProvenance => "MEMORY-EFFECT-PROVENANCE"
  | .ownerProven => "MEMORY-OWNER-PROVEN"
  | .bounds => "MEMORY-BOUNDS"
  | .addressBounds => "MEMORY-ADDRESS-BOUNDS"
  | .writePermission => "MEMORY-WRITE-PERMISSION"
  | .readPermission => "MEMORY-READ-PERMISSION"
  | .castGain => "MEMORY-POINTER-CAST-NO-AUTHORITY-GAIN"
  | .initialized => "MEMORY-INITIALIZED"
  | .checkedInitialized => "MEMORY-CHECKED-LOAD-INITIALIZED-VIEW"
  | .linearContinuation => "RESOURCE-LINEAR-CONTINUATION"
  | .eachControlPath => "RESOURCE-EACH-CONTROL-PATH"
  | .resourceTransfer => "MEMORY-RESOURCE-TRANSFER"
  | .blockParameters => "GRAPH-BLOCK-PARAMETERS"
  | .branchTarget => "GRAPH-BRANCH-TARGET"
  | .cbrCondition => "GRAPH-CBR-CONDITION"
  | .valueDefined => "GRAPH-VALUE-DEFINED"
  | .opType => "GRAPH-OP-TYPE"
  | .fixpoint => "MEMORY-FACT-FIXPOINT"

abbrev R := Except Rule

def req (ok : Bool) (r : Rule) : R Unit := if ok then .ok () else .error r

def AState.get (A : AState) (i : Nat) : R Fact :=
  match A.env[i]? with
  | some f => .ok f
  | none => .error .valueDefined

def AState.push (A : AState) (fs : List Fact) : AState := { A with env := A.env ++ fs }

/-- `pointer()`: a pointer with a known fact into storage whose lifetime has not ended. -/
def aPtr (A : AState) (i : Nat) : R PF := do
  match ← A.get i with
  | .ptr (some f) => do
      req (!A.ended.contains f.site) .lifetimeLive
      .ok f
  | .ptr none => .error .provenance
  | _ => .error .opType

def aInt (A : AState) (i : Nat) : R Unit := do
  match ← A.get i with
  | .int => .ok ()
  | _ => .error .opType

/-- `consume_effect`: take the token; it must be for storage `x`. Returns the initialized set. -/
def aTok (A : AState) (t : Nat) (x : Site) : R (List Nat × AState) := do
  match ← A.get t with
  | .tok (some (y, bytes)) => do
      req (x = y) .effectProvenance
      .ok (bytes, { A with env := A.env.set t .spent })
  | .tok none => .error .effectProven
  | .spent => .error .effectLinear
  | _ => .error .opType

/-- All of `[start, start + size)` is initialized. -/
def covered (bytes : List Nat) (start size : Nat) : Bool :=
  (List.range size).all fun k => bytes.contains (start + k)

/-- Forget every fact that names site `x`: it is about to name a new storage object. -/
def Fact.kill (x : Site) : Fact → Fact
  | .ptr (some f) => if f.site = x then .ptr none else .ptr (some f)
  | .own (some y) => if y = x then .own none else .own (some y)
  | .tok (some (y, b)) => if y = x then .tok none else .tok (some (y, b))
  | f => f

/-- One operation at node `k` of block `bi`. -/
def transfer (bi k : Nat) (n : Node) (A : AState) : R AState :=
  match n with
  | .const _ => .ok (A.push [.int])
  | .prim args => do
      args.forM (aInt A)
      .ok (A.push [.int])
  | .add a b => do
      aInt A a
      aInt A b
      .ok (A.push [.int])
  | .lt a b => do
      aInt A a
      aInt A b
      .ok (A.push [.int])
  | .alloc size perm => do
      let x := Site.node bi k
      req (!(A.live.contains x && !A.ended.contains x)) .lifetimeEnd
      .ok { env := A.env.map (Fact.kill x) ++ [.ptr (some ⟨x, 0, size, perm⟩), .own (some x), .tok (some (x, []))]
            live := x :: A.live
            ended := A.ended.filter (· != x) }
  | .offset p d => do
      let f ← aPtr A p
      req (d ≤ f.ext) .addressBounds
      .ok (A.push [.ptr (some ⟨f.site, f.off + d, f.ext - d, f.perm⟩)])
  | .cast p q => do
      match ← A.get p with
      | .ptr none => .ok (A.push [.ptr none])
      | _ => do
        let f ← aPtr A p
        req (f.perm.inter q = q) .castGain
        .ok (A.push [.ptr (some ⟨f.site, f.off, f.ext, q⟩)])
  | .load p t size => do
      let f ← aPtr A p
      req (size ≤ f.ext) .bounds
      req f.perm.read .readPermission
      let (bytes, A) ← aTok A t f.site
      req (f.site.full || covered bytes f.off size) .initialized
      .ok (A.push [.int, .tok (some (f.site, bytes))])
  | .store p v t size => do
      let f ← aPtr A p
      req (size ≤ f.ext) .bounds
      req f.perm.write .writePermission
      aInt A v
      let (bytes, A) ← aTok A t f.site
      .ok (A.push [.tok (some (f.site,
        if f.site.full then bytes else bytes ++ (List.range size).map (f.off + ·)))])
  | .loadAt p i t _ => do
      let f ← aPtr A p
      req f.perm.read .readPermission
      aInt A i
      let (bytes, A) ← aTok A t f.site
      -- the offset is unknown, so the whole view must be initialized
      req (f.site.full || covered bytes f.off f.ext) .checkedInitialized
      .ok (A.push [.int, .tok (some (f.site, bytes))])
  | .storeAt p i v t _ => do
      let f ← aPtr A p
      req f.perm.write .writePermission
      aInt A i
      aInt A v
      let (bytes, A) ← aTok A t f.site
      -- and a store at an unknown offset initializes nothing that can be named
      .ok (A.push [.tok (some (f.site, bytes))])
  | .endLife o t => do
      let x ← match ← A.get o with
        | .own (some x) => .ok x
        | .own none => .error .ownerProven
        | .spent => .error .lifetimeLive
        | _ => .error .opType
      req (!A.ended.contains x) .lifetimeLive
      let (_, A) ← aTok A t x
      .ok { A with env := A.env.set o .spent, ended := x :: A.ended }

/-! ## Terminators -/

def linearAt (A : AState) (i : Nat) : Bool := (A.env[i]?.map Fact.linear).getD false

/-- The arguments of one edge or return: none consumed, no linear value twice, and no linear value left behind
(`_verify_linear_flow`; `drop` is the rule that names a value left behind). -/
def checkArgs (A : AState) (args : List Nat) (drop : Rule) : R (List Fact) := do
  let fs ← args.mapM A.get
  req (fs.all (· != .spent)) .linearContinuation
  req (decide (args.filter (linearAt A)).Nodup) .linearContinuation
  req ((List.range A.env.length).all fun i => !linearAt A i || args.contains i) drop
  .ok fs

def sub (a b : List Site) : List Site := a.filter fun x => !b.contains x

def checkEdge (p : Program) (A : AState) (e : Edge) (drop : Rule) : R (Nat × AState) := do
  let fs ← checkArgs A e.args drop
  match p.blocks[e.target]? with
  | none => .error .branchTarget
  | some b => do
      req (fs.map Fact.ty = b.params.map some) .blockParameters
      .ok (e.target, ⟨fs, sub A.live A.ended, A.ended⟩)

/-- Lent storage comes back: its owner and its token are among the returned values. -/
def returnsStorage (A : AState) (vals : List Nat) (x : Site) : Bool :=
  (vals.any fun v => A.env[v]? == some (.own (some x))) &&
  (vals.any fun v => match A.env[v]? with
    | some (.tok (some (y, _))) => y == x
    | _ => false)

/-- A lent view comes back whole: its base pointer, its owner and its token are returned next to each other. -/
def returnsWhole (A : AState) (vals : List Nat) (x : Site) (size : Nat) (perm : Perm) : Bool :=
  let at_ (k : Nat) := vals[k]?.bind (A.env[·]?)
  (List.range vals.length).any fun j =>
    at_ j == some (.ptr (some ⟨x, 0, size, perm⟩)) && at_ (j + 1) == some (.own (some x)) &&
    match at_ (j + 2) with
    | some (.tok (some (y, _))) => y == x
    | _ => false

/-- Every lent view comes back whole, and equal views come back in the order they were lent. -/
def returnsViews (p : Program) (A : AState) (vals : List Nat) : Bool :=
  let ownAt (x : Site) := vals.findIdx fun v => A.env[v]? == some (.own (some x))
  (List.range p.inputs.length).all fun i =>
    match p.inputs[i]? with
    | some (.view size (some perm) init) =>
        returnsWhole A vals (.view i init) size perm &&
        (List.range i).all fun k => p.inputs[k]? != some (.view size (some perm) init) ||
          decide (ownAt (.view k init) < ownAt (.view i init))
    | _ => true

/-- The storage a caller lends through input `i`. -/
def lentSite (i : Nat) : Input → Option Site
  | .storage .. => some (.input i)
  | .view _ _ init => some (.view i init)
  | _ => none

def lentSites (p : Program) : List Site :=
  (List.range p.inputs.length).filterMap fun i => p.inputs[i]?.bind (lentSite i)

def Input.isStorage : Input → Bool
  | .storage .. => true
  | _ => false

/-- The terminator: the facts each outgoing edge carries. -/
def checkTerm (p : Program) (A : AState) : Term → R (List (Nat × AState))
  | .br e => do
      let o ← checkEdge p A e .linearContinuation
      .ok [o]
  | .cbr c t f => do
      req (A.env[c]? == some .int) .cbrCondition
      let o₁ ← checkEdge p A t .eachControlPath
      let o₂ ← checkEdge p A f .eachControlPath
      .ok [o₁, o₂]
  | .ret vals => do
      req (sub A.live A.ended == []) .lifetimeEnd
      req ((lentSites p).all (returnsStorage A vals)) .resourceTransfer
      req (returnsViews p A vals) .resourceTransfer
      let _ ← checkArgs A vals .linearContinuation
      .ok []
  | .trap => do
      req (sub A.live A.ended == []) .lifetimeEnd
      -- a trap ends the program; lent stack storage must still go back, a lent view need not
      req (p.inputs.all fun x => !x.isStorage) .resourceTransfer
      req (A.env.all fun f => match f with | .own (some (.view _ _)) => true | .own _ => false | _ => true)
        .linearContinuation
      .ok []

/-- The rest of a block, from node `k`. -/
def flow (p : Program) (bi : Nat) (t : Term) : Nat → List Node → AState → R (List (Nat × AState))
  | _, [], A => checkTerm p A t
  | k, n :: ns, A => do
      let A' ← transfer bi k n A
      flow p bi t (k + 1) ns A'

/-! ## Joins -/

/-- Keep only what both edges prove. -/
def Fact.meet : Fact → Fact → Fact
  | .int, .int => .int
  | .ptr a, .ptr b => .ptr (if a = b then a else none)
  | .own a, .own b => .own (if a = b then a else none)
  | .tok (some (x, a)), .tok (some (y, b)) =>
      .tok (if x = y then some (x, a.filter b.contains) else none)
  | .tok _, .tok _ => .tok none
  | _, _ => .spent

/-- `g` claims no more than `o` proves. -/
def Fact.le : Fact → Fact → Bool
  | .int, .int => true
  | .ptr g, .ptr o => g == none || g == o
  | .own g, .own o => g == none || g == o
  | .tok none, .tok _ => true
  | .tok (some (x, g)), .tok (some (y, o)) => x == y && g.all o.contains
  | _, _ => false

def union (a b : List Site) : List Site := a ++ b.filter fun x => !a.contains x

/-- `_merge_block_facts`: facts are intersected, ended and live storage are united. -/
def AState.meet (a b : AState) : AState :=
  ⟨List.zipWith Fact.meet a.env b.env, union a.live b.live, union a.ended b.ended⟩

def AState.le (g o : AState) : Bool :=
  g.env.length == o.env.length && (List.zipWith Fact.le g.env o.env).all id &&
  o.live.all g.live.contains && o.ended.all g.ended.contains

/-! ## The whole program -/

def inputFacts (i : Nat) : Input → List Fact
  | .int => [.int]
  | .linear => [.own none]
  | .storage size ptr init =>
      let ptrs := match ptr with
        | some perm => [Fact.ptr (some ⟨.input i, 0, size, perm⟩)]
        | none => []
      ptrs ++ [.own (some (.input i)), .tok (some (.input i, if init then List.range size else []))]
  | .view size ptr init =>
      let ptrs := match ptr with
        | some perm => [Fact.ptr (some ⟨.view i init, 0, size, perm⟩)]
        | none => []
      ptrs ++ [.own (some (.view i init)), .tok (some (.view i init, []))]

def factsFrom (i : Nat) : List Input → List Fact
  | [] => []
  | x :: xs => inputFacts i x ++ factsFrom (i + 1) xs

def entryFacts (p : Program) : AState := ⟨factsFrom 0 p.inputs, [], []⟩

abbrev Table := List (Option AState)

def Table.get (F : Table) (b : Nat) : Option AState := (F[b]?).join

def joinInto (F : Table) (o : Nat × AState) : Table :=
  F.set o.1 (some (match F.get o.1 with
    | none => o.2
    | some g => g.meet o.2))

def visit (p : Program) (F : Table) (bi : Nat) : R Table :=
  match F.get bi, p.blocks[bi]? with
  | some A, some b => do
      let outs ← flow p bi b.term 0 b.nodes A
      .ok (outs.foldl joinInto F)
  | _, _ => .ok F

def iterate (p : Program) : Nat → Table → R Table
  | 0, _ => .error .fixpoint
  | fuel + 1, F => do
      let F' ← (List.range p.blocks.length).foldlM (visit p) F
      if F' = F then .ok F else iterate p fuel F'

/-- Block-entry facts: start optimistically (a back edge contributes nothing) and repeat until nothing changes. The
soundness proof does not rely on this function: `validate` checks its result. -/
def infer (p : Program) : R Table :=
  iterate p (4 * p.blocks.length + 4)
    ((List.replicate p.blocks.length none).set p.entry (some (entryFacts p)))

/-- Every edge out of a block with facts `A` proves the facts its target assumes. -/
def validBlock (p : Program) (F : Table) (bi : Nat) : R Unit :=
  match F.get bi, p.blocks[bi]? with
  | some A, some b => do
      let outs ← flow p bi b.term 0 b.nodes A
      req (outs.all fun o => (F.get o.1).any fun g => g.le o.2) .fixpoint
  | _, _ => .ok ()

def validate (p : Program) (F : Table) : R Unit := do
  req ((F.get p.entry).any fun g => g.le (entryFacts p)) .fixpoint
  (List.range p.blocks.length).forM (validBlock p F)

def analyze (p : Program) : R Unit := do
  match p.blocks[p.entry]? with
  | none => .error .branchTarget
  | some b => req ((entryFacts p).env.map Fact.ty = b.params.map some) .blockParameters
  let F ← infer p
  validate p F

/-- The checker. -/
def check (p : Program) : Bool :=
  match analyze p with
  | .ok _ => true
  | .error _ => false

/-- The rule `analyze` rejects with, for tests. -/
def rejects (p : Program) : Option String :=
  match analyze p with
  | .ok _ => none
  | .error r => some r.name

end Xax
