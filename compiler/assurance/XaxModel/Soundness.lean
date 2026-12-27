import XaxModel.Nodes

/-! Blocks, joins, loops and returns, and the theorems about whole programs.

The block-entry facts come from `infer`, which no proof looks at: `validate` checks that every edge proves what its
target assumes, and that check is all the induction needs. -/

namespace Xax

/-! ## Arguments of an edge or a return -/

theorem mapM_get {ε α β} (f : α → Except ε β) (l : List α) (r : List β) (h : l.mapM f = .ok r) :
    l.length = r.length ∧ ∀ (i : Nat) (a : α), l[i]? = some a → ∃ b, r[i]? = some b ∧ f a = .ok b := by
  induction l generalizing r with
  | nil =>
    simp [pure, Except.pure] at h
    subst h; simp
  | cons x xs ih =>
    rw [List.mapM_cons] at h
    obtain ⟨y, hy, h⟩ := bind_ok h
    obtain ⟨ys, hys, h⟩ := bind_ok h
    cases h
    obtain ⟨len, get⟩ := ih ys hys
    refine ⟨by simp [len], fun i a ha => ?_⟩
    cases i with
    | zero => simp at ha; subst ha; exact ⟨y, rfl, hy⟩
    | succ i => simpa using get i a (by simpa using ha)

theorem mapM_map {ε α β} (f : α → Except ε β) (g : α → β) (l : List α) (h : ∀ a ∈ l, f a = .ok (g a)) :
    l.mapM f = .ok (l.map g) := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    rw [List.mapM_cons, h x (by simp), ih (fun a ha => h a (by simp [ha]))]
    rfl

/-- If the linear positions of `args` are distinct and distinct positions hold distinct identities, the identities
passed are distinct. -/
theorem nodup_filterMap {α} (g : α → Option Nat) (lin : α → Bool) (args : List α)
    (nd : (args.filter lin).Nodup) (some : ∀ a ∈ args, (g a).isSome = true → lin a = true)
    (inj : ∀ a ∈ args, ∀ b ∈ args, ∀ id, g a = .some id → g b = .some id → a = b) :
    (args.filterMap g).Nodup := by
  induction args with
  | nil => simp
  | cons x xs ih =>
    have tail : (xs.filter lin).Nodup := by
      rw [List.filter_cons] at nd
      split at nd
      · exact (List.nodup_cons.mp nd).2
      · exact nd
    have rest := ih tail (fun a ha => some a (by simp [ha]))
      (fun a ha b hb => inj a (by simp [ha]) b (by simp [hb]))
    cases e : g x with
    | none => simpa [List.filterMap_cons, e] using rest
    | some id =>
      rw [List.filterMap_cons, e]
      refine List.nodup_cons.mpr ⟨fun m => ?_, rest⟩
      obtain ⟨b, hb, eb⟩ := List.mem_filterMap.mp m
      have q : x = b := inj x (by simp) b (by simp [hb]) id e eb
      subst q
      have l : lin x = true := some x (by simp) (by simp [e])
      rw [List.filter_cons, ite_eq_left l] at nd
      exact (List.nodup_cons.mp nd).1 (List.mem_filter.mpr ⟨hb, l⟩)

theorem eq_of_nodup_filterMap {α} (g : α → Option Nat) (l : List α) (nd : (l.filterMap g).Nodup) {i j : Nat}
    {v w : α} {id : Nat} (hi : l[i]? = some v) (hj : l[j]? = some w) (gv : g v = some id) (gw : g w = some id) :
    i = j := by
  induction l generalizing i j with
  | nil => simp at hi
  | cons x xs ih =>
    have tail : (xs.filterMap g).Nodup := by
      rw [List.filterMap_cons] at nd
      split at nd
      · exact nd
      · exact (List.nodup_cons.mp nd).2
    have head : ∀ (k : Nat) (u : α), g x = some id → xs[k]? = some u → g u = some id → False := by
      intro k u gx hu gu
      rw [List.filterMap_cons, gx] at nd
      exact (List.nodup_cons.mp nd).1 (List.mem_filterMap.mpr ⟨u, List.mem_of_getElem? hu, gu⟩)
    cases i with
    | zero =>
      cases j with
      | zero => rfl
      | succ j =>
        simp at hi hj; subst hi
        exact (head j w gv hj gw).elim
    | succ i =>
      cases j with
      | zero =>
        simp at hi hj; subst hj
        exact (head i v gw hi gv).elim
      | succ j =>
        simp at hi hj
        rw [ih tail hi hj]

