import XaxModel.Nodes

/-! Blocks, joins, loops, returns and calls, and the theorems about whole programs.

The block-entry facts come from `infer`, which no proof looks at: `validate` checks that every edge proves what its
target assumes, and that check is all the induction needs.

A call is proved the same way: every function checks alone against what it declares it returns, and a call site checks
against that declaration. The invariant carries the callers that wait, so recursion needs no special case: the
induction is on the number of steps. -/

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
  own : ∀ id ∈ linIds vals, s.base ≤ id
  /-- nothing linear of this call is left behind -/
  all : ∀ id, s.base ≤ id → id < s.next → id ∈ s.used ∨ id ∈ linIds vals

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
  refine ⟨args.map val, ⟨run, len, by simp, ?_, ids_eq ▸ ids, ?_, ?_, ?_⟩⟩
  · intro k a ha
    obtain ⟨f, v, hf, q, hv, n⟩ := arg k a ha
    exact ⟨f, v, hf, by simp [ha, val, hv], q, hv, n⟩
  · intro id hid
    rw [ids_eq] at hid
    obtain ⟨a, ha, e⟩ := List.mem_filterMap.mp hid
    obtain ⟨_, _, _, _, _, _, _, u⟩ := lin a ha id e
    exact u
  · intro id hid
    rw [ids_eq] at hid
    obtain ⟨a, ha, e⟩ := List.mem_filterMap.mp hid
    obtain ⟨f, v, q, hv, n, l, _, _⟩ := lin a ha id e
    exact h.floor a f v id q n hv l
  · intro id hb hid
    rcases h.cover id hb hid with hu | ⟨a, f, v, q, n, hv, l⟩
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

/-- Values described by facts of the block's parameter types have those types. -/
theorem Rel.types {ρ A s} {params : List Ty} (h : Rel ρ A s) (ht : A.env.map Fact.ty = params.map some) :
    s.env.map Val.ty = params := by
  have : (s.env.map Val.ty).map some = params.map some := by
    rw [← ht]
    apply List.ext_getElem?
    intro k
    simp only [List.getElem?_map]
    cases hv : s.env[k]? with
    | none =>
      have : A.env[k]? = none := by
        rw [List.getElem?_eq_none_iff] at hv ⊢; rw [h.len]; exact hv
      simp [this]
    | some v =>
      have hk : k < A.env.length := h.len ▸ lt_of_get hv
      have hf := List.getElem?_eq_getElem hk
      have n : A.env[k] ≠ .spent := by
        intro q
        have : (params.map some)[k]? = some none := by
          rw [← ht, List.getElem?_map, hf, q]; rfl
        rw [List.getElem?_map, Option.map_eq_some_iff] at this
        obtain ⟨_, _, e⟩ := this
        cases e
      simp [hf, (h.vals k _ v hf hv).ty n]
  exact (List.map_inj_right (fun _ _ => Option.some.inj)).mp this

theorem jump_ok {p ρ A s e drop o} (h : Rel ρ A s) (hc : checkEdge p A e drop = .ok o) :
    ∃ vals b, jump p e s = .ok { s with block := o.1, pc := 0, env := vals } ∧ p.blocks[o.1]? = some b ∧
      Rel ρ o.2 { s with block := o.1, pc := 0, env := vals } := by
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
    have rel : Rel ρ ⟨fs, sub A.live A.ended, A.ended⟩ { s with block := e.target, pc := 0, env := vals } := {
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
      baseLe := h.baseLe
      floor := by
        intro k f v id _ _ hv l
        exact q.own id (List.mem_filterMap.mpr ⟨v, List.mem_of_getElem? hv, l⟩)
      cover := by
        intro id hlo hid
        rcases q.all id hlo hid with hu | m
        · exact .inl hu
        · obtain ⟨v, hv, l⟩ := List.mem_filterMap.mp m
          obtain ⟨k, hk⟩ := List.getElem?_of_mem hv
          have hk' : k < fs.length := len ▸ lt_of_get hk
          have hf := List.getElem?_eq_getElem hk'
          obtain ⟨_, _, _, _, n⟩ := pos k _ v hf hk
          exact .inr ⟨k, _, v, hf, n, hk, l⟩
      usedLt := h.usedLt
      nodup := h.nodup
      memLe := h.memLe
      mine := h.mine }
    have types : vals.map Val.ty = b.params := rel.types ht
    have free : ∀ x, x ∈ linIds vals → x ∉ s.used := fun x hx => (q.unused x hx).1
    exact ⟨vals, b, by simp [jump, q.run, hb, types, need, q.ids, eq_true free, bind, Except.bind], hb, rel⟩

/-! ## Return -/

theorem consumeAll_ok (ids : List Nat) (s : State) (nd : ids.Nodup) (free : ∀ id ∈ ids, id ∉ s.used)
    (own : ∀ id ∈ ids, s.base ≤ id) : consumeAll s ids = .ok { s with used := ids.reverse ++ s.used } := by
  induction ids generalizing s with
  | nil => rfl
  | cons x xs ih =>
    obtain ⟨hx, nd⟩ := List.nodup_cons.mp nd
    have := ih { s with used := x :: s.used } nd (fun id hid => by
      simp only [List.mem_cons, not_or]
      exact ⟨fun q => hx (q ▸ hid), free id (by simp [hid])⟩) (fun id hid => own id (by simp [hid]))
    have nx : x ∉ s.used := free x (by simp)
    have low : ¬x < s.base := Nat.not_lt.mpr (own x (by simp))
    simp [consumeAll, consume, nx, low, bind, Except.bind, this]

/-- After the outermost return every linear value ever created has been consumed, each once. -/
def Settled (s : State) : Prop := s.used.Nodup ∧ ∀ id, id ∈ s.used ↔ id < s.next

theorem ret_ok {ρ A s vals fs} (h : Rel ρ A s) (hc : checkArgs A vals .linearContinuation = .ok fs) :
    ∃ ids, ret vals s = .ok { s with used := ids ++ s.used } ∧ (ids ++ s.used).Nodup ∧
      (∀ id ∈ ids, s.base ≤ id ∧ id < s.next) ∧ (∀ id, s.base ≤ id → id < s.next → id ∈ ids ++ s.used) := by
  obtain ⟨vs, q⟩ := passed h hc
  have free : ∀ id ∈ linIds vs, id ∉ s.used := fun id hid => (q.unused id hid).1
  have all : ∀ id, s.base ≤ id → id < s.next → id ∈ (linIds vs).reverse ++ s.used := by
    intro id hb hid
    rcases q.all id hb hid with hu | m
    · exact List.mem_append_right _ hu
    · exact List.mem_append_left _ (List.mem_reverse.mpr m)
  have guard : ((List.range s.next).all fun id =>
      decide (id < s.base) || ((linIds vs).reverse ++ s.used).contains id) = true := by
    simp only [List.all_eq_true, List.mem_range, Bool.or_eq_true, decide_eq_true_eq, List.contains_iff_mem]
    intro id hid
    by_cases low : id < s.base
    · exact .inl low
    · exact .inr (all id (Nat.not_lt.mp low) hid)
  refine ⟨(linIds vs).reverse, ?_, ?_, fun id m => ?_, all⟩
  · simp only [ret, q.run, bind, Except.bind, consumeAll_ok _ _ q.ids free q.own]
    simp only [need, guard, ite_true]
  · refine List.nodup_append.mpr ⟨?_, h.nodup, fun a ha b hb e => ?_⟩
    · exact List.pairwise_reverse.mpr (q.ids.imp Ne.symm)
    · subst e; exact free a (List.mem_reverse.mp ha) hb
  · have m := List.mem_reverse.mp m
    exact ⟨q.own id m, (q.unused id m).2⟩

