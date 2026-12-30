import XaxModel.Check
import XaxModel.Store

/-! A function of a store as a program of the model. This is trusted: `check` is proved sound for the program, not for
the function, and nothing proves that the two behave alike. A function outside the subset is refused with the first
thing that puts it outside; it gets no verdict.

What the model does not keep and an accepted program needs is tested here, on the types that the store declares, and a
failure is a verdict against (`check` itself is not weakened by it): exact types at entry, along edges and at return;
pointer permission and address space; the width and element type of an access; the number of attributes; which owner
`stack.alloc` makes and `stack.end` takes.

The subset: parameters that are `bits<N>` or a lent heap view (`ptr<space 2>`, `heap-view<N>`, `effect<memory>`);
results that are `bits<N>` or the lent views, each back as pointer, owner and token; integer operations;
`stack.alloc`, `address.offset`, `stack.end`, `load`, `store`, checked load, checked store, `pointer.cast` and the direct
call; every terminator. A call passes and returns exactly the types that the callee declares. -/

namespace Xax.Translate
open Xax.Store

inductive Refusal
  /-- outside the subset: no verdict -/
  | outside (why : String)
  /-- the model cannot hold it and the verifier must not have accepted it: a verdict against -/
  | against (why : String)
  /-- calls a function whose parameters or results are outside the subset: no verdict -/
  | depends
  /-- the store cannot be read as a function: no verdict, and the tool fails -/
  | unread (why : String)

abbrev T := Except Refusal

def outside {α} (why : String) : T α := .error (.outside why)
def against {α} (why : String) : T α := .error (.against why)
def unread {α} (why : String) : T α := .error (.unread why)

def typeAt (os : Objects) (c : ByteArray) : T Type' :=
  match os[c]? with
  | some o =>
    if o.kind != 4 then unread "not a type" else
    match Store.parse (typeP o.refs) o.body with
    | .ok t => .ok t
    | .error e => unread s!"type: {e}"
  | none => unread "missing type"

def heapViewKind : Nat := 257

def tyOf (os : Objects) (c : ByteArray) : T Ty := do
  match ← typeAt os c with
  | .bits _ => pure .int
  | .ptr .. => pure .ptr
  | .effect 1 0 => pure .tok
  | .effect d i => outside s!"effect domain {d}{if i == 0 then "" else " instance"}"
  | .resource k s i =>
    -- kind 1, state 1 is the owner of a `stack.alloc`; a heap view has state 1 or 2 and a positive extent
    if (k == heapViewKind && (s == 1 || s == 2) && i != 0) || (k == 1 && s == 1 && i == 0) then pure .own
    else outside s!"resource kind {k}"
  | .other f => outside s!"type form {f}"

def permOf (bits : Nat) : Xax.Perm := ⟨bits &&& 1 != 0, bits &&& 2 != 0⟩

def inputs (os : Objects) : List ByteArray → T (List Input)
  | [] => pure []
  | a :: rest => do
    match ← typeAt os a with
    | .bits _ => return .int :: (← inputs os rest)
    | .ptr 2 _ perm _ =>
      match rest with
      | v :: e :: rest =>
        match ← typeAt os v, ← typeAt os e with
        | .resource k state extent, .effect 1 0 =>
          if k != heapViewKind || !(state == 1 || state == 2) || extent == 0 then outside s!"resource kind {k}" else
          return .view extent (some (permOf perm)) (state == 1) :: (← inputs os rest)
        | _, _ => outside "pointer parameter that is not a heap view"
      | _ => outside "pointer parameter that is not a heap view"
    | _ => do
      let _ ← tyOf os a
      outside "parameter that is neither an integer nor a heap view"
termination_by l => l.length

/-- The lent views among the inputs: the input's number and its view type. -/
def lentViews (i : Nat) : List Input → List ByteArray → List (Nat × ByteArray)
  | .int :: is, _ :: ps => lentViews (i + 1) is ps
  | .view .. :: is, _ :: v :: _ :: ps => (i, v) :: lentViews (i + 1) is ps
  | _, _ => []

