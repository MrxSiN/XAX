import XaxModel.Rel

/-! Straight-line code: one operation the checker accepts either traps or steps to a state related to the facts the
checker computed. No operation it accepts reaches `ub`. -/

namespace Xax

theorem bind_ok {ε α β} {x : Except ε α} {f : α → Except ε β} {b : β} (h : x >>= f = .ok b) :
    ∃ a, x = .ok a ∧ f a = .ok b := by
  cases x with
  | error e => simp [bind, Except.bind] at h
  | ok a => exact ⟨a, rfl, h⟩

theorem req_ok {c : Bool} {r : Rule} {u} (h : req c r = .ok u) : c = true := by
  unfold req at h
  split at h
  · assumption
  · cases h

/-! ## What the checker's helpers establish -/

theorem get_ok {A : AState} {i f} (h : A.get i = .ok f) : A.env[i]? = some f := by
  unfold AState.get at h
  split at h
  · cases h; assumption
  · cases h

theorem aPtr_ok {A p f} (h : aPtr A p = .ok f) : A.env[p]? = some (.ptr (some f)) ∧ f.site ∉ A.ended := by
  obtain ⟨g, hg, h⟩ := bind_ok h
  split at h
  · rename_i f'
    obtain ⟨u, hu, h⟩ := bind_ok h
    cases h
    exact ⟨get_ok hg, by simpa using req_ok hu⟩
  · cases h
  · cases h

theorem aInt_ok {A i u} (h : aInt A i = .ok u) : A.env[i]? = some .int := by
  obtain ⟨g, hg, h⟩ := bind_ok h
  split at h
  · exact get_ok hg
  · cases h

theorem aTok_ok {A t x r} (h : aTok A t x = .ok r) :
    A.env[t]? = some (.tok (some (x, r.1))) ∧ r.2 = { A with env := A.env.set t .spent } := by
  obtain ⟨g, hg, h⟩ := bind_ok h
  split at h
  · obtain ⟨u, hu, h⟩ := bind_ok h
    cases h
    have e := req_ok hu
    simp at e
    subst e
    exact ⟨get_ok hg, rfl⟩
  · cases h
  · cases h
  · cases h

/-! ## The same values at run time -/

theorem Rel.getInt {ρ A s} (h : Rel ρ A s) {i} (hf : A.env[i]? = some .int) : ∃ n, Xax.getInt s i = .ok n := by
  obtain ⟨v, hv, r⟩ := h.get hf
  cases v <;> first | exact r.elim | skip
  exact ⟨_, by simp [Xax.getInt, hv]; rfl⟩

/-- A checked pointer fact at run time: the pointer, its live storage, and the view inside it. -/
theorem Rel.ptr {ρ A s} (h : Rel ρ A s) {p f} (hp : aPtr A p = .ok f) :
    ∃ st c, getPtr s p = .ok (st, f.off, f.ext, f.perm) ∧ cellFor s st = .ok c ∧ ρ f.site = some st ∧
      s.mem[st]? = some c ∧ f.off + f.ext = c.bytes.length := by
  obtain ⟨hf, live⟩ := aPtr_ok hp
  obtain ⟨v, hv, r⟩ := h.get hf
  cases v <;> first | exact r.elim | skip
  obtain ⟨a, rfl, rfl, rfl, c, e, hb, hl⟩ := r
  exact ⟨_, c, by simp [getPtr, hv], by simp [cellFor, e, hl live], a, e, hb⟩

/-- Taking the token: it has not been used, and the bytes its fact lists are written. -/
theorem Rel.token {ρ A s} (h : Rel ρ A s) {t x r st c} (ht : aTok A t x = .ok r) (hx : ρ x = some st)
    (hc : s.mem[st]? = some c) :
    ∃ id, s.base ≤ id ∧ getTok s t = .ok id ∧ Xax.consume s id = .ok { s with used := id :: s.used } ∧
      Rel ρ r.2 { s with used := id :: s.used } ∧ (∀ i ∈ r.1, (readByte c i).isSome = true) ∧
      (x.full = true → ∀ i < c.bytes.length, (readByte c i).isSome = true) := by
  obtain ⟨hf, hr⟩ := aTok_ok ht
  obtain ⟨v, hv, rel⟩ := h.get hf
  cases v <;> first | exact rel.elim | skip
  rename_i id st'
  obtain ⟨_, a, c', e, hb⟩ := rel
  rw [hx] at a; cases a
  rw [hc] at e; cases e
  obtain ⟨k, rel'⟩ := h.consume hf (by simp) hv rfl
  exact ⟨id, h.floor t _ _ id hf (by simp) hv rfl, by simp [getTok, hv], k, hr ▸ rel', hb⟩

