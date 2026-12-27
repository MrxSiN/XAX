import Std.Data.HashMap

/-! Reading a `.xax` store into the functions and types that the model is translated from. This is trusted: it checks no
hash, no canonical form and no rule of the specification, only what it needs to find each field. -/

namespace Xax.Store

/-- Kinds: 3 function, 4 type, 5 constant, 7 graph, 8 recursion group. -/
structure Obj where
  cid : ByteArray
  kind : Nat
  refs : Array ByteArray
  body : ByteArray

structure Cursor where
  data : ByteArray
  pos : Nat

abbrev P := StateT Cursor (Except String)

def byte : P Nat := do
  let c ← get
  if h : c.pos < c.data.size then
    set { c with pos := c.pos + 1 }
    pure (c.data[c.pos]'h).toNat
  else throw "truncated"

def uleb : P Nat := do
  let mut v := 0
  let mut shift := 0
  for _ in [0:10] do
    let q ← byte
    v := v + (q % 128) <<< shift
    if q < 128 then return v
    shift := shift + 7
  throw "uleb"

def raw (n : Nat) : P ByteArray := do
  let c ← get
  if c.pos + n ≤ c.data.size then
    set { c with pos := c.pos + n }
    pure (c.data.extract c.pos (c.pos + n))
  else throw "truncated"

def many {α} (x : P α) : P (Array α) := do
  let n ← uleb
  let c ← get
  if n > c.data.size - c.pos then throw "count"
  let mut a := Array.mkEmpty n
  for _ in [0:n] do a := a.push (← x)
  pure a

def atEnd : P Bool := do
  let c ← get
  pure (c.pos ≥ c.data.size)

/-- All of `b` is read: a field that is left over means that the decoder has the form wrong. -/
def parse {α} (x : P α) (b : ByteArray) : Except String α := do
  let (a, c) ← x.run ⟨b, 0⟩
  if c.pos == b.size then pure a else .error "bytes left over"

abbrev Objects := Std.HashMap ByteArray Obj

def record : P Obj := do
  let cid ← raw 32
  let kind ← uleb
  let _schema ← uleb
  let refs ← many (raw 32)
  let body ← raw (← uleb)
  pure ⟨cid, kind, refs, body⟩

/-- The records of a store. The index and the digest after them are not read. -/
def storeP : P (Array Obj) := do
  if (← raw 4) != ⟨#[88, 65, 88, 0]⟩ then throw "magic"
  let _major ← uleb
  let _minor ← uleb
  let _suite ← uleb
  let _root ← raw 32
  let n ← uleb
  let _metadata ← uleb
  let _flags ← uleb
  let mut a := Array.mkEmpty n
  for _ in [0:n] do
    let payload ← raw (← uleb)
    match parse record payload with
    | .ok o => a := a.push o
    | .error e => throw e
  pure a

/-- The records of a store, without what follows them. -/
def records (b : ByteArray) : Except String (Array Obj) := (storeP.run ⟨b, 0⟩).map (·.1)

/-! ## Types -/

inductive Type'
  | bits (width : Nat)
  /-- address space, element type, permission (1 read, 2 write, 3 both), alignment -/
  | ptr (space : Nat) (elem : ByteArray) (perm align : Nat)
  | effect (domain instance_ : Nat)
  /-- kind, state, and the instance of the longer form (0 in the short one). A heap view (kind 257) has its extent in
  bytes there, and state 1 says it is initialized. -/
  | resource (kind state instance_ : Nat)
  | other (form : Nat)

def typeP (refs : Array ByteArray) : P Type' := do
  match ← uleb with
  | 1 => pure (.bits (← uleb))
  | 2 =>
    let space ← uleb
    let some elem := refs[← uleb]? | throw "ref"
    let perm ← uleb
    pure (.ptr space elem perm (← uleb))
  | 3 =>
    let d ← uleb
    let i ← (do if ← atEnd then pure 0 else uleb)
    pure (.effect d i)
  | 4 =>
    let k ← uleb
    let s ← uleb
    let i ← (do if ← atEnd then pure 0 else do
      let _flags ← uleb
      let i ← uleb
      let _transitions ← many uleb
      pure i)
    pure (.resource k s i)
  | f => do
    modify fun c => { c with pos := c.data.size }
    pure (.other f)

/-! ## Graphs -/

structure Value where
  /-- `false` a block parameter, `true` a node result -/
  isResult : Bool
  block : Nat
  index : Nat
  result : Nat

structure Node where
  op : Nat
  entity : Option ByteArray
  member : Nat
  operands : Array Value
  results : Array ByteArray
  attrs : Array Nat

structure Edge where
  target : Nat
  args : Array Value

inductive Term
  | br (e : Edge)
  | cbr (c : Value) (t f : Edge)
  | ret (vals : Array Value)
  | trap

structure Block where
  params : Array ByteArray
  nodes : Array Node
  term : Term

structure Graph where
  entry : Nat
  blocks : Array Block

def hasEntity (op : Nat) : Bool := [5, 6, 30, 41, 42, 43].contains op

def hasAttributes (op : Nat) : Bool :=
  (7 ≤ op && op ≤ 11) || (20 ≤ op && op ≤ 40) || op == 48 || op == 52 || op == 53 || (55 ≤ op && op ≤ 57) ||
  op == 61 || (63 ≤ op && op ≤ 66) || (73 ≤ op && op ≤ 78)

def graphP (refs : Array ByteArray) : P Graph := do
  let ref : P ByteArray := do
    let some c := refs[← uleb]? | throw "ref"
    pure c
  let value : P Value := do
    let tag ← uleb
    let block ← uleb
    let index ← uleb
    match tag with
    | 0 => pure ⟨false, block, index, 0⟩
    | 1 => pure ⟨true, block, index, ← uleb⟩
    | _ => throw "value tag"
  let edge : P Edge := do
    let t ← uleb
    pure ⟨t, ← many value⟩
  let node : P Node := do
    let op ← uleb
    if op == 0 || op > 95 then throw s!"operation {op}"
    let member ← if op == 4 then uleb else pure 0
    let entity ← if hasEntity op then some <$> ref else pure none
    let operands ← many value
    let results ← many ref
    let attrs ← if hasAttributes op then many uleb else pure #[]
    pure ⟨op, entity, member, operands, results, attrs⟩
  let block : P Block := do
    let params ← many ref
    let nodes ← many node
    let term ← match ← uleb with
      | 1 => Term.br <$> edge
      | 2 => do
        let c ← value
        let t ← edge
        pure (.cbr c t (← edge))
      | 3 => Term.ret <$> many value
      | 4 => do
        let _ ← raw (← uleb)
        pure .trap
      | k => throw s!"terminator {k}"
    pure ⟨params, nodes, term⟩
  let n ← uleb
  let entry ← uleb
  let mut blocks := Array.mkEmpty n
  for _ in [0:n] do blocks := blocks.push (← block)
  pure ⟨entry, blocks⟩

/-! ## Functions -/

structure Fn where
  params : Array ByteArray
  results : Array ByteArray
  graph : Graph

def interfaceP (refs : Array ByteArray) : P (ByteArray × Array ByteArray × Array ByteArray) := do
  let ref : P ByteArray := do
    let some c := refs[← uleb]? | throw "ref"
    pure c
  pure (← ref, ← many ref, ← many ref)

/-- A function object: a graph with its interface, or one member of a recursion group. -/
def function (os : Objects) (o : Obj) : Except String Fn := do
  let some first := o.refs[0]? >>= (os[·]?) | throw "no reference"
  let (refs, body) ←
    match o.refs.size, first.kind with
    | 1, 8 => do
      let member ← parse (do let _ ← uleb; uleb) o.body
      let sigs ← parse (many (do
        let g ← uleb
        let ps ← many uleb
        let rs ← many uleb
        pure (g, ps, rs))) first.body
      let some (g, ps, rs) := sigs[member]? | throw "member"
      let at_ (i : Nat) := (first.refs[i]?).getD ByteArray.empty
      let graph := at_ g
      let some go := os[graph]? | throw "graph"
      let gr ← parse (graphP go.refs) go.body
      return ⟨ps.map at_, rs.map at_, gr⟩
    | _, _ => pure (o.refs, o.body)
  let (g, ps, rs) ← parse (interfaceP refs) body
  let some go := os[g]? | throw "graph"
  let gr ← parse (graphP go.refs) go.body
  pure ⟨ps, rs, gr⟩

end Xax.Store