/-! ## Calls: what is lent -/

/-- What a caller took for a callee's inputs: each lent view is a live storage object, as the callee declares it. -/
inductive Offered (ρ : SiteMap) (mem : List Cell) :
    List Input → List (Option (Site × List Nat)) → List Item → Prop
  | nil : Offered ρ mem [] [] []
  | int {is ts its n} : Offered ρ mem is ts its → Offered ρ mem (.int :: is) (none :: ts) (.int n :: its)
  | view {is ts its size perm init x bytes st c} (named : ρ x = some st) (cell : mem[st]? = some c)
      (live : c.live = true) (len : c.bytes.length = size) (listed : ∀ k ∈ bytes, (readByte c k).isSome = true)
      (full : x.full = true → ∀ k < c.bytes.length, (readByte c k).isSome = true)
      (whole : init = true → ∀ k < c.bytes.length, (readByte c k).isSome = true) :
      Offered ρ mem is ts its →
      Offered ρ mem (.view size (some perm) init :: is) (some (x, bytes) :: ts) (.view st size perm :: its)

/-- The lent storage, position by position: what the caller's facts say when it gets it back. -/
def Lent (ρ : SiteMap) (mem : List Cell) (inputs : List Input) (taken : List (Option (Site × List Nat)))
    (lent : List (Option Nat)) : Prop :=
  ∀ (i : Nat) x bytes, taken[i]? = some (some (x, bytes)) → ∃ st c size perm init,
    inputs[i]? = some (.view size perm init) ∧ lent[i]? = some (some st) ∧ ρ x = some st ∧ mem[st]? = some c ∧
    c.live = true ∧ c.bytes.length = size ∧ (∀ k ∈ bytes, (readByte c k).isSome = true) ∧
    (x.full = true → ∀ k < c.bytes.length, (readByte c k).isSome = true)

/-- In the callee, the site of view input `i` names the storage lent to it. -/
def Views (ρ : SiteMap) (inputs : List Input) (lent : List (Option Nat)) : Prop :=
  ∀ (i : Nat) size perm init st, inputs[i]? = some (.view size perm init) → lent[i]? = some (some st) →
    ρ (.view i init) = some st

theorem Offered.lent {ρ mem is ts its} (h : Offered ρ mem is ts its) : Lent ρ mem is ts (its.map Item.storage) := by
  induction h with
  | nil => intro i x bytes e; simp at e
  | int _ ih =>
    intro i x bytes e
    cases i with
    | zero => simp at e
    | succ i => simpa using ih i x bytes (by simpa using e)
  | view named cell live len listed full _ _ ih =>
    intro i x bytes e
    cases i with
    | zero =>
      simp at e
      obtain ⟨rfl, rfl⟩ := e
      exact ⟨_, _, _, _, _, rfl, rfl, named, cell, live, len, listed, full⟩
    | succ i => simpa using ih i x bytes (by simpa using e)

theorem Offered.site {ρ mem is ts its} (h : Offered ρ mem is ts its) {st} (m : st ∈ its.filterMap Item.storage) :
    ∃ x ∈ ts.filterMap (Option.map Prod.fst), ρ x = some st := by
  induction h with
  | nil => simp at m
  | int _ ih =>
    obtain ⟨x, hx, e⟩ := ih (by simpa [Item.storage] using m)
    exact ⟨x, by simpa using hx, e⟩
  | view named _ _ _ _ _ _ _ ih =>
    simp only [List.filterMap_cons, Item.storage, List.mem_cons] at m
    rcases m with rfl | m
    · exact ⟨_, by simp, named⟩
    · obtain ⟨x, hx, e⟩ := ih m
      exact ⟨x, by simp [hx], e⟩

/-- Distinct sites are distinct storage, so no storage is lent twice. -/
theorem Offered.nodup {ρ mem is ts its} (h : Offered ρ mem is ts its)
    (inj : ∀ x y n, ρ x = some n → ρ y = some n → x = y) (nd : (ts.filterMap (Option.map Prod.fst)).Nodup) :
    (its.filterMap Item.storage).Nodup := by
  induction h with
  | nil => simp
  | int _ ih =>
    simp only [List.filterMap_cons, Item.storage]
    exact ih (by simpa using nd)
  | view named _ _ _ _ _ _ rest ih =>
    simp only [List.filterMap_cons, Option.map_some, List.nodup_cons] at nd
    simp only [List.filterMap_cons, Item.storage, List.nodup_cons]
    refine ⟨fun m => ?_, ih nd.2⟩
    obtain ⟨y, hy, e⟩ := rest.site m
    exact nd.1 (inj _ _ _ named e ▸ hy)

theorem aOwn_ok {A o x A'} (h : aOwn A o x = .ok A') :
    A.env[o]? = some (.own (some x)) ∧ A' = { A with env := A.env.set o .spent } := by
  obtain ⟨g, hg, h⟩ := bind_ok h
  split at h
  · obtain ⟨u, hu, h⟩ := bind_ok h
    cases h
    have e := req_ok hu
    simp at e
    subst e
    exact ⟨get_ok hg, rfl⟩
  · cases h

theorem written_ok {c : Cell} (h : ∀ k < c.bytes.length, (readByte c k).isSome = true) : written c = true := by
  simp only [written, List.all_eq_true]
  intro b m
  obtain ⟨k, hk, e⟩ := List.getElem_of_mem m
  have := h k hk
  rw [readByte, List.getElem?_eq_getElem hk, e] at this
  simpa using this

theorem perm_self (p : Perm) : (p.inter p == p) = true := by
  cases p with
  | mk r w => cases r <;> cases w <;> rfl