theorem readBytes_ok {c : Cell} {a size : Nat} (hb : a + size ≤ c.bytes.length)
    (hi : ∀ k < size, (readByte c (a + k)).isSome = true) : ∃ v, readBytes c a size = .ok v := by
  have : (List.range size).all (fun k => (readByte c (a + k)).isSome) = true := by
    simpa [List.all_eq_true] using hi
  exact ⟨(List.range size).foldr (fun k acc => (readByte c (a + k)).getD 0 + 256 * acc) 0,
    by simp [readBytes, hb, this]⟩

theorem covered_read {c : Cell} {bytes : List Nat} {start len a size : Nat}
    (hc : covered bytes start len = true) (hb : ∀ i ∈ bytes, (readByte c i).isSome = true)
    (ha : start ≤ a) (hs : a + size ≤ start + len) : ∀ k < size, (readByte c (a + k)).isSome = true := by
  intro k hk
  simp only [covered, List.all_eq_true, List.mem_range, List.contains_iff_mem] at hc
  have := hc (a + k - start) (by omega)
  rw [show start + (a + k - start) = a + k by omega] at this
  exact hb _ this

/-- The bytes an accepted read touches are written: listed by the token, or in a view that is initialized as a whole. -/
theorem range_read {c : Cell} {x : Site} {bytes : List Nat} {start len a size : Nat}
    (hc : (x.full || covered bytes start len) = true)
    (hb : (∀ i ∈ bytes, (readByte c i).isSome = true) ∧
      (x.full = true → ∀ i < c.bytes.length, (readByte c i).isSome = true))
    (ha : start ≤ a) (hs : a + size ≤ start + len) (hl : start + len ≤ c.bytes.length) :
    ∀ k < size, (readByte c (a + k)).isSome = true := by
  rcases Bool.or_eq_true_iff.mp hc with full | cov
  · exact fun k hk => hb.2 full _ (by omega)
  · exact covered_read cov hb.1 ha hs