/-- What `checkArgs` establishes about the run-time values passed. -/
structure Passed (A : AState) (s : State) (args : List Nat) (fs : List Fact) (vals : List Val) : Prop where
  run : args.mapM (getVal s) = .ok vals
  lenF : args.length = fs.length
  lenV : args.length = vals.length
  get : ∀ (k a : Nat), args[k]? = some a → ∃ f v, fs[k]? = some f ∧ vals[k]? = some v ∧
    A.env[a]? = some f ∧ s.env[a]? = some v ∧ f ≠ .spent
  ids : (linIds vals).Nodup
  unused : ∀ id ∈ linIds vals, Unspent s id
  /-- nothing linear is left behind -/
  all : ∀ id, id < s.next → id ∈ s.used ∨ id ∈ linIds vals

theorem passed {ρ A s args drop fs} (h : Rel ρ A s) (hc : checkArgs A args drop = .ok fs) :
    ∃ vals, Passed A s args fs vals := by
  obtain ⟨fs', hm, hc⟩ := bind_ok hc
  obtain ⟨_, h1, hc⟩ := bind_ok hc
  obtain ⟨_, h2, hc⟩ := bind_ok hc
  obtain ⟨_, h3, hc⟩ := bind_ok hc
  cases hc
  have h1 := req_ok h1
  have h2 := req_ok h2
  have h3 := req_ok h3
  simp only [List.all_eq_true, bne_iff_ne] at h1
  simp only [decide_eq_true_eq] at h2
  simp only [List.all_eq_true, List.mem_range, Bool.or_eq_true, Bool.not_eq_true', List.contains_iff_mem] at h3
  obtain ⟨len, get⟩ := mapM_get _ _ _ hm
  -- every argument position exists, with a fact that is not consumed
  have arg : ∀ (k a : Nat), args[k]? = some a → ∃ f v, fs[k]? = some f ∧ A.env[a]? = some f ∧
      s.env[a]? = some v ∧ f ≠ .spent := by
    intro k a ha
    obtain ⟨f, hf, q⟩ := get k a ha
    have q := get_ok q
    obtain ⟨v, hv, _⟩ := h.get q
    exact ⟨f, v, hf, q, hv, h1 f (List.mem_of_getElem? hf)⟩
  have inEnv : ∀ a ∈ args, ∃ f v, A.env[a]? = some f ∧ s.env[a]? = some v ∧ f ≠ .spent := by
    intro a ha
    obtain ⟨k, hk⟩ := List.getElem?_of_mem ha
    obtain ⟨f, v, _, q, hv, n⟩ := arg k a hk
    exact ⟨f, v, q, hv, n⟩
  let val : Nat → Val := fun a => (s.env[a]?).getD (.int 0)
  let g : Nat → Option Nat := fun a => (val a).linId
  have run : args.mapM (getVal s) = .ok (args.map val) := by
    apply mapM_map
    intro a ha
    obtain ⟨_, v, _, hv, _⟩ := inEnv a ha
    simp [getVal, hv, val]
  have ids_eq : linIds (args.map val) = args.filterMap g := by simp [linIds, List.filterMap_map, g, Function.comp_def]
  -- an argument with an identity is a linear one, unconsumed
  have lin : ∀ a ∈ args, ∀ id, g a = some id → ∃ f v, A.env[a]? = some f ∧ s.env[a]? = some v ∧ f ≠ .spent ∧
      v.linId = some id ∧ linearAt A a = true ∧ Unspent s id := by
    intro a ha id e
    obtain ⟨f, v, q, hv, n⟩ := inEnv a ha
    have e' : v.linId = some id := by simpa [g, val, hv] using e
    have r := (h.vals a f v q hv).linear n
    split at r
    · rename_i isLin
      obtain ⟨id', q', u⟩ := r
      rw [e'] at q'; cases q'
      exact ⟨f, v, q, hv, n, e', by simp [linearAt, q, isLin], u⟩
    · rw [e'] at r; cases r
  have ids : (args.filterMap g).Nodup := by
    apply nodup_filterMap g (linearAt A) args h2
    · intro a ha e
      obtain ⟨id, e⟩ := Option.isSome_iff_exists.mp e
      obtain ⟨_, _, _, _, _, _, l, _⟩ := lin a ha id e
      exact l
    · intro a ha b hb id ea eb
      obtain ⟨f, v, q, hv, n, l, _⟩ := lin a ha id ea
      obtain ⟨f', v', q', hv', n', l', _⟩ := lin b hb id eb
      exact h.distinct a b f f' v v' id q q' n n' hv hv' l l'
  refine ⟨args.map val, ⟨run, len, by simp, ?_, ids_eq ▸ ids, ?_, ?_⟩⟩
  · intro k a ha
    obtain ⟨f, v, hf, q, hv, n⟩ := arg k a ha
    exact ⟨f, v, hf, by simp [ha, val, hv], q, hv, n⟩
  · intro id hid
    rw [ids_eq] at hid
    obtain ⟨a, ha, e⟩ := List.mem_filterMap.mp hid
    obtain ⟨_, _, _, _, _, _, _, u⟩ := lin a ha id e
    exact u
  · intro id hid
    rcases h.cover id hid with hu | ⟨a, f, v, q, n, hv, l⟩
    · exact .inl hu
    · have r := (h.vals a f v q hv).linear n
      have isLin : linearAt A a = true := by
        split at r
        · rename_i isLin; simp [linearAt, q, isLin]
        · rw [l] at r; cases r
      have ha : a ∈ args := by
        rcases h3 a (lt_of_get q) with no | yes
        · rw [isLin] at no; cases no
        · exact yes
      refine .inr ?_
      rw [ids_eq]
      exact List.mem_filterMap.mpr ⟨a, ha, by simp [g, val, hv, l]⟩

/-! ## Edges -/

theorem jump_ok {p ρ A s e drop o} (h : Rel ρ A s) (hc : checkEdge p A e drop = .ok o) :
    ∃ s' b, jump p e s = .ok s' ∧ s'.block = o.1 ∧ s'.pc = 0 ∧ p.blocks[o.1]? = some b ∧ Rel ρ o.2 s' := by
  obtain ⟨fs, ha, hc⟩ := bind_ok hc
  split at hc
  · cases hc
  · rename_i b hb
    obtain ⟨_, ht, hc⟩ := bind_ok hc
    cases hc
    have ht := req_ok ht
    simp only [decide_eq_true_eq] at ht
    obtain ⟨vals, q⟩ := passed h ha
    have len : fs.length = vals.length := q.lenF.symm.trans q.lenV
    -- position `k` of the new environment is position `args[k]` of the old one
    have pos : ∀ (k : Nat) f v, fs[k]? = some f → vals[k]? = some v →
        ∃ a, e.args[k]? = some a ∧ A.env[a]? = some f ∧ s.env[a]? = some v ∧ f ≠ .spent := by
      intro k f v hf hv
      have hk : k < e.args.length := q.lenF ▸ lt_of_get hf
      obtain ⟨f', v', hf', hv', x, y, n⟩ := q.get k _ (List.getElem?_eq_getElem hk)
      rw [hf] at hf'; cases hf'
      rw [hv] at hv'; cases hv'
      exact ⟨_, List.getElem?_eq_getElem hk, x, y, n⟩
    have types : vals.map Val.ty = b.params := by
      have : (vals.map Val.ty).map some = b.params.map some := by
        rw [← ht]
        apply List.ext_getElem?
        intro k
        simp only [List.getElem?_map]
        cases hv : vals[k]? with
        | none =>
          have : fs[k]? = none := by
            rw [List.getElem?_eq_none_iff] at hv ⊢; omega
          simp [this]
        | some v =>
          have hk : k < fs.length := len ▸ lt_of_get hv
          have hf := List.getElem?_eq_getElem hk
          obtain ⟨a, _, x, y, n⟩ := pos k _ v hf hv
          simp [hf, (h.vals a _ v x y).ty n]
      exact (List.map_inj_right (fun _ _ => Option.some.inj)).mp this
    have free : ∀ x, x ∈ linIds vals → x ∉ s.used := fun x hx => (q.unused x hx).1
    refine ⟨{ s with block := e.target, pc := 0, env := vals }, b,
      by simp [jump, q.run, hb, types, need, q.ids, eq_true free, bind, Except.bind], rfl, rfl, hb, ?_⟩
    exact {
      inj := h.inj
      bound := h.bound
      len := len
      vals := by
        intro k f v hf hv
        obtain ⟨a, _, x, y, _⟩ := pos k f v hf hv
        exact (h.vals a f v x y).congr rfl rfl rfl
      distinct := by
        intro i j f g v w id _ _ _ _ hv hw lv lw
        exact eq_of_nodup_filterMap Val.linId vals q.ids hv hw lv lw
      cover := by
        intro id hid
        rcases q.all id hid with hu | m
        · exact .inl hu
        · obtain ⟨v, hv, l⟩ := List.mem_filterMap.mp m
          obtain ⟨k, hk⟩ := List.getElem?_of_mem hv
          have hk' : k < fs.length := len ▸ lt_of_get hk
          have hf := List.getElem?_eq_getElem hk'
          obtain ⟨_, _, _, _, n⟩ := pos k _ v hf hk
          exact .inr ⟨k, _, v, hf, n, hk, l⟩
      usedLt := h.usedLt
      nodup := h.nodup }

/-! ## Return -/

theorem consumeAll_ok (ids : List Nat) (s : State) (nd : ids.Nodup) (free : ∀ id ∈ ids, id ∉ s.used) :
    consumeAll s ids = .ok { s with used := ids.reverse ++ s.used } := by
  induction ids generalizing s with
  | nil => rfl
  | cons x xs ih =>
    obtain ⟨hx, nd⟩ := List.nodup_cons.mp nd
    have := ih { s with used := x :: s.used } nd (fun id hid => by
      simp only [List.mem_cons, not_or]
      exact ⟨fun q => hx (q ▸ hid), free id (by simp [hid])⟩)
    have nx : x ∉ s.used := free x (by simp)
    simp [consumeAll, consume, nx, bind, Except.bind, this]

/-- After a return every linear value ever created has been consumed, each once. -/
def Settled (s : State) : Prop := s.used.Nodup ∧ ∀ id, id ∈ s.used ↔ id < s.next

theorem ret_ok {ρ A s vals fs} (h : Rel ρ A s) (hc : checkArgs A vals .linearContinuation = .ok fs) :
    ∃ s', ret vals s = .ok s' ∧ Settled s' := by
  obtain ⟨vs, q⟩ := passed h hc
  have free : ∀ id ∈ linIds vs, id ∉ s.used := fun id hid => (q.unused id hid).1
  let s' : State := { s with used := (linIds vs).reverse ++ s.used }
  have all : ∀ id, id < s.next → id ∈ s'.used := by
    intro id hid
    rcases q.all id hid with hu | m
    · exact List.mem_append_right _ hu
    · exact List.mem_append_left _ (List.mem_reverse.mpr m)
  have guard : ((List.range s.next).all fun id => s'.used.contains id) = true := by
    simp only [List.all_eq_true, List.mem_range, List.contains_iff_mem]
    exact all
  refine ⟨s', ?_, ?_, fun id => ⟨fun m => ?_, all id⟩⟩
  · simp only [ret, q.run, bind, Except.bind, consumeAll_ok _ _ q.ids free]
    simp only [need, guard, s', ite_true]
  · refine List.nodup_append.mpr ⟨?_, h.nodup, fun a ha b hb e => ?_⟩
    · exact List.pairwise_reverse.mpr (q.ids.imp Ne.symm)
    · subst e; exact free a (List.mem_reverse.mp ha) hb
  · rcases List.mem_append.mp m with m | m
    · exact (q.unused id (List.mem_reverse.mp m)).2
    · exact h.usedLt id m

/-! ## The invariant -/

/-- The facts on an edge prove what the table assumes at its target. -/
def Good (F : Table) (o : Nat × AState) : Prop := ∃ g, F.get o.1 = some g ∧ g.le o.2 = true

/-- A valid table: every block it describes checks from its facts, into facts it describes. -/
def Valid (p : Program) (F : Table) : Prop :=
  ∀ (bi : Nat) A b, F.get bi = some A → p.blocks[bi]? = some b →
    ∃ outs, flow p bi b.term 0 b.nodes A = .ok outs ∧ ∀ o ∈ outs, Good F o

def Inv (p : Program) (F : Table) : Config → Prop
  | .run s => ∃ b ρ A outs, p.blocks[s.block]? = some b ∧ Rel ρ A s ∧
      flow p s.block b.term s.pc (b.nodes.drop s.pc) A = .ok outs ∧ ∀ o ∈ outs, Good F o
  | .done s => Settled s
  | .trapped => True
  | .ub _ => False

/-- Arriving at the start of a block. -/
theorem enter {p F ρ o s} (valid : Valid p F) (good : Good F o) {b} (hb : p.blocks[o.1]? = some b)
    (hs : s.block = o.1) (hp : s.pc = 0) (h : Rel ρ o.2 s) : Inv p F (.run s) := by
  obtain ⟨g, hg, le⟩ := good
  obtain ⟨outs, hf, all⟩ := valid _ _ _ hg hb
  exact ⟨b, ρ, g, outs, hs ▸ hb, h.weaken le, by rw [hs, hp]; exact hf, all⟩

theorem edge_step {p F ρ A s e drop o} (valid : Valid p F) (h : Rel ρ A s) (hc : checkEdge p A e drop = .ok o)
    (good : Good F o) : ∃ s', jump p e s = .ok s' ∧ Inv p F (.run s') := by
  obtain ⟨s', b, j, hs, hp, hb, r⟩ := jump_ok h hc
  exact ⟨s', j, enter valid good hb hs hp r⟩

theorem term_step {p F ρ A s t outs} (valid : Valid p F) (h : Rel ρ A s) (hc : checkTerm p A t = .ok outs)
    (good : ∀ o ∈ outs, Good F o) : Inv p F (execTerm p t s) := by
  cases t with
  | br e =>
    obtain ⟨o, ho, hc⟩ := bind_ok hc
    cases hc
    obtain ⟨s', j, inv⟩ := edge_step valid h ho (good o (by simp))
    simpa [execTerm, Config.ofFault, j] using inv
  | cbr c t f =>
    obtain ⟨_, hcond, hc⟩ := bind_ok hc
    obtain ⟨o₁, h₁, hc⟩ := bind_ok hc
    obtain ⟨o₂, h₂, hc⟩ := bind_ok hc
    cases hc
    have hcond := req_ok hcond
    simp only [beq_iff_eq] at hcond
    obtain ⟨x, hx⟩ := h.getInt hcond
    by_cases z : x = 0
    · obtain ⟨s', j, inv⟩ := edge_step valid h h₂ (good o₂ (by simp))
      simpa [execTerm, Config.ofFault, hx, z, j, bind, Except.bind] using inv
    · obtain ⟨s', j, inv⟩ := edge_step valid h h₁ (good o₁ (by simp))
      simpa [execTerm, Config.ofFault, hx, z, j, bind, Except.bind] using inv
  | ret vals =>
    obtain ⟨_, _, hc⟩ := bind_ok hc
    obtain ⟨_, _, hc⟩ := bind_ok hc
    obtain ⟨_, _, hc⟩ := bind_ok hc
    obtain ⟨fs, ha, _⟩ := bind_ok hc
    obtain ⟨s', r, settled⟩ := ret_ok h ha
    simpa [execTerm, Config.ofFault, r, Inv] using settled
  | trap => trivial

theorem step_ok {p F c} (valid : Valid p F) (h : Inv p F c) (w : Nat) : Inv p F (step p c w) := by
  cases c with
  | done s => exact h
  | trapped => exact h
  | ub w => exact h
  | run s =>
    obtain ⟨b, ρ, A, outs, hb, rel, hf, good⟩ := h
    simp only [step, hb]
    cases hn : b.nodes[s.pc]? with
    | none =>
      rw [List.drop_eq_nil_of_le (List.getElem?_eq_none_iff.mp hn)] at hf
      exact term_step valid rel hf good
    | some n =>
      obtain ⟨lt, get⟩ := List.getElem?_eq_some_iff.mp hn
      rw [List.drop_eq_getElem_cons lt, get] at hf
      obtain ⟨A', ht, hf⟩ := bind_ok hf
      rcases exec_ok rel ht w with trap | ⟨s', e, ⟨ρ', rel'⟩, hbl, hpc⟩
      · simp [trap, Config.ofFault, Inv]
      · simp only [e, Config.ofFault]
        exact ⟨b, ρ', A', outs, hbl ▸ hb, rel', by rw [hbl, hpc]; exact hf, good⟩

theorem run_ok {p F} (valid : Valid p F) (n : Nat) {c} (h : Inv p F c) (ch : Nat → Nat) :
    Inv p F (run p n c ch) := by
  induction n generalizing c with
  | zero => exact h
  | succ n ih => exact ih (step_ok valid h (ch n))

/-! ## The initial state -/

/-- Only lent storage seen so far is named. -/
def Below (i : Nat) (ρ : SiteMap) : Prop := ∀ x n, ρ x = some n → ∃ j, j < i ∧ (x = .input j ∨ ∃ f, x = .view j f)

theorem Below.free {i ρ x} (b : Below i ρ) (site : x = .input i ∨ ∃ f, x = .view i f) : ρ x = none := by
  cases e : ρ x with
  | none => rfl
  | some n =>
    obtain ⟨j, lt, q⟩ := b _ _ e
    rcases site with rfl | ⟨f, rfl⟩ <;> rcases q with q | ⟨f', q⟩ <;> cases q <;> omega

/-- Lending storage named `x`: its memory is new, and the optional pointer, the owner and the token name it. -/
theorem init_lent {ρ A s i size} {ptr : Option Perm} {bytes : List (Option Nat)} {x : Site} {tokens : List Nat}
    (h : Rel ρ A s) (below : Below i ρ) (site : x = .input i ∨ ∃ f, x = .view i f) (len : bytes.length = size)
    (listed : ∀ k ∈ tokens, (readByte ⟨bytes, true⟩ k).isSome = true)
    (whole : x.full = true → ∀ k < bytes.length, (readByte ⟨bytes, true⟩ k).isSome = true) :
    ∃ ρ', Below (i + 1) ρ' ∧
      Rel ρ' (A.push ((match ptr with
          | some perm => [Fact.ptr (some ⟨x, 0, size, perm⟩)]
          | none => []) ++ [.own (some x), .tok (some (x, tokens))]))
        { s with
          env := s.env ++ (match ptr with
              | some perm => [Val.ptr s.mem.length 0 size perm]
              | none => []) ++ [.own s.next (some s.mem.length), .tok (s.next + 1) s.mem.length]
          mem := s.mem ++ [⟨bytes, true⟩], next := s.next + 2 } := by
  let c : Cell := ⟨bytes, true⟩
  let ρ' := ρ.set x (some s.mem.length)
  have at_x : ρ' x = some s.mem.length := by simp [ρ', SiteMap.set]
  have cell : (s.mem ++ [c])[s.mem.length]? = some c := by simp
  have h1 := h.grow x (below.free site) c
  have below' : Below (i + 1) ρ' := by
    intro y n e
    simp only [ρ', SiteMap.set] at e
    split at e
    · rename_i q; subst q; exact ⟨i, Nat.lt_succ_self _, site⟩
    · obtain ⟨j, lt, q⟩ := below y n e
      exact ⟨j, Nat.lt_succ_of_lt lt, q⟩
  refine ⟨ρ', below', ?_⟩
  -- the pointer, when the input has one
  have h2 : Rel ρ' (A.push (match ptr with
        | some perm => [Fact.ptr (some ⟨x, 0, size, perm⟩)]
        | none => []))
      { s with env := s.env ++ (match ptr with
          | some perm => [Val.ptr s.mem.length 0 size perm]
          | none => []), mem := s.mem ++ [c] } := by
    cases ptr with
    | none =>
      simpa [AState.push] using h1.congr (s' := { s with env := s.env ++ [], mem := s.mem ++ [c] })
        (by simp) rfl rfl rfl
    | some perm =>
      exact (h1.push (f := .ptr (some ⟨x, 0, size, perm⟩)) (v := .ptr s.mem.length 0 size perm)
        ⟨at_x, rfl, rfl, rfl, c, cell, by simp [c, len], fun _ => rfl⟩ rfl).congr rfl rfl rfl rfl
  have h3 := h2.pushLin (f := .own (some x)) (v := .own s.next (some s.mem.length))
    ⟨⟨fun m => Nat.lt_irrefl _ (h.usedLt _ m), Nat.lt_succ_self _⟩, at_x, c, cell, fun _ => rfl⟩ rfl (by simp)
  have h4 := h3.pushLin (f := .tok (some (x, tokens))) (v := .tok (s.next + 1) s.mem.length)
    ⟨⟨fun m => by have := h.usedLt _ m; dsimp only at m ⊢; omega, Nat.lt_succ_self _⟩, at_x, c, cell, listed, whole⟩
    rfl (by simp)
  simp only [AState.push, List.append_assoc, List.cons_append, List.nil_append] at h4 ⊢
  exact h4.congr (by simp) rfl rfl rfl

theorem init_input {ρ A s i x a} (h : Rel ρ A s) (below : Below i ρ) (fits : Arg.fits x a) :
    ∃ ρ', Below (i + 1) ρ' ∧ Rel ρ' (A.push (inputFacts i x)) (initInput s x a) := by
  have mono : Below (i + 1) ρ := fun y n e => by
    obtain ⟨j, lt, q⟩ := below y n e
    exact ⟨j, Nat.lt_succ_of_lt lt, q⟩
  have written : ∀ (size : Nat) (bytes : List (Option Nat)), bytes.length = size →
      (∀ b ∈ bytes, b.isSome = true) → ∀ k < size, (readByte ⟨bytes, true⟩ k).isSome = true := by
    intro size bytes len full k hk
    have hk' : k < bytes.length := len ▸ hk
    have := full _ (List.getElem_mem hk')
    simpa [readByte, List.getElem?_eq_getElem hk'] using this
  cases x <;> cases a <;> first | exact fits.elim | skip
  case int.int n => exact ⟨ρ, mono, h.pushInt n⟩
  case linear.linear =>
    exact ⟨ρ, mono, h.pushLin (f := .own none) (v := .own s.next none)
      ⟨fun m => Nat.lt_irrefl _ (h.usedLt _ m), Nat.lt_succ_self _⟩ rfl (by simp)⟩
  case storage.storage size ptr init bytes =>
    obtain ⟨len, full⟩ := fits
    refine init_lent h below (.inl rfl) len ?_ (fun q => by simp [Site.full] at q)
    intro k hk
    cases init with
    | false => simp at hk
    | true =>
      simp only [ite_true, List.mem_range] at hk
      exact written _ _ len (full rfl) k hk
  case view.storage size ptr init bytes =>
    obtain ⟨len, full⟩ := fits
    exact init_lent h below (.inr ⟨init, rfl⟩) len (fun _ m => by simp at m)
      (fun q k hk => written _ _ rfl (full q) k hk)

theorem init_from (xs : List Input) (as : List Arg) (m : Matches xs as) {ρ A s i} (h : Rel ρ A s)
    (below : Below i ρ) : ∃ ρ', Rel ρ' (A.push (factsFrom i xs)) (initFrom s xs as) ∧
      (initFrom s xs as).block = s.block ∧ (initFrom s xs as).pc = s.pc := by
  induction xs generalizing as ρ A s i with
  | nil =>
    cases as with
    | nil => exact ⟨ρ, by simpa [factsFrom, AState.push, initFrom] using h, rfl, rfl⟩
    | cons => exact m.elim
  | cons x xs ih =>
    cases as with
    | nil => exact m.elim
    | cons a as =>
      obtain ⟨ρ1, b1, h1⟩ := init_input h below m.1
      obtain ⟨ρ2, h2, hb, hp⟩ := ih as m.2 h1 b1
      have same : (initInput s x a).block = s.block ∧ (initInput s x a).pc = s.pc := by
        cases x <;> cases a <;> exact ⟨rfl, rfl⟩
      refine ⟨ρ2, ?_, hb.trans same.1, hp.trans same.2⟩
      simpa [factsFrom, AState.push, initFrom, List.append_assoc] using h2

theorem rel_empty (block : Nat) : Rel (fun _ => none) ⟨[], [], []⟩ ⟨block, 0, [], [], 0, []⟩ where
  inj := fun _ _ _ e => by cases e
  bound := fun _ _ e => by cases e
  len := rfl
  vals := fun i _ _ e => by simp at e
  distinct := fun i _ _ _ _ _ _ e => by simp at e
  cover := fun _ h => absurd h (Nat.not_lt_zero _)
  usedLt := fun _ m => by simp at m
  nodup := List.nodup_nil

/-! ## What `check` establishes -/

theorem forM_ok {ε α} {f : α → Except ε Unit} {l : List α} (h : l.forM f = .ok ()) : ∀ a ∈ l, f a = .ok () := by
  induction l with
  | nil => simp
  | cons x xs ih =>
    rw [List.forM_eq_forM, List.forM_cons] at h
    obtain ⟨_, hx, h⟩ := bind_ok h
    intro a ha
    rcases List.mem_cons.mp ha with rfl | ha
    · exact hx
    · exact ih h a ha

theorem any_good {o : Option AState} {q : AState → Bool} (h : o.any q = true) : ∃ g, o = some g ∧ q g = true := by
  cases o with
  | none => simp at h
  | some g => exact ⟨g, rfl, by simpa using h⟩

theorem validate_ok {p F} (h : validate p F = .ok ()) :
    Good F (p.entry, entryFacts p) ∧ Valid p F := by
  obtain ⟨_, he, h⟩ := bind_ok h
  refine ⟨any_good (req_ok he), fun bi A b hA hb => ?_⟩
  have := forM_ok h bi (List.mem_range.mpr (lt_of_get hb))
  simp only [validBlock, hA, hb] at this
  obtain ⟨outs, hf, this⟩ := bind_ok this
  have all := req_ok this
  rw [List.all_eq_true] at all
  exact ⟨outs, hf, fun o ho => any_good (all o ho)⟩

theorem check_ok {p} (h : check p = true) :
    ∃ F b, p.blocks[p.entry]? = some b ∧ Good F (p.entry, entryFacts p) ∧ Valid p F := by
  unfold check at h
  split at h
  · rename_i u ha
    unfold analyze at ha
    split at ha
    · cases ha
    · rename_i b hb
      obtain ⟨_, _, ha⟩ := bind_ok ha
      obtain ⟨F, _, ha⟩ := bind_ok ha
      exact ⟨F, b, hb, validate_ok ha⟩
  · cases h

theorem invariant {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) :
    ∃ F, Inv p F (run p n (init p args) ch) := by
  obtain ⟨F, b, hb, good, valid⟩ := check_ok h
  obtain ⟨ρ, rel, hbl, hpc⟩ := init_from p.inputs args m (rel_empty p.entry) (i := 0) (fun _ _ e => by cases e)
  have rel : Rel ρ (entryFacts p) (initFrom ⟨p.entry, 0, [], [], 0, []⟩ p.inputs args) := by
    simpa [AState.push, entryFacts] using rel
  exact ⟨F, run_ok valid n (enter (o := (p.entry, entryFacts p)) valid good hb hbl hpc rel) ch⟩

/-! ## The theorems -/

/-- No run of an accepted program, on arguments that match its inputs, reaches undefined behavior. -/
theorem sound {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) (why : Bad) :
    run p n (init p args) ch ≠ .ub why := by
  intro e
  obtain ⟨F, inv⟩ := invariant h m n ch
  rw [e] at inv
  exact inv

/-- G1: no access outside the pointer's view or its storage. -/
theorem no_out_of_bounds {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) :
    run p n (init p args) ch ≠ .ub .bounds := sound h m n ch _

/-- G2: no read without read permission, no write without write permission. -/
theorem no_permission_violation {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) :
    run p n (init p args) ch ≠ .ub .permission := sound h m n ch _

/-- G3: no use of storage after its lifetime, and no second end. -/
theorem no_use_after_lifetime {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) :
    run p n (init p args) ch ≠ .ub .lifetime := sound h m n ch _

/-- G4: no read of a byte that was never written. -/
theorem no_uninitialized_read {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) :
    run p n (init p args) ch ≠ .ub .uninit := sound h m n ch _

/-- G6: no linear token used twice, and none left over at a return. -/
theorem no_linear_violation {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) :
    run p n (init p args) ch ≠ .ub .linear := sound h m n ch _

/-- G6, positively: when an accepted program returns, the linear values it consumed are exactly the ones created,
each once. -/
theorem tokens_consumed_exactly_once {p} (h : check p = true) {args} (m : Matches p.inputs args) (n : Nat)
    (ch : Nat → Nat) {s : State} (e : run p n (init p args) ch = .done s) : s.used.Nodup ∧ ∀ id, id ∈ s.used ↔ id < s.next := by
  obtain ⟨F, inv⟩ := invariant h m n ch
  rw [e] at inv
  exact inv

end Xax