theorem lend_ok {ρ} (inputs : List Input) : ∀ (args : List Nat) (A : AState) (s : State), Rel ρ A s →
    ∀ A₂ taken, aLend A inputs args = .ok (A₂, taken) →
    ∃ ids items, lend s inputs args = .ok ({ s with used := ids ++ s.used }, items) ∧
      Rel ρ A₂ { s with used := ids ++ s.used } ∧ (∀ id ∈ ids, s.base ≤ id) ∧ Offered ρ s.mem inputs taken items := by
  induction inputs with
  | nil =>
    intro args A s h A₂ taken hc
    cases args with
    | nil =>
      cases hc
      exact ⟨[], [], rfl, h, by simp, .nil⟩
    | cons => simp [aLend] at hc
  | cons x is ih =>
    intro args A s h A₂ taken hc
    cases x with
    | int =>
      cases args with
      | nil => simp [aLend] at hc
      | cons a as =>
        simp only [aLend] at hc
        obtain ⟨_, ha, hc⟩ := bind_ok hc
        obtain ⟨⟨A', l⟩, hr, hc⟩ := bind_ok hc
        cases hc
        obtain ⟨n, hn⟩ := h.getInt (aInt_ok ha)
        obtain ⟨ids, items, run, rel, own, off⟩ := ih as A s h _ _ hr
        exact ⟨ids, .int n :: items, by simp [lend, hn, run, bind, Except.bind], rel, own, .int off⟩
    | linear => simp [aLend] at hc
    | storage => simp [aLend] at hc
    | view size ptr init =>
      cases ptr with
      | none => simp [aLend] at hc
      | some perm =>
        match args, hc with
        | [], hc => simp [aLend] at hc
        | [_], hc => simp [aLend] at hc
        | [_, _], hc => simp [aLend] at hc
        | p :: o :: t :: as, hc =>
          simp only [aLend] at hc
          obtain ⟨f, hp, hc⟩ := bind_ok hc
          obtain ⟨_, h1, hc⟩ := bind_ok hc
          obtain ⟨_, h2, hc⟩ := bind_ok hc
          obtain ⟨A₁, ho, hc⟩ := bind_ok hc
          obtain ⟨⟨bytes, A₃⟩, ht, hc⟩ := bind_ok hc
          obtain ⟨_, h3, hc⟩ := bind_ok hc
          obtain ⟨⟨A', l⟩, hr, hc⟩ := bind_ok hc
          cases hc
          have h1 := req_ok h1
          have h2 := req_ok h2
          have h3 := req_ok h3
          simp only [decide_eq_true_eq] at h1 h2
          obtain ⟨st, c, g, cf, a, e, hb⟩ := h.ptr hp
          have live : c.live = true := by
            simp only [cellFor, e] at cf
            split at cf
            · assumption
            · cases cf
          have len : c.bytes.length = size := by omega
          obtain ⟨hown, rfl⟩ := aOwn_ok ho
          obtain ⟨v, hv, rv⟩ := h.get hown
          cases v <;> first | exact rv.elim | skip
          rename_i oid ost
          cases ost with
          | none => exact rv.elim
          | some ost =>
            have q : ost = st := by
              have := rv.2.1
              rw [a] at this
              exact (Option.some.inj this).symm
            subst q
            obtain ⟨hf, _⟩ := aTok_ok ht
            have ne : o ≠ t := by
              intro q; subst q
              simp [List.getElem?_set_self (lt_of_get hown)] at hf
            obtain ⟨k1, rel1⟩ := h.consume hown (by simp) hv rfl
            have low1 : s.base ≤ oid := h.floor o _ _ oid hown (by simp) hv rfl
            obtain ⟨w, hw, rw'⟩ := rel1.get hf
            cases w <;> first | exact rw'.elim | skip
            rename_i tid tst
            have q : tst = ost := by
              have := rw'.2.1
              rw [a] at this
              exact (Option.some.inj this).symm
            subst q
            obtain ⟨id, low2, gt, k2, rel2, listed, full⟩ := rel1.token ht a e
            have q : id = tid := by
              have hw' : s.env[t]? = some (.tok tid tst) := hw
              simpa [getTok, hw'] using gt.symm
            subst q
            have whole : init = true → ∀ k < c.bytes.length, (readByte c k).isSome = true := by
              intro q k hk
              subst q
              simp only [Bool.not_true, Bool.false_or, Bool.or_eq_true] at h3
              rcases h3 with q | q
              · exact full q k hk
              · have := covered_read (a := 0) (size := size) q listed (Nat.le_refl 0) (by omega) k (by omega)
                simpa using this
            have inited : (!init || written c) = true := by
              cases init with
              | false => rfl
              | true => simpa using written_ok (whole rfl)
            obtain ⟨ids, items, run, rel, own, off⟩ := ih as A₃ _ rel2 _ _ hr
            refine ⟨ids ++ [id, oid], .view tst size perm :: items, ?_, ?_, ?_,
              .view a e live len listed full whole off⟩
            · have hw' : s.env[t]? = some (.tok id tst) := hw
              have g1 : getTokAt s t = .ok (id, tst) := by simp [getTokAt, hw']
              have g0 : getOwn s o = .ok (oid, tst) := by simp [getOwn, hv]
              simp [lend, g, cf, need, h1.1, h1.2, len, h2, inited, g0, g1, k1, k2, run, bind, Except.bind,
                List.append_assoc]
            · simpa [List.append_assoc] using rel
            · intro j m
              rcases List.mem_append.mp m with m | m
              · exact own j m
              · simp only [List.mem_cons, List.not_mem_nil, or_false] at m
                rcases m with rfl | rfl
                · exact low2
                · exact low1

/-! ## Calls: the callee starts -/

theorem rel_empty (s : State) (env : s.env = []) (base : s.base = s.next) (mem : s.memBase ≤ s.mem.length)
    (used : ∀ id ∈ s.used, id < s.next) (nd : s.used.Nodup) : Rel (fun _ => none) ⟨[], [], []⟩ s where
  inj := fun _ _ _ e => by cases e
  bound := fun _ _ e => by cases e
  len := by simp [env]
  vals := fun i _ _ e => by simp at e
  distinct := fun i _ _ _ _ _ _ e => by simp at e
  baseLe := Nat.le_of_eq base
  floor := fun i _ _ _ e => by simp at e
  cover := fun id h h' => by omega
  usedLt := used
  nodup := nd
  memLe := mem
  mine := fun _ _ e => by cases e

/-- `hand` only appends values. -/
theorem hand_frame (items : List Item) : ∀ (s : State),
    hand s items = { s with env := (hand s items).env, next := (hand s items).next } := by
  induction items with
  | nil => intro s; rfl
  | cons x xs ih =>
    intro s
    cases x <;> (simp only [hand]; exact ih _)

theorem entry_ok {ρc mem is ts items} (off : Offered ρc mem is ts items) :
    ∀ (i : Nat) (ρ : SiteMap) (A : AState) (t : State), Rel ρ A t → t.mem = mem →
    (∀ x n, ρ x = some n → (∃ j f, j < i ∧ x = .view j f) ∧ n ∉ items.filterMap Item.storage) →
    (items.filterMap Item.storage).Nodup →
    ∃ ρ', Rel ρ' (A.push (factsFrom i is)) (hand t items) ∧
      (∀ x, (∀ j f, i ≤ j → x ≠ .view j f) → ρ' x = ρ x) ∧
      ∀ j size perm init st, is[j]? = some (.view size perm init) → (items.map Item.storage)[j]? = some (some st) →
        ρ' (.view (i + j) init) = some st := by
  induction off with
  | nil =>
    intro i ρ A t h _ _ _
    exact ⟨ρ, by simpa [factsFrom, AState.push, hand] using h, fun _ _ => rfl, fun j _ _ _ _ e => by simp at e⟩
  | @int is ts its n _ ih =>
    intro i ρ A t h hm named nd
    obtain ⟨ρ', rel, keep, views⟩ := ih (i + 1) ρ _ _ (h.pushInt n) hm
      (fun x m e => by
        obtain ⟨⟨j, f, lt, q⟩, out⟩ := named x m e
        exact ⟨⟨j, f, Nat.lt_succ_of_lt lt, q⟩, by simpa only [List.filterMap_cons, Item.storage] using out⟩)
      (by simpa only [List.filterMap_cons, Item.storage] using nd)
    refine ⟨ρ', by simpa [factsFrom, inputFacts, AState.push, hand, List.append_assoc] using rel,
      fun x q => keep x (fun j f le => q j f (by omega)), fun j size perm init st e e' => ?_⟩
    cases j with
    | zero => simp at e
    | succ j =>
      have := views j size perm init st (by simpa using e) (by simpa using e')
      rwa [show i + (j + 1) = i + 1 + j by omega]
  | @view is ts its size perm init x bytes st c _ cell live len _ _ whole _ ih =>
    intro i ρ A t h hm named nd
    simp only [List.filterMap_cons, Item.storage, List.nodup_cons] at nd
    let y := Site.view i init
    let ρ₁ := ρ.set y (some st)
    have at_y : ρ₁ y = some st := by simp [ρ₁, SiteMap.set]
    have free : ρ y = none := by
      cases e : ρ y with
      | none => rfl
      | some n =>
        obtain ⟨⟨j, f, lt, q⟩, _⟩ := named _ _ e
        simp only [y, Site.view.injEq] at q
        omega
    have fresh : ∀ z, ρ z ≠ some st := fun z e => (named z st e).2 (by simp [Item.storage])
    have cellt : t.mem[st]? = some c := hm ▸ cell
    have h1 := h.name y st free fresh (lt_of_get cellt) (fun q => by cases q)
    have h2 := h1.push (f := .ptr (some ⟨y, 0, size, perm⟩)) (v := .ptr st 0 size perm)
      ⟨at_y, rfl, rfl, rfl, c, cellt, by omega, fun _ => live⟩ rfl
    have h3 := h2.pushLin (f := .own (some y)) (v := .own t.next (some st))
      ⟨⟨fun m => Nat.lt_irrefl _ (h.usedLt _ m), Nat.lt_succ_self _⟩, at_y, c, cellt, fun _ => live⟩ rfl (by simp)
    have h4 := h3.pushLin (f := .tok (some (y, []))) (v := .tok (t.next + 1) st)
      ⟨⟨fun m => by have := h.usedLt _ m; dsimp only at m ⊢; omega, Nat.lt_succ_self _⟩, at_y, c, cellt, by simp,
        fun q => whole q⟩ rfl (by simp)
    have h5 : Rel ρ₁ (A.push (inputFacts i (.view size (some perm) init)))
        { t with env := t.env ++ [.ptr st 0 size perm, .own t.next (some st), .tok (t.next + 1) st],
                 next := t.next + 2 } := by
      simp only [AState.push, List.append_assoc, List.cons_append, List.nil_append] at h4
      simp only [inputFacts, AState.push, List.cons_append, List.nil_append]
      exact h4.congr (by simp) rfl rfl rfl
    obtain ⟨ρ', rel, keep, views⟩ := ih (i + 1) ρ₁ _ _ h5 hm
      (fun z m e => by
        simp only [ρ₁, SiteMap.set] at e
        split at e
        · rename_i q
          cases e
          exact ⟨⟨i, init, Nat.lt_succ_self _, q⟩, nd.1⟩
        · obtain ⟨⟨j, f, lt, q⟩, out⟩ := named z m e
          refine ⟨⟨j, f, Nat.lt_succ_of_lt lt, q⟩, fun k => out ?_⟩
          simp [Item.storage, k])
      nd.2
    refine ⟨ρ', by simpa [factsFrom, AState.push, hand, List.append_assoc] using rel, fun z q => ?_,
      fun j size' perm' init' st' e e' => ?_⟩
    · rw [keep z (fun j f le => q j f (by omega))]
      have ne : z ≠ y := q i init (Nat.le_refl _)
      simp [ρ₁, SiteMap.set, ne]
    · cases j with
      | zero =>
        simp [Item.storage] at e e'
        obtain ⟨_, _, rfl⟩ := e
        subst e'
        have : ρ' y = ρ₁ y := keep y (fun j f le q => by simp only [y, Site.view.injEq] at q; omega)
        simpa [y] using this.trans at_y
      | succ j =>
        have := views j size' perm' init' st' (by simpa using e) (by simpa [Item.storage] using e')
        rwa [show i + (j + 1) = i + 1 + j by omega]

/-! ## Calls: the callee returns -/

theorem collect_ok {ρ A s ρc mem inputs taken lent} (h : Rel ρ A s) (hm : s.mem = mem) (views : Views ρ inputs lent)
    (lentOk : Lent ρc mem inputs taken lent) (outs : List Output) :
    ∀ vals fs, returnsAs inputs A outs vals = true → aGive inputs taken outs = .ok fs →
      ∃ items, collect s inputs lent outs vals = .ok items ∧
        ∀ A₀ (t : State), t.mem = mem → Rel ρc A₀ t → Rel ρc (A₀.push fs) (hand t items) := by
  induction outs with
  | nil =>
    intro vals fs hr hg
    cases vals with
    | nil =>
      cases hg
      exact ⟨[], rfl, fun A₀ t _ r => by simpa [AState.push, hand] using r⟩
    | cons => simp [returnsAs] at hr
  | cons o os ih =>
    intro vals fs hr hg
    cases o with
    | int =>
      cases vals with
      | nil => simp [returnsAs] at hr
      | cons v vs =>
        simp only [returnsAs, Bool.and_eq_true, beq_iff_eq] at hr
        simp only [aGive] at hg
        obtain ⟨fs', hg', hg⟩ := bind_ok hg
        cases hg
        obtain ⟨n, hn⟩ := h.getInt hr.1
        obtain ⟨items, run, give⟩ := ih vs fs' hr.2 hg'
        refine ⟨.int n :: items, by simp [collect, hn, run, bind, Except.bind], fun A₀ t tm r => ?_⟩
        have := give _ { t with env := t.env ++ [.int n] } tm (r.pushInt n)
        simpa [AState.push, hand, List.append_assoc] using this
    | view i perm =>
      match vals, hr with
      | [], hr => simp [returnsAs] at hr
      | [_], hr => simp [returnsAs] at hr
      | [_, _], hr => simp [returnsAs] at hr
      | p :: o' :: tk :: vs, hr =>
        simp only [returnsAs] at hr
        cases hin : inputs[i]? with
        | none => simp [hin] at hr
        | some inp =>
        cases inp with
        | int => simp [hin] at hr
        | linear => simp [hin] at hr
        | storage => simp [hin] at hr
        | view size ptr init =>
          simp only [hin, Bool.and_eq_true, beq_iff_eq] at hr
          obtain ⟨⟨⟨hp, ho⟩, ht⟩, hr⟩ := hr
          simp only [aGive, hin] at hg
          split at hg
          · rename_i size' _ _ x bytes e1 e2
            cases e1
            obtain ⟨fs', hg', hg⟩ := bind_ok hg
            cases hg
            have e2' : taken[i]? = some (some (x, bytes)) := by
              rcases q : taken[i]? with _ | (_ | a) <;> simp [q] at e2
              exact e2 ▸ rfl
            obtain ⟨st, c, size'', _, _, hin', hl, named, cell, live, len, listed, full⟩ := lentOk i x bytes e2'
            have q : size'' = size := by
              rw [hin] at hin'
              injection hin' with h'
              injection h' with h'
              exact h'.symm
            rw [q] at len
            clear hin' q
            have hs : ρ (.view i init) = some st := views i size ptr init st hin hl
            have cells : s.mem[st]? = some c := hm ▸ cell
            have at_ : ∀ n, ρ (.view i init) = some n → n = st := fun n e => by
              rw [hs] at e; exact (Option.some.inj e).symm
            -- the pointer
            obtain ⟨v, hv, r⟩ := h.get hp
            cases v <;> first | exact r.elim | skip
            rename_i pst off ext q
            obtain ⟨a, e1, e2, e3, c', e', hb, _⟩ := r
            simp only at e1 e2 e3
            rw [e3] at hv
            rw [e1, e2] at hv hb
            obtain rfl := at_ _ a
            rw [cells] at e'; cases e'
            have gp : getPtr s p = .ok (pst, 0, size, perm) := by simp [getPtr, hv]
            have cf : cellFor s pst = .ok c := by simp [cellFor, cells, live]
            -- the owner
            obtain ⟨w, hw, r⟩ := h.get ho
            cases w <;> first | exact r.elim | skip
            rename_i oid ost
            cases ost with
            | none => exact r.elim
            | some ost =>
              obtain rfl := at_ _ r.2.1
              have go : getOwn s o' = .ok (oid, ost) := by simp [getOwn, hw]
              -- the token
              split at ht
              · rename_i y bs htk
                obtain rfl : y = Site.view i init := by simpa using ht
                obtain ⟨u, hu, r'⟩ := h.get htk
                cases u <;> first | exact r'.elim | skip
                rename_i tid tst
                obtain ⟨_, a', c'', e'', _, all⟩ := r'
                obtain rfl := at_ _ a'
                rw [cells] at e''; cases e''
                have gt : getTokAt s tk = .ok (tid, tst) := by simp [getTokAt, hu]
                have inited : (!init || written c) = true := by
                  cases init with
                  | false => rfl
                  | true => simpa using written_ok (all rfl)
                obtain ⟨items, run, give⟩ := ih vs fs' hr hg'
                refine ⟨.view tst size perm :: items, ?_, fun A₀ t tm r => ?_⟩
                · simp [collect, hin, hl, gp, cf, go, gt, need, perm_self, inited, run, bind, Except.bind]
                · have cellt : t.mem[tst]? = some c := tm ▸ cell
                  have h2 := r.push (f := .ptr (some ⟨x, 0, size, perm⟩)) (v := .ptr tst 0 size perm)
                    ⟨named, rfl, rfl, rfl, c, cellt, by omega, fun _ => live⟩ rfl
                  have h3 := h2.pushLin (f := .own (some x)) (v := .own t.next (some tst))
                    ⟨⟨fun m => Nat.lt_irrefl _ (r.usedLt _ m), Nat.lt_succ_self _⟩, named, c, cellt, fun _ => live⟩
                    rfl (by simp)
                  have h4 := h3.pushLin (f := .tok (some (x, bytes))) (v := .tok (t.next + 1) tst)
                    ⟨⟨fun m => by have := r.usedLt _ m; dsimp only at m ⊢; omega, Nat.lt_succ_self _⟩, named, c, cellt,
                      listed, full⟩ rfl (by simp)
                  have := give _ { t with
                    env := t.env ++ [.ptr tst 0 size perm, .own t.next (some tst), .tok (t.next + 1) tst],
                    next := t.next + 2 } tm (by
                      simp only [AState.push, List.append_assoc, List.cons_append, List.nil_append] at h4
                      exact h4.congr (A := { A₀ with env := A₀.env ++
                        [.ptr (some ⟨x, 0, size, perm⟩), .own (some x), .tok (some (x, bytes))] }) (by simp) rfl rfl rfl)
                  simpa [AState.push, hand, List.append_assoc] using this
              · cases ht
          · cases hg

/-! ## The invariant -/

/-- The facts on an edge prove what the table assumes at its target. -/
def Good (F : Table) (o : Nat × AState) : Prop := ∃ g, F.get o.1 = some g ∧ g.le o.2 = true

/-- A valid table: every block it describes checks from its facts, into facts it describes. -/
def Valid (M : Module) (p : Program) (d : Option (List Output)) (F : Table) : Prop :=
  ∀ (bi : Nat) A b, F.get bi = some A → p.blocks[bi]? = some b →
    ∃ outs, flow M p d bi b.term 0 b.nodes A = .ok outs ∧ ∀ o ∈ outs, Good F o

/-- What holds at node `pc` of block `block`: the rest of the block checks from `A`. -/
def Goes (M : Module) (p : Program) (d : Option (List Output)) (block pc : Nat) (A : AState) : Prop :=
  ∃ F b outs, Valid M p d F ∧ p.blocks[block]? = some b ∧
    flow M p d block b.term pc (b.nodes.drop pc) A = .ok outs ∧ ∀ o ∈ outs, Good F o

/-- What the running function was checked to return: what it declares, if something called it. -/
def declared (top : Option (List Output)) (stack : List Frame) (fn : Func) : Option (List Output) :=
  match stack with
  | [] => top
  | _ :: _ => some fn.outputs

def lentTo : List Frame → List (Option Nat)
  | [] => []
  | F :: _ => F.lent

/-- The callers waiting below the running function `g`, whose call began at linear value `base` and storage `memBase`.
Each waits with facts that hold of its own values, which the callee cannot reach: they are below `base`, and its
storage is below `memBase`. -/
def Waiting (M : Module) (top : Option (List Output)) (mem : List Cell) (used : List Nat) :
    List Frame → Func → Nat → Nat → Prop
  | [], _, base, _ => base = 0
  | F :: rest, g, base, memBase =>
      ∃ ρ A taken fs used₀,
        aGive g.body.inputs taken g.outputs = .ok fs ∧
        Goes M F.fn.body (declared top rest F.fn) F.block (F.pc + 1) (A.push fs) ∧
        Rel ρ A ⟨F.block, F.pc, F.env, mem, base, used₀, F.fn, F.base, F.memBase, rest⟩ ∧
        (∀ id, id ∈ used₀ ↔ id ∈ used ∧ id < base) ∧
        (∀ x n, ρ x = some n → n < memBase) ∧ F.memBase ≤ memBase ∧
        Lent ρ mem g.body.inputs taken F.lent ∧ Views ρ F.fn.body.inputs (lentTo rest) ∧
        Waiting M top mem used rest F.fn F.base F.memBase

def Inv (M : Module) (top : Option (List Output)) : Config → Prop
  | .run s => ∃ ρ A, Rel ρ A s ∧ Goes M s.fn.body (declared top s.stack s.fn) s.block s.pc A ∧
      Views ρ s.fn.body.inputs (lentTo s.stack) ∧ Waiting M top s.mem s.used s.stack s.fn s.base s.memBase
  | .done s => Settled s
  | .trapped => True
  | .ub _ => False

/-- The callers are not affected by what the callee does with its own values and storage. -/
theorem Waiting.mono {M top mem mem' used used'} (stack : List Frame) : ∀ (g : Func) (base memBase : Nat),
    Waiting M top mem used stack g base memBase → Kept memBase mem mem' →
    (∀ id, id < base → (id ∈ used' ↔ id ∈ used)) → Waiting M top mem' used' stack g base memBase := by
  induction stack with
  | nil => intro _ _ _ h _ _; exact h
  | cons F rest ih =>
    intro g base memBase h kept same
    obtain ⟨ρ, A, taken, fs, used₀, hg, goes, rel, iff, below, le, lent, views, up⟩ := h
    have low : F.base ≤ base := rel.baseLe
    refine ⟨ρ, A, taken, fs, used₀, hg, goes, rel.memory kept below,
      fun id => (iff id).trans ⟨fun ⟨m, l⟩ => ⟨(same id l).mpr m, l⟩, fun ⟨m, l⟩ => ⟨(same id l).mp m, l⟩⟩,
      below, le, fun i x bytes e => ?_, views,
      ih _ _ _ up (kept.mono le) (fun id l => same id (Nat.lt_of_lt_of_le l low))⟩
    obtain ⟨st, c, size, perm, init, hin, hl, named, cell, live, len, listed, full⟩ := lent i x bytes e
    obtain ⟨c', cell', len', live', mono⟩ := kept.2 st c (below _ _ named) cell
    exact ⟨st, c', size, perm, init, hin, hl, named, cell', live' ▸ live, len' ▸ len,
      fun k m => mono k (listed k m), fun q k hk => mono k (full q k (len' ▸ hk))⟩

/-- Arriving at the start of a block. -/
theorem arrive {M p d F ρ o s} (valid : Valid M p d F) (good : Good F o) {b} (hb : p.blocks[o.1]? = some b)
    (h : Rel ρ o.2 s) : ∃ A, Rel ρ A s ∧ Goes M p d o.1 0 A := by
  obtain ⟨g, hg, le⟩ := good
  obtain ⟨outs, hf, all⟩ := valid _ _ _ hg hb
  exact ⟨g, h.weaken le, F, b, outs, valid, hb, hf, all⟩

/-- A module whose every function checks, and what checking gives. -/
def Checked (M : Module) (p : Program) (d : Option (List Output)) : Prop :=
  ∃ F b, p.blocks[p.entry]? = some b ∧ (entryFacts p).env.map Fact.ty = b.params.map some ∧
    Good F (p.entry, entryFacts p) ∧ Valid M p d F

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

theorem validate_ok {M p d F} (h : validate M p d F = .ok ()) :
    Good F (p.entry, entryFacts p) ∧ Valid M p d F := by
  obtain ⟨_, he, h⟩ := bind_ok h
  refine ⟨any_good (req_ok he), fun bi A b hA hb => ?_⟩
  have := forM_ok h bi (List.mem_range.mpr (lt_of_get hb))
  simp only [validBlock, hA, hb] at this
  obtain ⟨outs, hf, this⟩ := bind_ok this
  have all := req_ok this
  rw [List.all_eq_true] at all
  exact ⟨outs, hf, fun o ho => any_good (all o ho)⟩

theorem checks_ok {M d p} (h : checks M d p = true) : Checked M p d := by
  unfold checks at h
  split at h
  · rename_i u ha
    unfold analyze at ha
    split at ha
    · cases ha
    · rename_i b hb
      obtain ⟨_, ht, ha⟩ := bind_ok ha
      obtain ⟨F, _, ha⟩ := bind_ok ha
      have ht := req_ok ht
      simp only [decide_eq_true_eq] at ht
      exact ⟨F, b, hb, ht, validate_ok ha⟩
  · cases h

theorem good_fn {M : Module} {f g} (good_ : good M = true) (h : M.fn f = some g) :
    checks M (some g.outputs) g.body = true := by
  have at_ : M[f]? = some (some g) := by
    simp only [Module.fn] at h
    rcases q : M[f]? with _ | (_ | a) <;> simp [q] at h
    exact h ▸ rfl
  exact (List.all_eq_true.mp good_) (some g) (Array.mem_toList_iff.mpr (Array.mem_of_getElem? at_))

/-! ## Steps -/

theorem call_step {M top ρ A s f args A'} {bi k} (good_ : good M = true) (h : Rel ρ A s)
    (ht : transfer M bi k (.call f args) A = .ok A')
    (goes : Goes M s.fn.body (declared top s.stack s.fn) s.block (s.pc + 1) A')
    (views : Views ρ s.fn.body.inputs (lentTo s.stack))
    (up : Waiting M top s.mem s.used s.stack s.fn s.base s.memBase) :
    ∃ s', enterCall M f args s = .ok s' ∧ Inv M top (.run s') := by
  simp only [transfer] at ht
  split at ht
  · cases ht
  · rename_i g hg
    obtain ⟨⟨A₂, taken⟩, hl, ht⟩ := bind_ok ht
    obtain ⟨_, hn, ht⟩ := bind_ok ht
    obtain ⟨fs, hgive, ht⟩ := bind_ok ht
    cases ht
    have hn := req_ok hn
    simp only [decide_eq_true_eq] at hn
    obtain ⟨ids, items, run, rel, own, off⟩ := lend_ok _ _ _ _ h _ _ hl
    obtain ⟨F, b, hb, htys, goodF, valid⟩ := checks_ok (good_fn good_ hg)
    have nd := off.nodup h.inj hn
    let F₀ : Frame := ⟨s.fn, s.block, s.pc, s.env, s.base, s.memBase, items.map Item.storage⟩
    let t₀ : State :=
      { s with used := ids ++ s.used, fn := g, block := g.body.entry, pc := 0, env := [], base := s.next,
               memBase := s.mem.length, stack := F₀ :: s.stack }
    have empty : Rel (fun _ => none) ⟨[], [], []⟩ t₀ :=
      rel_empty t₀ rfl rfl (Nat.le_refl _) rel.usedLt rel.nodup
    obtain ⟨ρg, relg, _, viewsg⟩ := entry_ok off 0 _ _ t₀ empty rfl (fun _ _ e => by cases e) nd
    have relg : Rel ρg (entryFacts g.body) (hand t₀ items) := by simpa [AState.push, entryFacts] using relg
    have types := relg.types htys
    refine ⟨hand t₀ items, ?_, ?_⟩
    · simp only [enterCall, hg, run, bind, Except.bind]
      simp only [t₀, F₀] at types ⊢
      simp [hb, types]
    · obtain ⟨Ag, relA, goesg⟩ := arrive (o := (g.body.entry, entryFacts g.body)) valid goodF hb relg
      rw [hand_frame items t₀] at relA ⊢
      refine ⟨ρg, Ag, relA, goesg, fun i size perm init st e e' => ?_, ?_⟩
      · have := viewsg i size perm init st e e'
        rwa [Nat.zero_add] at this
      refine ⟨ρ, A₂, taken, fs, ids ++ s.used, hgive, goes, rel.congr rfl rfl rfl rfl,
        fun id => ⟨fun m => ⟨m, rel.usedLt id m⟩, fun m => m.1⟩, h.bound, h.memLe, off.lent, views,
        up.mono s.stack _ _ _ (Kept.refl _ _) (fun id l => ?_)⟩
      refine ⟨fun m => ?_, List.mem_append_right _⟩
      rcases List.mem_append.mp m with m | m
      · exact absurd (own id m) (Nat.not_le.mpr l)
      · exact m

theorem back_ok {M top ρ A s vals fs F rest} (h : Rel ρ A s)
    (hr : returnsAs s.fn.body.inputs A s.fn.outputs vals = true)
    (ha : checkArgs A vals .linearContinuation = .ok fs) (views : Views ρ s.fn.body.inputs F.lent)
    (up : Waiting M top s.mem s.used (F :: rest) s.fn s.base s.memBase) :
    ∃ s', back F rest vals s = .ok s' ∧ Inv M top (.run s') := by
  obtain ⟨ρc, Ac, taken, fsc, used₀, hg, goes, crel, iff, _, _, lent, cviews, upper⟩ := up
  obtain ⟨items, col, give⟩ := collect_ok h rfl views lent _ vals fsc hr hg
  obtain ⟨ids, run, nd, own, all⟩ := ret_ok h ha
  have low : F.base ≤ s.base := crel.baseLe
  have absorbed := crel.absorb (ids ++ s.used) s.next h.baseLe
    (fun id l => by
      have l : id < s.base := l
      refine ⟨fun m => (iff id).mpr ⟨?_, l⟩, fun m => List.mem_append_right _ ((iff id).mp m).1⟩
      rcases List.mem_append.mp m with m | m
      · exact absurd (own id m).1 (Nat.not_le.mpr l)
      · exact m)
    all
    (fun id m => by
      rcases List.mem_append.mp m with m | m
      · exact (own id m).2
      · exact h.usedLt id m)
    nd
  let t : State := { s with used := ids ++ s.used, fn := F.fn, block := F.block, pc := F.pc + 1, env := F.env,
                            base := F.base, memBase := F.memBase, stack := rest }
  have rel := give Ac t rfl (absorbed.congr rfl rfl rfl rfl)
  refine ⟨hand t items, by simp only [back, col, run, bind, Except.bind, t], ?_⟩
  rw [hand_frame items t] at rel ⊢
  refine ⟨ρc, _, rel, goes, cviews, upper.mono rest _ _ _ (Kept.refl _ _) (fun id l => ?_)⟩
  refine ⟨fun m => ?_, List.mem_append_right _⟩
  rcases List.mem_append.mp m with m | m
  · exact absurd (own id m).1 (Nat.not_le.mpr (Nat.lt_of_lt_of_le l low))
  · exact m

theorem term_step {M top ρ A s t outs F} (valid : Valid M s.fn.body (declared top s.stack s.fn) F) (h : Rel ρ A s)
    (hc : checkTerm s.fn.body (declared top s.stack s.fn) A t = .ok outs) (good_ : ∀ o ∈ outs, Good F o)
    (views : Views ρ s.fn.body.inputs (lentTo s.stack))
    (up : Waiting M top s.mem s.used s.stack s.fn s.base s.memBase) : Inv M top (execTerm t s) := by
  have edge : ∀ e drop o, checkEdge s.fn.body A e drop = .ok o → Good F o →
      ∃ s', jump s.fn.body e s = .ok s' ∧ Inv M top (.run s') := by
    intro e drop o hc good_
    obtain ⟨vals, b, j, hb, r⟩ := jump_ok h hc
    obtain ⟨A', rel, goes⟩ := arrive valid good_ hb r
    exact ⟨_, j, ρ, A', rel, goes, views, up⟩
  cases t with
  | br e =>
    obtain ⟨o, ho, hc⟩ := bind_ok hc
    cases hc
    obtain ⟨s', j, inv⟩ := edge _ _ _ ho (good_ o (by simp))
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
    · obtain ⟨s', j, inv⟩ := edge _ _ _ h₂ (good_ o₂ (by simp))
      simpa [execTerm, Config.ofFault, hx, z, j, bind, Except.bind] using inv
    · obtain ⟨s', j, inv⟩ := edge _ _ _ h₁ (good_ o₁ (by simp))
      simpa [execTerm, Config.ofFault, hx, z, j, bind, Except.bind] using inv
  | ret vals =>
    obtain ⟨_, _, hc⟩ := bind_ok hc
    obtain ⟨_, _, hc⟩ := bind_ok hc
    obtain ⟨_, hr, hc⟩ := bind_ok hc
    obtain ⟨fs, ha, _⟩ := bind_ok hc
    have hr := req_ok hr
    cases st : s.stack with
    | nil =>
      rw [st] at up
      obtain ⟨ids, run, nd, own, all⟩ := ret_ok h ha
      have base : s.base = 0 := up
      have done : Settled { s with used := ids ++ s.used } := by
        refine ⟨nd, fun id => ⟨fun m => ?_, fun m => all id (by omega) m⟩⟩
        rcases List.mem_append.mp m with m | m
        · exact (own id m).2
        · exact h.usedLt id m
      simpa [execTerm, st, Config.ofFault, run, Inv] using done
    | cons F₀ rest =>
      rw [st] at up views hr
      obtain ⟨s', run, inv⟩ := back_ok h (by simpa [declared] using hr) ha views up
      simpa [execTerm, st, Config.ofFault, run] using inv
  | trap => trivial

theorem step_ok {M top c} (good_ : good M = true) (h : Inv M top c) (w : Nat) : Inv M top (step M c w) := by
  cases c with
  | done s => exact h
  | trapped => exact h
  | ub w => exact h
  | run s =>
    obtain ⟨ρ, A, rel, ⟨F, b, outs, valid, hb, hf, hgood⟩, views, up⟩ := h
    simp only [step, hb]
    cases hn : b.nodes[s.pc]? with
    | none =>
      rw [List.drop_eq_nil_of_le (List.getElem?_eq_none_iff.mp hn)] at hf
      exact term_step valid rel hf hgood views up
    | some n =>
      obtain ⟨lt, get⟩ := List.getElem?_eq_some_iff.mp hn
      rw [List.drop_eq_getElem_cons lt, get] at hf
      obtain ⟨A', ht, hf'⟩ := bind_ok hf
      by_cases isCall : ∃ f args, n = .call f args
      · obtain ⟨f, args, rfl⟩ := isCall
        obtain ⟨s', e, inv⟩ := call_step (top := top) good_ rel ht ⟨F, b, outs, valid, hb, hf', hgood⟩ views up
        simpa [e, Config.ofFault] using inv
      · have notCall : ∀ f args, n ≠ .call f args := fun f args q => isCall ⟨f, args, q⟩
        have key : Inv M top (.ofFault .run (exec n s w)) := by
          rcases exec_ok rel ht w notCall with trap | ⟨s', e, ⟨ρ', rel', sites⟩, hbl, hpc, steps⟩
          · simp [trap, Config.ofFault, Inv]
          · simp only [e, Config.ofFault]
            refine ⟨ρ', A', rel', ?_, ?_, ?_⟩
            · rw [steps.fn, steps.stack, hbl, hpc]
              exact ⟨F, b, outs, valid, hb, hf', hgood⟩
            · rw [steps.fn, steps.stack]
              exact fun i size perm init st a a' => (sites _ rfl).trans (views i size perm init st a a')
            · rw [steps.stack, steps.fn, steps.base, steps.memBase]
              refine up.mono s.stack _ _ _ steps.mem (fun id l => ⟨fun m => ?_, steps.old id⟩)
              exact (steps.new id m).resolve_right (Nat.not_le.mpr l)
        cases n <;> first | exact key | exact absurd rfl (notCall _ _)

theorem run_ok {M top} (good_ : good M = true) (n : Nat) {c} (h : Inv M top c) (ch : Nat → Nat) :
    Inv M top (run M n c ch) := by
  induction n generalizing c with
  | zero => exact h
  | succ n ih => exact ih (step_ok good_ h (ch n))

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
      (initFrom s xs as).block = s.block ∧ (initFrom s xs as).pc = s.pc ∧ (initFrom s xs as).fn = s.fn ∧
      (initFrom s xs as).stack = s.stack ∧ (initFrom s xs as).base = s.base := by
  induction xs generalizing as ρ A s i with
  | nil =>
    cases as with
    | nil => exact ⟨ρ, by simpa [factsFrom, AState.push, initFrom] using h, rfl, rfl, rfl, rfl, rfl⟩
    | cons => exact m.elim
  | cons x xs ih =>
    cases as with
    | nil => exact m.elim
    | cons a as =>
      obtain ⟨ρ1, b1, h1⟩ := init_input h below m.1
      obtain ⟨ρ2, h2, hb, hp, hf, hs, hbase⟩ := ih as m.2 h1 b1
      have same : (initInput s x a).block = s.block ∧ (initInput s x a).pc = s.pc ∧ (initInput s x a).fn = s.fn ∧
          (initInput s x a).stack = s.stack ∧ (initInput s x a).base = s.base := by
        cases x <;> cases a <;> exact ⟨rfl, rfl, rfl, rfl, rfl⟩
      refine ⟨ρ2, ?_, hb.trans same.1, hp.trans same.2.1, hf.trans same.2.2.1, hs.trans same.2.2.2.1,
        hbase.trans same.2.2.2.2⟩
      simpa [factsFrom, AState.push, initFrom, List.append_assoc] using h2

/-! ## The theorems

`M` is the module, `p` the function started, `d` what it declares it returns, if anything. `check p` is the case of a
function that calls nothing: `M = #[]`, `d = none`. -/

theorem invariant {M p d} (good_ : good M = true) (h : checks M d p = true) {args} (m : Matches p.inputs args) (n : Nat)
    (ch : Nat → Nat) : Inv M d (run M n (init p args) ch) := by
  obtain ⟨F, b, hb, _, goodF, valid⟩ := checks_ok h
  let s₀ : State := ⟨p.entry, 0, [], [], 0, [], ⟨p, []⟩, 0, 0, []⟩
  have empty : Rel (fun _ => none) ⟨[], [], []⟩ s₀ :=
    rel_empty s₀ rfl rfl (Nat.le_refl _) (fun _ m => by simp [s₀] at m) List.nodup_nil
  obtain ⟨ρ, rel, hbl, hpc, hfn, hst, hbase⟩ :=
    init_from p.inputs args m empty (i := 0) (fun _ _ e => by cases e)
  have rel : Rel ρ (entryFacts p) (initFrom s₀ p.inputs args) := by simpa [AState.push, entryFacts] using rel
  obtain ⟨A, relA, goes⟩ := arrive (o := (p.entry, entryFacts p)) valid goodF hb rel
  refine run_ok good_ n (c := init p args) ?_ ch
  refine ⟨ρ, A, relA, ?_, ?_, ?_⟩
  · rw [hfn, hst, hbl, hpc]; exact goes
  · rw [hst]; exact fun _ _ _ _ _ _ e => by simp [lentTo, s₀] at e
  · rw [hst]; exact hbase

/-- No run of an accepted program, on arguments that match its inputs, reaches undefined behavior. -/
theorem sound {M p d} (good_ : good M = true) (h : checks M d p = true) {args} (m : Matches p.inputs args) (n : Nat)
    (ch : Nat → Nat) (why : Bad) : run M n (init p args) ch ≠ .ub why := by
  intro e
  have inv := invariant good_ h m n ch
  rw [e] at inv
  exact inv

/-- G1: no access outside the pointer's view or its storage. -/
theorem no_out_of_bounds {M p d} (good_ : good M = true) (h : checks M d p = true) {args} (m : Matches p.inputs args)
    (n : Nat) (ch : Nat → Nat) : run M n (init p args) ch ≠ .ub .bounds := sound good_ h m n ch _

/-- G2: no read without read permission, no write without write permission. -/
theorem no_permission_violation {M p d} (good_ : good M = true) (h : checks M d p = true) {args}
    (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) : run M n (init p args) ch ≠ .ub .permission :=
  sound good_ h m n ch _

/-- G3: no use of storage after its lifetime, no second end, and no end of a caller's storage. -/
theorem no_use_after_lifetime {M p d} (good_ : good M = true) (h : checks M d p = true) {args}
    (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) : run M n (init p args) ch ≠ .ub .lifetime :=
  sound good_ h m n ch _

/-- G4: no read of a byte that was never written. -/
theorem no_uninitialized_read {M p d} (good_ : good M = true) (h : checks M d p = true) {args}
    (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) : run M n (init p args) ch ≠ .ub .uninit :=
  sound good_ h m n ch _

/-- G6: no linear token used twice or taken from a caller, and none left over at a return. -/
theorem no_linear_violation {M p d} (good_ : good M = true) (h : checks M d p = true) {args}
    (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) : run M n (init p args) ch ≠ .ub .linear :=
  sound good_ h m n ch _

/-- G6, positively: when an accepted program returns, the linear values consumed by all its calls are exactly the ones
created, each once. -/
theorem tokens_consumed_exactly_once {M p d} (good_ : good M = true) (h : checks M d p = true) {args}
    (m : Matches p.inputs args) (n : Nat) (ch : Nat → Nat) {s : State} (e : run M n (init p args) ch = .done s) :
    s.used.Nodup ∧ ∀ id, id ∈ s.used ↔ id < s.next := by
  have inv := invariant good_ h m n ch
  rw [e] at inv
  exact inv

end Xax