/-- Push a new memory token. -/
theorem Rel.pushTok {ρ A s} (h : Rel ρ A s) {x st c bytes} (hx : ρ x = some st) (hc : s.mem[st]? = some c)
    (hb : (∀ i ∈ bytes, (readByte c i).isSome = true) ∧
      (x.full = true → ∀ i < c.bytes.length, (readByte c i).isSome = true)) {s' : State} (he : s'.env = s.env ++ [.tok s.next st])
    (hm : s'.mem = s.mem) (hn : s'.next = s.next + 1) (hu : s'.used = s.used) (hbase : s'.base = s.base := by rfl)
    (hk : s'.memBase = s.memBase := by rfl) : Rel ρ (A.push [.tok (some (x, bytes))]) s' := by
  have fresh : Unspent { s with next := s.next + 1 } s.next :=
    ⟨fun m => Nat.lt_irrefl _ (h.usedLt _ m), Nat.lt_succ_self _⟩
  exact (h.pushLin (f := .tok (some (x, bytes))) (v := .tok s.next st) ⟨fresh, hx, c, hc, hb⟩ rfl
    (by simp)).congr he hm hn hu hbase hk

theorem Rel.pushInt {ρ A s} (h : Rel ρ A s) (n : Nat) : Rel ρ (A.push [.int]) { s with env := s.env ++ [.int n] } :=
  h.push (v := .int n) trivial rfl

theorem push_push (A : AState) (a b : Fact) : (A.push [a]).push [b] = A.push [a, b] := by
  simp [AState.push]

theorem forM_each {ε α} {f : α → Except ε Unit} {l : List α} {u} (h : l.forM f = .ok u) : ∀ a ∈ l, f a = .ok () := by
  induction l with
  | nil => simp
  | cons x xs ih =>
    rw [List.forM_eq_forM, List.forM_cons] at h
    obtain ⟨_, hx, h⟩ := bind_ok h
    intro a ha
    rcases List.mem_cons.mp ha with rfl | ha
    · exact hx
    · exact ih h a ha

theorem getInts_ok {ρ A s} (h : Rel ρ A s) (args : List Nat) (all : ∀ a ∈ args, aInt A a = .ok ()) :
    ∃ vs, args.mapM (Xax.getInt s) = .ok vs := by
  induction args with
  | nil => exact ⟨[], rfl⟩
  | cons x xs ih =>
    obtain ⟨n, hn⟩ := h.getInt (aInt_ok (all x (by simp)))
    obtain ⟨vs, hvs⟩ := ih (fun a ha => all a (by simp [ha]))
    exact ⟨n :: vs, by rw [List.mapM_cons, hn, hvs]; rfl⟩

/-! ## One operation -/

/-- What a function's own steps leave alone: its callers, their linear values and their storage. -/
structure Steps (s s' : State) : Prop where
  fn : s'.fn = s.fn
  stack : s'.stack = s.stack
  base : s'.base = s.base
  memBase : s'.memBase = s.memBase
  old : ∀ id ∈ s.used, id ∈ s'.used
  new : ∀ id ∈ s'.used, id ∈ s.used ∨ s.base ≤ id
  mem : Kept s.memBase s.mem s'.mem

/-- A step that consumes `ids`, all its own. -/
theorem Steps.of {s s' : State} (ids : List Nat) (hu : s'.used = ids ++ s.used) (own : ∀ id ∈ ids, s.base ≤ id)
    (hm : Kept s.memBase s.mem s'.mem) (fn : s'.fn = s.fn := by rfl) (stack : s'.stack = s.stack := by rfl)
    (base : s'.base = s.base := by rfl) (memBase : s'.memBase = s.memBase := by rfl) : Steps s s' where
  fn := fn
  stack := stack
  base := base
  memBase := memBase
  old := fun id m => hu ▸ List.mem_append_right _ m
  new := fun id m => by
    rcases List.mem_append.mp (hu ▸ m) with m | m
    · exact .inr (own id m)
    · exact .inl m
  mem := hm

/-- `s'` follows `s` in the same block and is described by `A'`. Only sites of allocations may name new storage. -/
def Next (ρ : SiteMap) (A' : AState) (s s' : State) : Prop :=
  (∃ ρ', Rel ρ' A' s' ∧ ∀ x, x.isNode = false → ρ' x = ρ x) ∧ s'.block = s.block ∧ s'.pc = s.pc + 1 ∧ Steps s s'

theorem exec_ok {M ρ A s bi k n A'} (h : Rel ρ A s) (ht : transfer M bi k n A = .ok A') (w : Nat)
    (notCall : ∀ f args, n ≠ .call f args) :
    exec n s w = .error .trap ∨ ∃ s', exec n s w = .ok s' ∧ Next ρ A' s s' := by
  have quiet : ∀ (s' : State), s'.used = s.used → s'.mem = s.mem → s'.fn = s.fn → s'.stack = s.stack →
      s'.base = s.base → s'.memBase = s.memBase → Steps s s' := fun s' hu hm a b c d =>
    Steps.of [] hu (by simp) (hm ▸ Kept.refl _ _) a b c d
  have same : ∀ x : Site, x.isNode = false → ρ x = ρ x := fun _ _ => rfl
  cases n with
  | call f args => exact absurd rfl (notCall f args)
  | const n =>
    cases ht
    exact .inr ⟨_, rfl, ⟨ρ, (h.pushInt n).congr rfl rfl rfl rfl, same⟩, rfl, rfl, quiet _ rfl rfl rfl rfl rfl rfl⟩
  | add a b =>
    obtain ⟨_, ha, ht⟩ := bind_ok ht
    obtain ⟨_, hb, ht⟩ := bind_ok ht
    cases ht
    obtain ⟨x, hx⟩ := h.getInt (aInt_ok ha)
    obtain ⟨y, hy⟩ := h.getInt (aInt_ok hb)
    exact .inr ⟨push s [.int (x + y)], by simp [exec, hx, hy, bind, Except.bind],
      ⟨ρ, (h.pushInt (x + y)).congr rfl rfl rfl rfl, same⟩, rfl, rfl,
      quiet _ rfl rfl rfl rfl rfl rfl⟩
  | prim args =>
    obtain ⟨_, hall, ht⟩ := bind_ok ht
    cases ht
    obtain ⟨vs, hvs⟩ := getInts_ok h args (forM_each hall)
    exact .inr ⟨push s [.int w], by simp [exec, hvs, bind, Except.bind],
      ⟨ρ, (h.pushInt w).congr rfl rfl rfl rfl, same⟩, rfl, rfl,
      quiet _ rfl rfl rfl rfl rfl rfl⟩
  | lt a b =>
    obtain ⟨_, ha, ht⟩ := bind_ok ht
    obtain ⟨_, hb, ht⟩ := bind_ok ht
    cases ht
    obtain ⟨x, hx⟩ := h.getInt (aInt_ok ha)
    obtain ⟨y, hy⟩ := h.getInt (aInt_ok hb)
    exact .inr ⟨push s [.int (if x < y then 1 else 0)], by simp [exec, hx, hy, bind, Except.bind],
      ⟨ρ, (h.pushInt (if x < y then 1 else 0)).congr rfl rfl rfl rfl, same⟩, rfl, rfl,
      quiet _ rfl rfl rfl rfl rfl rfl⟩
  | alloc size perm =>
    obtain ⟨_, _, ht⟩ := bind_ok ht
    cases ht
    refine .inr ⟨_, rfl, ?_, rfl, rfl, Steps.of [] rfl (by simp) (kept_snoc _ _ _)⟩
    let x := Site.node bi k
    let c : Cell := ⟨List.replicate size none, true⟩
    have h0 := h.kill x (x :: A.live)
    have free : SiteMap.set ρ x none x = none := by simp [SiteMap.set]
    have h1 := h0.grow x free c
    let ρ' := SiteMap.set (SiteMap.set ρ x none) x (some s.mem.length)
    have at_x : ρ' x = some s.mem.length := by simp [ρ', SiteMap.set]
    have cell : (s.mem ++ [c])[s.mem.length]? = some c := by simp
    have h2 := h1.push (f := .ptr (some ⟨x, 0, size, perm⟩)) (v := .ptr s.mem.length 0 size perm)
      ⟨at_x, rfl, rfl, rfl, c, cell, by simp [c], fun _ => rfl⟩ rfl
    have h3 := h2.pushLin (f := .own (some x)) (v := .own s.next (some s.mem.length))
      ⟨⟨fun m => Nat.lt_irrefl _ (h.usedLt _ m), Nat.lt_succ_self _⟩, at_x, c, cell, fun _ => rfl⟩ rfl (by simp)
    have h4 := h3.pushLin (f := .tok (some (x, []))) (v := .tok (s.next + 1) s.mem.length)
      ⟨⟨fun m => by have := h.usedLt _ m; omega, Nat.lt_succ_self _⟩, at_x, c, cell, by simp,
        fun q => by simp [x, Site.full] at q⟩ rfl (by simp)
    refine ⟨ρ', ?_, fun y node => ?_⟩
    · simp only [AState.push, List.append_assoc, List.cons_append, List.nil_append] at h4
      exact h4.congr (by simp [push]) rfl rfl rfl
    · have ne : y ≠ x := fun q => by rw [q] at node; cases node
      simp [ρ', SiteMap.set, ne]
  | offset p d =>
    obtain ⟨f, hp, ht⟩ := bind_ok ht
    obtain ⟨_, hd, ht⟩ := bind_ok ht
    cases ht
    have hd := req_ok hd
    simp at hd
    obtain ⟨st, c, g, _, a, e, hb⟩ := h.ptr hp
    refine .inr ⟨push s [.ptr st (f.off + d) (f.ext - d) f.perm], by simp [exec, g, bind, Except.bind], ⟨ρ, ?_, same⟩,
      rfl, rfl, quiet _ rfl rfl rfl rfl rfl rfl⟩
    have alive : f.site ∉ A.ended → c.live = true := by
      intro live
      obtain ⟨v, _, r⟩ := h.get (aPtr_ok hp).1
      cases v <;> first | exact r.elim | skip
      obtain ⟨a', _, _, _, c', e', _, hl⟩ := r
      rw [a] at a'; cases a'
      rw [e] at e'; cases e'
      exact hl live
    exact (h.push (f := .ptr (some ⟨f.site, f.off + d, f.ext - d, f.perm⟩))
      (v := .ptr st (f.off + d) (f.ext - d) f.perm)
      ⟨a, rfl, rfl, rfl, c, e, by omega, alive⟩ rfl).congr rfl rfl rfl rfl
  | cast p q =>
    obtain ⟨g, hg, ht⟩ := bind_ok ht
    split at ht
    · cases ht
      obtain ⟨v, hv, r⟩ := h.get (get_ok hg)
      cases v <;> first | exact r.elim | skip
      rename_i st off ext perm
      refine .inr ⟨push s [.ptr st off ext (perm.inter q)], by simp [exec, getPtr, hv, bind, Except.bind],
        ⟨ρ, ?_, same⟩, rfl, rfl, quiet _ rfl rfl rfl rfl rfl rfl⟩
      exact (h.push (f := .ptr none) (v := .ptr st off ext (perm.inter q)) trivial rfl).congr rfl rfl rfl rfl
    · obtain ⟨f, hp, ht⟩ := bind_ok ht
      obtain ⟨_, hq, ht⟩ := bind_ok ht
      cases ht
      have hq := req_ok hq
      simp at hq
      obtain ⟨hf, live⟩ := aPtr_ok hp
      obtain ⟨v, hv, r⟩ := h.get hf
      cases v <;> first | exact r.elim | skip
      rename_i st off ext perm
      obtain ⟨a, rfl, rfl, rfl, c, e, hb, hl⟩ := r
      refine .inr ⟨push s [.ptr st f.off f.ext (f.perm.inter q)], by simp [exec, getPtr, hv, bind, Except.bind],
        ⟨ρ, ?_, same⟩, rfl, rfl, quiet _ rfl rfl rfl rfl rfl rfl⟩
      exact (h.push (f := .ptr (some ⟨f.site, f.off, f.ext, q⟩)) (v := .ptr st f.off f.ext (f.perm.inter q))
        ⟨a, rfl, rfl, hq, c, e, hb, hl⟩ rfl).congr rfl rfl rfl rfl
  | load p t size =>
    obtain ⟨f, hp, ht⟩ := bind_ok ht
    obtain ⟨_, hs, ht⟩ := bind_ok ht
    obtain ⟨_, hr, ht⟩ := bind_ok ht
    obtain ⟨r, hk, ht⟩ := bind_ok ht
    obtain ⟨bytes, A1⟩ := r
    obtain ⟨_, hi, ht⟩ := bind_ok ht
    cases ht
    have hs := req_ok hs
    have hr := req_ok hr
    have hi := req_ok hi
    simp at hs
    obtain ⟨st, c, g, cf, a, e, hb⟩ := h.ptr hp
    obtain ⟨id, low, gt, cons, rel, init⟩ := h.token hk a e
    obtain ⟨v, rd⟩ := readBytes_ok (c := c) (a := f.off) (size := size) (by omega)
      (range_read (size := size) hi init (Nat.le_refl f.off) (Nat.le_refl _) (by omega))
    refine .inr ⟨pushTok { s with used := id :: s.used } [.int v] st,
      by simp [exec, g, cf, need, hr, hs, gt, cons, rd, bind, Except.bind], ⟨ρ, ?_, same⟩, rfl, rfl,
      Steps.of [id] rfl (by simpa using low) (Kept.refl _ _)⟩
    have h1 := rel.pushInt v
    have h2 := h1.pushTok (x := f.site) (bytes := bytes) a e init
      (s' := pushTok { s with used := id :: s.used } [.int v] st) (by simp [pushTok, push]) rfl rfl rfl
    rwa [push_push] at h2
  | store p v t size =>
    obtain ⟨f, hp, ht⟩ := bind_ok ht
    obtain ⟨_, hs, ht⟩ := bind_ok ht
    obtain ⟨_, hw, ht⟩ := bind_ok ht
    obtain ⟨_, hv, ht⟩ := bind_ok ht
    obtain ⟨r, hk, ht⟩ := bind_ok ht
    obtain ⟨bytes, A1⟩ := r
    cases ht
    have hs := req_ok hs
    have hw := req_ok hw
    simp at hs
    obtain ⟨st, c, g, cf, a, e, hb⟩ := h.ptr hp
    obtain ⟨x, gx⟩ := h.getInt (aInt_ok hv)
    obtain ⟨id, low, gt, cons, rel, init⟩ := h.token hk a e
    have fits : f.off + size ≤ c.bytes.length := by omega
    let c' := writtenCell c f.off size x
    let s1 : State := { s with used := id :: s.used, mem := s.mem.set st c' }
    refine .inr ⟨pushTok s1 [] st,
      by simp [exec, g, cf, need, hw, hs, gx, gt, cons, writeBytes, fits, bind, Except.bind, s1, c'], ⟨ρ, ?_, same⟩,
      rfl, rfl, Steps.of [id] rfl (by simpa using low) (kept_write e _ f.off size x)⟩
    have rel' := rel.memory (kept_write (m := s.mem) e s.mem.length f.off size x) rel.bound
    have e' : (s.mem.set st c')[st]? = some c' := List.getElem?_set_self (lt_of_get e)
    refine rel'.pushTok (s' := pushTok s1 [] st) a e' ⟨?_, fun q i hi =>
      readByte_written_old _ _ _ _ _ (init.2 q i (by simpa [c', writtenCell] using hi))⟩
      (by simp [pushTok, push, s1]) rfl rfl rfl
    intro i hi
    split at hi
    · exact readByte_written_old _ _ _ _ _ (init.1 i hi)
    rcases List.mem_append.mp hi with hi | hi
    · exact readByte_written_old _ _ _ _ _ (init.1 i hi)
    · simp only [List.mem_map, List.mem_range] at hi
      obtain ⟨j, hj, rfl⟩ := hi
      exact readByte_written_new _ _ _ _ _ (by omega) fits
  | loadAt p i t size =>
    obtain ⟨f, hp, ht⟩ := bind_ok ht
    obtain ⟨_, hr, ht⟩ := bind_ok ht
    obtain ⟨_, hi, ht⟩ := bind_ok ht
    obtain ⟨r, hk, ht⟩ := bind_ok ht
    obtain ⟨bytes, A1⟩ := r
    obtain ⟨_, hc, ht⟩ := bind_ok ht
    cases ht
    have hr := req_ok hr
    have hc := req_ok hc
    obtain ⟨st, c, g, cf, a, e, hb⟩ := h.ptr hp
    obtain ⟨o, go⟩ := h.getInt (aInt_ok hi)
    by_cases fits : o + size ≤ f.ext
    · obtain ⟨id, low, gt, cons, rel, init⟩ := h.token hk a e
      obtain ⟨v, rd⟩ := readBytes_ok (c := c) (a := f.off + o) (size := size) (by omega)
        (range_read (size := size) hc init (Nat.le_add_right _ _) (by omega) (Nat.le_of_eq hb))
      refine .inr ⟨pushTok { s with used := id :: s.used } [.int v] st,
        by simp [exec, g, cf, need, hr, go, fits, gt, cons, rd, bind, Except.bind], ⟨ρ, ?_, same⟩, rfl, rfl,
        Steps.of [id] rfl (by simpa using low) (Kept.refl _ _)⟩
      have h1 := rel.pushInt v
      have h2 := h1.pushTok (x := f.site) (bytes := bytes) a e init
        (s' := pushTok { s with used := id :: s.used } [.int v] st) (by simp [pushTok, push]) rfl rfl rfl
      rwa [push_push] at h2
    · exact .inl (by simp [exec, g, cf, need, hr, go, fits, bind, Except.bind])
  | storeAt p i v t size =>
    obtain ⟨f, hp, ht⟩ := bind_ok ht
    obtain ⟨_, hw, ht⟩ := bind_ok ht
    obtain ⟨_, hi, ht⟩ := bind_ok ht
    obtain ⟨_, hv, ht⟩ := bind_ok ht
    obtain ⟨r, hk, ht⟩ := bind_ok ht
    obtain ⟨bytes, A1⟩ := r
    cases ht
    have hw := req_ok hw
    obtain ⟨st, c, g, cf, a, e, hb⟩ := h.ptr hp
    obtain ⟨o, go⟩ := h.getInt (aInt_ok hi)
    obtain ⟨x, gx⟩ := h.getInt (aInt_ok hv)
    by_cases fits : o + size ≤ f.ext
    · obtain ⟨id, low, gt, cons, rel, init⟩ := h.token hk a e
      have inside : f.off + o + size ≤ c.bytes.length := by omega
      let c' := writtenCell c (f.off + o) size x
      let s1 : State := { s with used := id :: s.used, mem := s.mem.set st c' }
      refine .inr ⟨pushTok s1 [] st,
        by simp [exec, g, cf, need, hw, go, gx, fits, gt, cons, writeBytes, inside, bind, Except.bind, s1, c'],
        ⟨ρ, ?_, same⟩, rfl, rfl, Steps.of [id] rfl (by simpa using low) (kept_write e _ (f.off + o) size x)⟩
      have rel' := rel.memory (kept_write (m := s.mem) e s.mem.length (f.off + o) size x) rel.bound
      have e' : (s.mem.set st c')[st]? = some c' := List.getElem?_set_self (lt_of_get e)
      exact rel'.pushTok (s' := pushTok s1 [] st) a e'
        ⟨fun i hi => readByte_written_old _ _ _ _ _ (init.1 i hi), fun q i hi =>
          readByte_written_old _ _ _ _ _ (init.2 q i (by simpa [c', writtenCell] using hi))⟩
        (by simp [pushTok, push, s1]) rfl rfl rfl
    · exact .inl (by simp [exec, g, cf, need, hw, go, gx, fits, bind, Except.bind])
  | endLife o t =>
    obtain ⟨g, hg, ht⟩ := bind_ok ht
    -- the owner's fact names the site
    have owner : ∃ x, g = .own (some x) := by
      split at ht
      · exact ⟨_, rfl⟩
      all_goals cases ht
    obtain ⟨x, rfl⟩ := owner
    dsimp only at ht
    obtain ⟨y, hy, ht⟩ := bind_ok ht
    cases hy
    obtain ⟨_, hn, ht⟩ := bind_ok ht
    obtain ⟨_, hl, ht⟩ := bind_ok ht
    obtain ⟨r, hk, ht⟩ := bind_ok ht
    obtain ⟨bytes, A1⟩ := r
    cases ht
    have node := req_ok hn
    have live := req_ok hl
    simp at live
    have ho := get_ok hg
    obtain ⟨v, hv, rel⟩ := h.get ho
    cases v <;> first | exact rel.elim | skip
    rename_i oid ost
    cases ost with
    | none => exact rel.elim
    | some st =>
      obtain ⟨_, a, c, e, hlive⟩ := rel
      have cf : cellFor s st = .ok c := by simp [cellFor, e, hlive live]
      obtain ⟨hf, hr⟩ := aTok_ok hk
      simp only at hf hr
      subst hr
      have ne : o ≠ t := by
        intro q; subst q
        rw [ho] at hf; cases hf
      -- consume the owner, then the token
      obtain ⟨k1, h1⟩ := h.consume ho (by simp) hv rfl
      obtain ⟨w, hw, wrel⟩ := h.get hf
      cases w <;> first | exact wrel.elim | skip
      rename_i tid tst
      have hf1 : (A.env.set o .spent)[t]? = some (.tok (some (x, bytes))) := by
        rw [List.getElem?_set_ne ne]; exact hf
      obtain ⟨k2, h2⟩ := h1.consume (v := .tok tid tst) hf1 (by simp) hw rfl
      have low1 : s.base ≤ oid := h.floor o _ _ oid ho (by simp) hv rfl
      have low2 : s.base ≤ tid := h.floor t _ _ tid hf (by simp) hw rfl
      have mine : s.memBase ≤ st := h.mine x st a node
      let s2 : State := { s with used := tid :: oid :: s.used }
      refine .inr ⟨push { s2 with mem := s.mem.set st { c with live := false } } [],
        by simp [exec, getOwn, getTok, hv, hw, cf, need, mine, k1, k2, bind, Except.bind, s2], ⟨ρ, ?_, same⟩, rfl, rfl,
        Steps.of [tid, oid] rfl (by simp [low1, low2]) (kept_set _ _ mine)⟩
      have h3 := h2.endLife (x := x) (st := st) (c := c) a e
      rw [List.set_comm _ _ ne] at h3
      exact h3.congr (by simp [push, s2]) rfl rfl rfl

end Xax