/-- The results: integers, and each lent view back as pointer, view and effect. Views of one type come back in the
order they were lent. -/
def outputs (os : Objects) (lent : List (Nat × ByteArray)) : List ByteArray → T (List Output)
  | [] => if lent.isEmpty then pure [] else outside "a lent view that is not returned as a view"
  | a :: rest => do
    match ← typeAt os a with
    | .bits _ => return .int :: (← outputs os lent rest)
    | .ptr 2 _ perm _ =>
      match rest with
      | v :: e :: rest =>
        match lent.find? (·.2 == v), ← typeAt os e with
        | some (i, _), .effect 1 0 => return .view i (permOf perm) :: (← outputs os (lent.filter (·.1 != i)) rest)
        | _, _ => outside "result view that was not lent"
      | _ => outside "result that is neither an integer nor a lent view"
    | _ => outside "result that is neither an integer nor a lent view"
termination_by l => l.length

/-- The declared results of `f`. A lent view whose type is not among them as often as it is lent does not come back. -/
def declaredResults (os : Objects) (ins : List Input) (f : Fn) : T (List Output) := do
  let lent := lentViews 0 ins f.params.toList
  if lent.any fun l => f.results.toList.count l.2 < lent.countP (·.2 == l.2) then against "MEMORY-RESOURCE-TRANSFER"
  outputs os lent f.results.toList

/-- What a call of a function needs: its number in the module and the types it declares. -/
structure Callee where
  index : Nat
  params : List ByteArray
  results : List ByteArray

/-- The inputs and results of a function as the model's, when they are in the subset. -/
def signature (os : Objects) (f : Fn) : T (List Input × List Output) := do
  let ins ← inputs os f.params.toList
  pure (ins, ← declaredResults os ins f)

/-! ## Values used across blocks

The model has none. A value that a block uses from another one becomes one more parameter of the block and of every
block on the way from its definition; every edge passes it on. Only integers and pointers are passed this way: a linear
value used across blocks is a verdict against. -/

def key (v : Value) : Bool × Nat × Nat × Nat := (v.isResult, v.block, v.index, v.result)

abbrev Key := Bool × Nat × Nat × Nat

def termUses : Store.Term → Array Value
  | .br e => e.args
  | .cbr c t f => #[c] ++ t.args ++ f.args
  | .ret v => v
  | .trap => #[]

def successors : Store.Term → List Nat
  | .br e => [e.target]
  | .cbr _ t f => [t.target, f.target]
  | _ => []

def addNew (have_ : Array Key) (ks : Array Key) : Array Key :=
  ks.foldl (fun a k => if a.contains k then a else a.push k) have_

/-- For each block, the values from other blocks that it or a block after it uses. -/
def liveIn (g : Graph) : Array (Array Key) := Id.run do
  let foreign (bi : Nat) (ks : Array Key) := ks.filter fun k => k.2.1 != bi
  let mut need : Array (Array Key) := g.blocks.mapIdx fun bi b =>
    addNew #[] (foreign bi ((b.nodes.foldl (fun a n => a ++ n.operands) #[] ++ termUses b.term).map key))
  let mut changed := true
  -- every round that changes adds a value to a block, so this many rounds reach the fixed point
  for _ in [0:g.blocks.size * g.blocks.size + 1] do
    if !changed then break
    changed := false
    for i in [0:g.blocks.size] do
      let bi := g.blocks.size - 1 - i
      let some b := g.blocks[bi]? | continue
      for s in successors b.term do
        let old := need[bi]!
        let new := addNew old (foreign bi (need[s]?.getD #[]))
        if new.size != old.size then
          need := need.set! bi new
          changed := true
  return need

def defType (g : Graph) (k : Key) : T ByteArray :=
  let (isResult, b, i, r) := k
  match g.blocks[b]? with
  | none => unread "value block"
  | some bl =>
    let t := if isResult then bl.nodes[i]? >>= (·.results[r]?) else bl.params[i]?
    match t with
    | some t => .ok t
    | none => unread "value index"

/-- Position of each value in block `bi`'s environment: its parameters, the values passed in from other blocks, then
each node's results. `before[i]` counts the results of the nodes before node `i`. -/
def position (g : Graph) (need : Array (Array Key)) (before : Array Nat) (bi : Nat) (k : Key) : T Nat := do
  -- an index out of range would name another value's position
  let _ ← defType g k
  let some b := g.blocks[bi]? | unread "block"
  let extra := need[bi]?.getD #[]
  let (isResult, kb, i, r) := k
  if kb != bi then
    match extra.findIdx? (· == k) with
    | some j => pure (b.params.size + j)
    | none => unread "value not passed to the block"
  else if isResult then
    pure (b.params.size + extra.size + before[i]?.getD 0 + r)
  else pure i

def intOps : List Nat := [1, 2, 3, 6, 57, 62, 63, 67, 68, 69, 70, 71, 72] ++ List.range' 79 17

/-- The pointer type `c` as address space, element type and permission bits. -/
def pointerAt (os : Objects) (c : ByteArray) : T (Nat × ByteArray × Nat) := do
  match ← typeAt os c with
  | .ptr space elem perm _ => pure (space, elem, perm)
  | _ => against "MEMORY-PROVENANCE-PROVEN"

/-- An access of `size` bytes through a pointer of type `ptr` that needs permission bit `bit`: the type grants it, and
the value is as wide as the access and has the element type (a checked access also widens a byte view). -/
def access (os : Objects) (ptr value : ByteArray) (size bit : Nat) (checked : Bool) : T Unit := do
  let (_, elem, perm) ← pointerAt os ptr
  if perm &&& bit == 0 then against (if bit == 2 then "MEMORY-WRITE-PERMISSION" else "MEMORY-READ-PERMISSION")
  match ← typeAt os value with
  | .bits w =>
    if w != 8 * size then against "MEMORY-ACCESS-SIZE"
    if value == elem then pure () else
    match ← typeAt os elem with
    | .bits 8 => if checked && [1, 2, 4, 8].contains size then pure () else against "MEMORY-VALUE-TYPE"
    | _ => against "MEMORY-VALUE-TYPE"
  | _ => against "MEMORY-VALUE-TYPE"

/-- `address.offset` and `pointer.cast`: the result is in the same address space and grants nothing more. -/
def narrows (os : Objects) (source result : ByteArray) : T Xax.Perm := do
  let (s, _, p) ← pointerAt os source
  let (s', _, q) ← pointerAt os result
  if s != s' || q &&& p != q then against "MEMORY-POINTER-CAST-NO-AUTHORITY-GAIN"
  pure (permOf q)

def stackOwner (os : Objects) (c : ByteArray) : T Unit := do
  match ← typeAt os c with
  | .resource 1 1 0 => pure ()
  | _ => against "MEMORY-OWNER-TYPE"

def node (os : Objects) (callee : ByteArray → Option Callee) (g : Graph) (pos : Value → T Nat) (n : Store.Node) :
    T Xax.Node := do
  let args ← n.operands.toList.mapM pos
  let used ← n.operands.toList.mapM fun v => defType g (key v)
  let made := n.results.toList
  -- before the result types: a callee outside the subset may return what the model has no type for
  if n.op == 5 then
    let some cid := n.entity | unread "call"
    let some c := callee cid | .error .depends
    if used != c.params || made != c.results then against "GRAPH-CALL-CONTRACT"
    return .call c.index args
  let results ← made.mapM (tyOf os)
  -- the attributes of the memory operations: a wrong number is a graph that was not read
  let count : Option Nat := [(7, 2), (8, 1), (9, 2), (10, 2), (11, 0), (38, 2), (39, 2), (56, 0)].lookup n.op
  if count.any (· != n.attrs.size) then unread "attributes"
  match n.op, args, results, n.attrs.toList with
  | 7, [], [.ptr, .own, .tok], [size, _] => do
    let (_, _, perm) ← pointerAt os (made.getD 0 .empty)
    stackOwner os (made.getD 1 .empty)
    pure (.alloc size (permOf perm))
  | 8, [p], [.ptr], [k] => do
    let _ ← narrows os (used.getD 0 .empty) (made.getD 0 .empty)
    pure (.offset p k)
  | 11, [o, t], [], [] => do
    stackOwner os (used.getD 0 .empty)
    pure (.endLife o t)
  | 9, [p, v, t], [.tok], [size, _] => do
    access os (used.getD 0 .empty) (used.getD 1 .empty) size 2 false
    pure (.store p v t size)
  | 10, [p, t], [.int, .tok], [size, _] => do
    access os (used.getD 0 .empty) (made.getD 0 .empty) size 1 false
    pure (.load p t size)
  | 38, [p, i, t], [.int, .tok], [size, _] => do
    access os (used.getD 0 .empty) (made.getD 0 .empty) size 1 true
    pure (.loadAt p i t size)
  | 39, [p, i, v, t], [.tok], [size, _] => do
    access os (used.getD 0 .empty) (used.getD 2 .empty) size 2 true
    pure (.storeAt p i v t size)
  | 56, [p], [.ptr], [] => do
    pure (.cast p (← narrows os (used.getD 0 .empty) (made.getD 0 .empty)))
  | op, args, [.int], _ => if intOps.contains op then pure (.prim args) else outside s!"operation {op}"
  | op, _, _, _ => outside s!"operation {op}"

def program (os : Objects) (callee : ByteArray → Option Callee) (f : Fn) : T Func := do
  let ins ← inputs os f.params.toList
  let g := f.graph
  let some first := g.blocks[g.entry]? | unread "entry block"
  if first.params.toList != f.params.toList then against "GRAPH-ENTRY-CONTRACT"
  let need := liveIn g
  -- a path from the entry to a use that passes no definition
  if !(need[g.entry]?.getD #[]).isEmpty then against "GRAPH-SSA-DOMINANCE"
  let types (vs : Array Value) : T (List ByteArray) := vs.toList.mapM fun v => defType g (key v)
  let mut blocks : Array Xax.Block := #[]
  for h : bi in [0:g.blocks.size] do
    let b := g.blocks[bi]
    let before := b.nodes.foldl (fun (a : Array Nat) n => a.push (a.back?.getD 0 + n.results.size)) #[0]
    let pos (v : Value) : T Nat := position g need before bi (key v)
    let edge (e : Store.Edge) : T Xax.Edge := do
      let args ← e.args.toList.mapM pos
      -- a target that does not exist is left to the checker
      if let some target := g.blocks[e.target]? then
        if (← types e.args) != target.params.toList then against "GRAPH-BLOCK-PARAMETERS"
      let extra ← (need[e.target]?.getD #[]).toList.mapM (position g need before bi)
      pure ⟨e.target, args ++ extra⟩
    let params ← b.params.toList.mapM (tyOf os)
    let passed ← (need[bi]?.getD #[]).toList.mapM fun k => do
      let t ← tyOf os (← defType g k)
      if t == .own || t == .tok then against "a linear value is used in another block"
      else pure t
    let nodes ← b.nodes.toList.mapM (node os callee g pos)
    let term ← match b.term with
      | .br e => Xax.Term.br <$> edge e
      | .cbr c t f => do pure (.cbr (← pos c) (← edge t) (← edge f))
      | .ret v => do
        let vals ← v.toList.mapM pos
        if (← types v) != f.results.toList then against "GRAPH-RETURN-CONTRACT"
        pure (Xax.Term.ret vals)
      | .trap => pure .trap
    blocks := blocks.push ⟨params ++ passed, nodes, term⟩
  pure ⟨⟨ins, blocks.toList, g.entry⟩, ← declaredResults os ins f⟩

end Xax.Translate
