import XaxModel.Semantics
import XaxModel.Check

/-! The relation between what the checker knows at a program point and the run-time state there, and the ways it is
preserved: append a value, consume a linear value, change memory, allocate, end a lifetime, weaken facts at a join,
take back control from a callee. It describes one function's values: those of its callers are not in `env`, and their
identities and storage are below `base` and `memBase`. -/

namespace Xax

/-- Which storage object each site currently names. -/
abbrev SiteMap := Site → Option Nat

def SiteMap.set (ρ : SiteMap) (x : Site) (v : Option Nat) : SiteMap := fun y => if y = x then v else ρ y

def Unspent (s : State) (id : Nat) : Prop := id ∉ s.used ∧ id < s.next

/-- A fact is true of a value. -/
def VRel (ρ : SiteMap) (ended : List Site) (s : State) : Fact → Val → Prop
  | .int, .int _ => True
  | .ptr none, .ptr .. => True
  | .ptr (some f), .ptr st off ext perm =>
      ρ f.site = some st ∧ off = f.off ∧ ext = f.ext ∧ perm = f.perm ∧
      ∃ c, s.mem[st]? = some c ∧ off + ext = c.bytes.length ∧ (f.site ∉ ended → c.live = true)
  | .own none, .own id _ => Unspent s id
  | .own (some x), .own id (some st) =>
      Unspent s id ∧ ρ x = some st ∧ ∃ c, s.mem[st]? = some c ∧ (x ∉ ended → c.live = true)
  | .tok none, .tok id _ => Unspent s id
  | .tok (some (x, bytes)), .tok id st =>
      Unspent s id ∧ ρ x = some st ∧ ∃ c, s.mem[st]? = some c ∧ (∀ i ∈ bytes, (readByte c i).isSome = true) ∧
        (x.full = true → ∀ i < c.bytes.length, (readByte c i).isSome = true)
  | .spent, v => ∃ id, v.linId = some id ∧ id ∈ s.used
  | _, _ => False

structure Rel (ρ : SiteMap) (A : AState) (s : State) : Prop where
  inj : ∀ x y n, ρ x = some n → ρ y = some n → x = y
  bound : ∀ x n, ρ x = some n → n < s.mem.length
  len : A.env.length = s.env.length
  vals : ∀ (i : Nat) f v, A.env[i]? = some f → s.env[i]? = some v → VRel ρ A.ended s f v
  /-- no linear value is held twice -/
  distinct : ∀ (i j : Nat) f g v w id, A.env[i]? = some f → A.env[j]? = some g → f ≠ .spent → g ≠ .spent →
    s.env[i]? = some v → s.env[j]? = some w → v.linId = some id → w.linId = some id → i = j
  baseLe : s.base ≤ s.next
  /-- the linear values held are this call's own -/
  floor : ∀ (i : Nat) f v id, A.env[i]? = some f → f ≠ .spent → s.env[i]? = some v → v.linId = some id → s.base ≤ id
  /-- every linear value created by this call is consumed or still held: none is lost -/
  cover : ∀ id, s.base ≤ id → id < s.next → id ∈ s.used ∨
    ∃ (i : Nat) (f : Fact) (v : Val), A.env[i]? = some f ∧ f ≠ .spent ∧ s.env[i]? = some v ∧ v.linId = some id
  usedLt : ∀ id ∈ s.used, id < s.next
  nodup : s.used.Nodup
  memLe : s.memBase ≤ s.mem.length
  /-- storage this function allocated is not a caller's -/
  mine : ∀ x n, ρ x = some n → x.isNode = true → s.memBase ≤ n

/-! ## Small lemmas -/

theorem snoc_cases {α} {l : List α} {a x : α} {i : Nat} (h : (l ++ [a])[i]? = some x) :
    (i < l.length ∧ l[i]? = some x) ∨ (i = l.length ∧ x = a) := by
  rw [List.getElem?_append] at h
  split at h
  · exact .inl ⟨by assumption, h⟩
  · rw [List.getElem?_singleton] at h
    split at h
    · exact .inr ⟨by omega, (Option.some.inj h).symm⟩
    · exact absurd h (by simp)

theorem lt_of_get {α} {l : List α} {i : Nat} {x : α} (h : l[i]? = some x) : i < l.length :=
  (List.getElem?_eq_some_iff.mp h).1

theorem get_old {α} {l : List α} {a x : α} {i : Nat} (h : l[i]? = some x) : (l ++ [a])[i]? = some x := by
  rw [List.getElem?_append_left (lt_of_get h)]; exact h

theorem Rel.get {ρ A s} (h : Rel ρ A s) {i : Nat} {f : Fact} (hf : A.env[i]? = some f) :
    ∃ v, s.env[i]? = some v ∧ VRel ρ A.ended s f v := by
  have hi : i < s.env.length := h.len ▸ lt_of_get hf
  exact ⟨s.env[i], List.getElem?_eq_getElem hi, h.vals i f _ hf (List.getElem?_eq_getElem hi)⟩

/-- A fact that was not consumed has the value's type, and a linear one an unconsumed identity. -/
theorem VRel.ty {ρ e s f v} (h : VRel ρ e s f v) (hf : f ≠ .spent) : f.ty = some v.ty := by
  unfold VRel at h
  split at h <;> first | rfl | exact absurd rfl hf | exact h.elim

theorem VRel.linear {ρ e s f v} (h : VRel ρ e s f v) (hf : f ≠ .spent) :
    if f.linear then ∃ id, v.linId = some id ∧ Unspent s id else v.linId = none := by
  unfold VRel at h
  split at h
  all_goals first
    | exact absurd rfl hf
    | exact h.elim
    | (simp [Fact.linear, Val.linId]; done)
    | (simp only [Fact.linear, ite_true, Val.linId]; first
        | exact ⟨_, rfl, h⟩
        | exact ⟨_, rfl, h.1⟩)

/-- Only memory, the creation counter and the consumed list matter to a fact. -/
theorem VRel.congr {ρ e s s' f v} (h : VRel ρ e s f v) (hm : s'.mem = s.mem) (hn : s'.next = s.next)
    (hu : s'.used = s.used) : VRel ρ e s' f v := by
  unfold VRel Unspent at *
  rw [hm, hn, hu]; exact h

theorem Rel.congr {ρ A s s'} (h : Rel ρ A s) (he : s'.env = s.env) (hm : s'.mem = s.mem) (hn : s'.next = s.next)
    (hu : s'.used = s.used) (hb : s'.base = s.base := by rfl) (hk : s'.memBase = s.memBase := by rfl) : Rel ρ A s' where
  inj := h.inj
  bound := by rw [hm]; exact h.bound
  len := by rw [he]; exact h.len
  vals := fun i f v hf hv => (h.vals i f v hf (he ▸ hv)).congr hm hn hu
  distinct := by rw [he]; exact h.distinct
  baseLe := by rw [hb, hn]; exact h.baseLe
  floor := by rw [he, hb]; exact h.floor
  cover := by rw [he, hn, hu, hb]; exact h.cover
  usedLt := by rw [hn, hu]; exact h.usedLt
  nodup := by rw [hu]; exact h.nodup
  memLe := by rw [hk, hm]; exact h.memLe
  mine := by rw [hk]; exact h.mine

/-- Creating another linear value keeps every fact. -/
theorem VRel.newer {ρ e s f v} (h : VRel ρ e s f v) : VRel ρ e { s with next := s.next + 1 } f v := by
  have up : ∀ id, Unspent s id → Unspent { s with next := s.next + 1 } id :=
    fun _ u => ⟨u.1, Nat.lt_succ_of_lt u.2⟩
  unfold VRel at h ⊢
  split at h
  all_goals first
    | exact h.elim
    | exact h
    | exact up _ h
    | exact ⟨up _ h.1, h.2⟩
    | trivial

/-- Consuming one linear value keeps every fact about the others. -/
theorem VRel.consumed {ρ e s f v} {id : Nat} (h : VRel ρ e s f v) (ne : v.linId ≠ some id) :
    VRel ρ e { s with used := id :: s.used } f v := by
  have up : ∀ j, j ≠ id → Unspent s j → Unspent { s with used := id :: s.used } j :=
    fun j n u => ⟨by simp [n, u.1], u.2⟩
  unfold VRel at h ⊢
  split at h
  all_goals first
    | exact h.elim
    | exact h
    | trivial
    | exact up _ (fun q => ne (by rw [q]; rfl)) h
    | exact ⟨up _ (fun q => ne (by rw [q]; rfl)) h.1, h.2⟩
    | (obtain ⟨j, e, m⟩ := h; exact ⟨j, e, List.mem_cons_of_mem _ m⟩)

/-! ## Append a value -/

theorem Rel.push {ρ A s} (h : Rel ρ A s) {f : Fact} {v : Val} (hv : VRel ρ A.ended s f v)
    (hl : v.linId = none) : Rel ρ (A.push [f]) { s with env := s.env ++ [v] } where
  inj := h.inj
  bound := h.bound
  len := by simp [AState.push, h.len]
  vals := by
    intro i g w hg hw
    rcases snoc_cases hg with ⟨hi, hg⟩ | ⟨hi, rfl⟩
    · have hw' : s.env[i]? = some w := by
        rcases snoc_cases hw with ⟨_, hw⟩ | ⟨hi', _⟩
        · exact hw
        · have := h.len; omega
      exact (h.vals i g w hg hw').congr rfl rfl rfl
    · rcases snoc_cases hw with ⟨hi', _⟩ | ⟨_, rfl⟩
      · have := h.len; omega
      · exact hv.congr rfl rfl rfl
  distinct := by
    intro i j f₁ f₂ v₁ v₂ id h₁ h₂ n₁ n₂ e₁ e₂ l₁ l₂
    have old : ∀ (k : Nat) (g : Fact) (w : Val), (A.push [f]).env[k]? = some g → (s.env ++ [v])[k]? = some w →
        w.linId = some id → A.env[k]? = some g ∧ s.env[k]? = some w := by
      intro k g w hg hw hl'
      rcases snoc_cases hw with ⟨hk, hw⟩ | ⟨_, rfl⟩
      · rcases snoc_cases hg with ⟨_, hg⟩ | ⟨hk', _⟩
        · exact ⟨hg, hw⟩
        · have := h.len; omega
      · rw [hl] at hl'; cases hl'
    have a := old i f₁ v₁ h₁ e₁ l₁
    have b := old j f₂ v₂ h₂ e₂ l₂
    exact h.distinct i j f₁ f₂ v₁ v₂ id a.1 b.1 n₁ n₂ a.2 b.2 l₁ l₂
  baseLe := h.baseLe
  floor := by
    intro i g w id hg ng hw l
    rcases snoc_cases hw with ⟨hk, hw⟩ | ⟨_, rfl⟩
    · rcases snoc_cases hg with ⟨_, hg⟩ | ⟨hk', _⟩
      · exact h.floor i g w id hg ng hw l
      · have := h.len; omega
    · rw [hl] at l; cases l
  cover := by
    intro id hb hid
    rcases h.cover id hb hid with hu | ⟨i, g, w, hg, n, hw, l⟩
    · exact .inl hu
    · exact .inr ⟨i, g, w, get_old hg, n, get_old hw, l⟩
  usedLt := h.usedLt
  nodup := h.nodup
  memLe := h.memLe
  mine := h.mine

/-- Append a new linear value. -/
theorem Rel.pushLin {ρ A s} (h : Rel ρ A s) {f : Fact} {v : Val}
    (hv : VRel ρ A.ended { s with next := s.next + 1 } f v) (hl : v.linId = some s.next) (hf : f ≠ .spent) :
    Rel ρ (A.push [f]) { s with env := s.env ++ [v], next := s.next + 1 } where
  inj := h.inj
  bound := h.bound
  len := by simp [AState.push, h.len]
  vals := by
    intro i g w hg hw
    rcases snoc_cases hg with ⟨hi, hg⟩ | ⟨hi, rfl⟩
    · have hw' : s.env[i]? = some w := by
        rcases snoc_cases hw with ⟨_, hw⟩ | ⟨hi', _⟩
        · exact hw
        · have := h.len; omega
      exact (h.vals i g w hg hw').newer
    · rcases snoc_cases hw with ⟨hi', _⟩ | ⟨_, rfl⟩
      · have := h.len; omega
      · exact hv.congr rfl rfl rfl
  distinct := by
    intro i j f₁ f₂ v₁ v₂ id h₁ h₂ n₁ n₂ e₁ e₂ l₁ l₂
    have split : ∀ (k : Nat) (g : Fact) (w : Val), (A.push [f]).env[k]? = some g → g ≠ .spent →
        (s.env ++ [v])[k]? = some w → w.linId = some id →
        (k = s.env.length ∧ id = s.next) ∨ (A.env[k]? = some g ∧ s.env[k]? = some w ∧ id < s.next) := by
      intro k g w hg ng hw hl'
      rcases snoc_cases hw with ⟨hk, hw⟩ | ⟨hk, rfl⟩
      · rcases snoc_cases hg with ⟨_, hg⟩ | ⟨hk', _⟩
        · have r := (h.vals k g w hg hw).linear ng
          split at r
          · obtain ⟨id', e, u⟩ := r
            rw [hl'] at e; cases e
            exact .inr ⟨hg, hw, u.2⟩
          · rw [hl'] at r; cases r
        · have := h.len; omega
      · rw [hl] at hl'; cases hl'
        exact .inl ⟨hk, rfl⟩
    rcases split i f₁ v₁ h₁ n₁ e₁ l₁ with a | a <;> rcases split j f₂ v₂ h₂ n₂ e₂ l₂ with b | b
    · omega
    · omega
    · omega
    · exact h.distinct i j f₁ f₂ v₁ v₂ id a.1 b.1 n₁ n₂ a.2.1 b.2.1 l₁ l₂
  baseLe := Nat.le_succ_of_le h.baseLe
  floor := by
    intro i g w id hg ng hw l
    rcases snoc_cases hw with ⟨hk, hw⟩ | ⟨_, rfl⟩
    · rcases snoc_cases hg with ⟨_, hg⟩ | ⟨hk', _⟩
      · exact h.floor i g w id hg ng hw l
      · have := h.len; omega
    · rw [hl] at l; cases l; exact h.baseLe
  cover := by
    intro id hb hid
    by_cases hn : id = s.next
    · subst hn
      refine .inr ⟨s.env.length, f, v, ?_, hf, ?_, hl⟩
      · show (A.env ++ [f])[s.env.length]? = some f
        rw [← h.len]; simp
      · simp
    · have : id < s.next := by simp at hid; omega
      rcases h.cover id hb this with hu | ⟨i, g, w, hg, n, hw, l⟩
      · exact .inl hu
      · exact .inr ⟨i, g, w, get_old hg, n, get_old hw, l⟩
  usedLt := fun id hu => Nat.lt_succ_of_lt (h.usedLt id hu)
  nodup := h.nodup
  memLe := h.memLe
  mine := h.mine

/-! ## Consume a linear value -/

theorem Rel.consume {ρ A s} (h : Rel ρ A s) {t id : Nat} {f : Fact} {v : Val} (hf : A.env[t]? = some f)
    (ns : f ≠ .spent) (hv : s.env[t]? = some v) (hl : v.linId = some id) :
    Xax.consume s id = .ok { s with used := id :: s.used } ∧
    Rel ρ { A with env := A.env.set t .spent } { s with used := id :: s.used } := by
  have r := (h.vals t f v hf hv).linear ns
  have u : Unspent s id := by
    split at r
    · obtain ⟨id', e, u⟩ := r; rw [hl] at e; cases e; exact u
    · rw [hl] at r; cases r
  have low : ¬id < s.base := Nat.not_lt.mpr (h.floor t f v id hf ns hv hl)
  refine ⟨by simp [Xax.consume, u.1, low], ?_⟩
  have ht : t < A.env.length := lt_of_get hf
  -- the other unconsumed facts keep their identities, which differ from `id`
  have other : ∀ (i : Nat) (g : Fact) (w : Val), i ≠ t → A.env[i]? = some g → g ≠ .spent →
      s.env[i]? = some w → w.linId ≠ some id := by
    intro i g w hi hg ng hw e
    exact hi (h.distinct i t g f w v id hg hf ng ns hw hv e hl)
  have back : ∀ (i : Nat) (g : Fact), (A.env.set t .spent)[i]? = some g → g ≠ .spent →
      i ≠ t ∧ A.env[i]? = some g := by
    intro i g hg ng
    rw [List.getElem?_set] at hg
    split at hg
    · simp_all
    · exact ⟨Ne.symm (by assumption), hg⟩
  exact {
    inj := h.inj
    bound := h.bound
    len := by simp [h.len]
    vals := by
      intro i g w hg hw
      by_cases hi : i = t
      · subst hi
        rw [List.getElem?_set_self ht] at hg
        cases hg
        rw [show s.env[i]? = some w from hw] at hv
        cases hv
        exact ⟨id, hl, List.mem_cons_self⟩
      · rw [List.getElem?_set_ne (Ne.symm hi)] at hg
        have old := h.vals i g w hg hw
        by_cases ng : g = .spent
        · subst ng
          obtain ⟨id', e, m⟩ := old
          exact ⟨id', e, List.mem_cons_of_mem _ m⟩
        · exact old.consumed (other i g w hi hg ng hw)
    distinct := by
      intro i j f₁ f₂ v₁ v₂ id' h₁ h₂ n₁ n₂
      exact h.distinct i j f₁ f₂ v₁ v₂ id' (back i f₁ h₁ n₁).2 (back j f₂ h₂ n₂).2 n₁ n₂
    baseLe := h.baseLe
    floor := by
      intro i g w id' hg ng hw l
      exact h.floor i g w id' (back i g hg ng).2 ng hw l
    cover := by
      intro id' hb hid
      rcases h.cover id' hb hid with hu | ⟨i, g, w, hg, ng, hw, l⟩
      · exact .inl (List.mem_cons_of_mem _ hu)
      · by_cases hi : i = t
        · subst hi
          rw [hw] at hv; cases hv
          rw [l] at hl; cases hl
          exact .inl List.mem_cons_self
        · refine .inr ⟨i, g, w, ?_, ng, hw, l⟩
          show (A.env.set t .spent)[i]? = some g
          rw [List.getElem?_set_ne (Ne.symm hi)]; exact hg
    usedLt := by
      intro id' hm
      rcases List.mem_cons.mp hm with rfl | hm
      · exact u.2
      · exact h.usedLt id' hm
    nodup := List.nodup_cons.mpr ⟨u.1, h.nodup⟩
    memLe := h.memLe
    mine := h.mine }

/-! ## Change memory -/

/-- The first `k` storage objects keep their size and lifetime, and written bytes stay written; none is removed. -/
def Kept (k : Nat) (m m' : List Cell) : Prop :=
  m.length ≤ m'.length ∧ ∀ (n : Nat) (c : Cell), n < k → m[n]? = some c → ∃ c', m'[n]? = some c' ∧
    c'.bytes.length = c.bytes.length ∧ c'.live = c.live ∧
    ∀ i, (readByte c i).isSome = true → (readByte c' i).isSome = true

theorem Kept.refl (k : Nat) (m : List Cell) : Kept k m m :=
  ⟨Nat.le_refl _, fun _ c _ e => ⟨c, e, rfl, rfl, fun _ h => h⟩⟩

theorem Kept.mono {k k' m m'} (h : Kept k m m') (le : k' ≤ k) : Kept k' m m' :=
  ⟨h.1, fun n c lt e => h.2 n c (Nat.lt_of_lt_of_le lt le) e⟩

theorem Rel.memory {ρ A s} (h : Rel ρ A s) {k : Nat} {m : List Cell} (hm : Kept k s.mem m)
    (below : ∀ x n, ρ x = some n → n < k) : Rel ρ A { s with mem := m } where
  inj := h.inj
  bound := fun x n e => Nat.lt_of_lt_of_le (h.bound x n e) hm.1
  len := h.len
  vals := by
    intro i f v hf hv
    have old := h.vals i f v hf hv
    unfold VRel Unspent at old ⊢
    split at old
    all_goals first
      | exact old.elim
      | exact old
      | trivial
      | skip
    · obtain ⟨a, b, c', d, cell, e, hb, hl⟩ := old
      obtain ⟨cell', e', len, live, _⟩ := hm.2 _ _ (below _ _ a) e
      exact ⟨a, b, c', d, cell', e', by omega, by rw [live]; exact hl⟩
    · obtain ⟨u, a, cell, e, hl⟩ := old
      obtain ⟨cell', e', _, live, _⟩ := hm.2 _ _ (below _ _ a) e
      exact ⟨u, a, cell', e', by rw [live]; exact hl⟩
    · obtain ⟨u, a, cell, e, hb, hf⟩ := old
      obtain ⟨cell', e', len, _, mono⟩ := hm.2 _ _ (below _ _ a) e
      exact ⟨u, a, cell', e', fun i hi => mono i (hb i hi), fun q i hi => mono i (hf q i (len ▸ hi))⟩
  distinct := h.distinct
  baseLe := h.baseLe
  floor := h.floor
  cover := h.cover
  usedLt := h.usedLt
  nodup := h.nodup
  memLe := Nat.le_trans h.memLe hm.1
  mine := h.mine

theorem kept_snoc (k : Nat) (m : List Cell) (c : Cell) : Kept k m (m ++ [c]) :=
  ⟨by simp, fun _ d _ e => ⟨d, get_old e, rfl, rfl, fun _ h => h⟩⟩

/-- Changing a storage object past the first `k` leaves them. -/
theorem kept_set {k st : Nat} (m : List Cell) (c : Cell) (h : k ≤ st) : Kept k m (m.set st c) :=
  ⟨by simp, fun n d lt e => ⟨d, by rw [List.getElem?_set_ne (by omega)]; exact e, rfl, rfl, fun _ h => h⟩⟩

theorem readByte_written (c : Cell) (a size v i : Nat) :
    readByte (writtenCell c a size v) i =
      (c.bytes[i]?.map fun b => if a ≤ i ∧ i < a + size then some (v / 256 ^ (i - a) % 256) else b).join := by
  simp [readByte, writtenCell, List.getElem?_mapIdx]

theorem readByte_written_old (c : Cell) (a size v i : Nat) (h : (readByte c i).isSome = true) :
    (readByte (writtenCell c a size v) i).isSome = true := by
  rw [readByte_written]
  unfold readByte at h
  cases e : c.bytes[i]? with
  | none => simp [e] at h
  | some b =>
    simp [e] at h ⊢
    split <;> simp_all

theorem readByte_written_new (c : Cell) (a size v i : Nat) (h : a ≤ i ∧ i < a + size)
    (hb : a + size ≤ c.bytes.length) : (readByte (writtenCell c a size v) i).isSome = true := by
  rw [readByte_written, List.getElem?_eq_getElem (by omega : i < c.bytes.length)]
  simp [h]

theorem kept_write {m : List Cell} {st : Nat} {c : Cell} (h : m[st]? = some c) (k a size v : Nat) :
    Kept k m (m.set st (writtenCell c a size v)) := by
  refine ⟨by simp, fun n d _ e => ?_⟩
  by_cases hn : n = st
  · subst hn
    rw [h] at e; cases e
    exact ⟨_, List.getElem?_set_self (lt_of_get h), by simp [writtenCell], rfl,
      fun i hi => readByte_written_old _ _ _ _ _ hi⟩
  · exact ⟨d, by rw [List.getElem?_set_ne (Ne.symm hn)]; exact e, rfl, rfl, fun _ h => h⟩

/-! ## Allocate -/

/-- Forgetting every fact that names a site frees the site to name something else. -/
theorem Rel.kill {ρ A s} (h : Rel ρ A s) (x : Site) (live : List Site) :
    Rel (ρ.set x none) ⟨A.env.map (Fact.kill x), live, A.ended.filter (· != x)⟩ s := by
  have sub : ∀ y n, ρ.set x none y = some n → y ≠ x ∧ ρ y = some n := by
    intro y n e
    unfold SiteMap.set at e
    split at e
    · cases e
    · exact ⟨by assumption, e⟩
  have back : ∀ (i : Nat) (g : Fact), (A.env.map (Fact.kill x))[i]? = some g →
      ∃ f, A.env[i]? = some f ∧ g = Fact.kill x f ∧ (g ≠ .spent ↔ f ≠ .spent) := by
    intro i g hg
    rw [List.getElem?_map, Option.map_eq_some_iff] at hg
    obtain ⟨f, hf, rfl⟩ := hg
    refine ⟨f, hf, rfl, ?_⟩
    unfold Fact.kill
    split <;> (try split) <;> simp
  have fwd : ∀ (i : Nat) (f : Fact), A.env[i]? = some f → f ≠ .spent →
      (A.env.map (Fact.kill x))[i]? = some (Fact.kill x f) ∧ Fact.kill x f ≠ .spent := by
    intro i f hf nf
    have e : (A.env.map (Fact.kill x))[i]? = some (Fact.kill x f) := by simp [hf]
    obtain ⟨f', hf', _, iff⟩ := back i _ e
    rw [hf] at hf'; cases hf'
    exact ⟨e, iff.mpr nf⟩
  exact {
    inj := fun y z n a b => h.inj y z n (sub y n a).2 (sub z n b).2
    bound := fun y n a => h.bound y n (sub y n a).2
    len := by simp [h.len]
    vals := by
      intro i g v hg hv
      obtain ⟨f, hf, rfl, _⟩ := back i g hg
      have old := h.vals i f v hf hv
      have keep : ∀ y, y ≠ x → ρ.set x none y = ρ y := fun y ne => by simp [SiteMap.set, ne]
      have ended : ∀ y, y ≠ x → (y ∉ A.ended.filter (· != x) ↔ y ∉ A.ended) := fun y ne => by
        simp [List.mem_filter, ne]
      unfold VRel at old
      split at old
      all_goals first
        | exact old.elim
        | (simp only [Fact.kill]; exact old)
        | skip
      -- pointer
      · rename_i f st off ext perm
        simp only [Fact.kill]
        split
        · trivial
        · rename_i ne
          obtain ⟨a, b, c, d, cell, e, hb, hl⟩ := old
          exact ⟨by rw [keep _ ne]; exact a, b, c, d, cell, e, hb, fun m => hl ((ended _ ne).mp m)⟩
      -- owner
      · rename_i y id st
        simp only [Fact.kill]
        split
        · exact old.1
        · rename_i ne
          obtain ⟨u, a, cell, e, hl⟩ := old
          exact ⟨u, by rw [keep _ ne]; exact a, cell, e, fun m => hl ((ended _ ne).mp m)⟩
      -- token
      · rename_i y bytes id st
        simp only [Fact.kill]
        split
        · exact old.1
        · rename_i ne
          obtain ⟨u, a, cell, e, hb⟩ := old
          exact ⟨u, by rw [keep _ ne]; exact a, cell, e, hb⟩
    distinct := by
      intro i j g₁ g₂ v₁ v₂ id h₁ h₂ n₁ n₂
      obtain ⟨f₁, a, _, i₁⟩ := back i g₁ h₁
      obtain ⟨f₂, b, _, i₂⟩ := back j g₂ h₂
      exact h.distinct i j f₁ f₂ v₁ v₂ id a b (i₁.mp n₁) (i₂.mp n₂)
    baseLe := h.baseLe
    floor := by
      intro i g v id hg ng hv l
      obtain ⟨f, hf, _, iff⟩ := back i g hg
      exact h.floor i f v id hf (iff.mp ng) hv l
    cover := by
      intro id hb hid
      rcases h.cover id hb hid with hu | ⟨i, f, v, hf, nf, hv, l⟩
      · exact .inl hu
      · exact .inr ⟨i, _, v, (fwd i f hf nf).1, (fwd i f hf nf).2, hv, l⟩
    usedLt := h.usedLt
    nodup := h.nodup
    memLe := h.memLe
    mine := fun y n a => h.mine y n (sub y n a).2 }

/-- A site that names nothing may name a storage object that no other site names. -/
theorem Rel.name {ρ A s} (h : Rel ρ A s) (x : Site) (st : Nat) (free : ρ x = none) (fresh : ∀ y, ρ y ≠ some st)
    (lt : st < s.mem.length) (mine : x.isNode = true → s.memBase ≤ st) : Rel (ρ.set x (some st)) A s := by
  have keep : ∀ y n, ρ y = some n → ρ.set x (some st) y = some n := by
    intro y n e
    unfold SiteMap.set
    split
    · subst y; rw [free] at e; cases e
    · exact e
  have new : ∀ y n, ρ.set x (some st) y = some n → (y = x ∧ n = st) ∨ (ρ y = some n ∧ n ≠ st) := by
    intro y n e
    unfold SiteMap.set at e
    split at e
    · exact .inl ⟨by assumption, (Option.some.inj e).symm⟩
    · exact .inr ⟨e, fun q => fresh y (q ▸ e)⟩
  exact {
    inj := by
      intro y z n a b
      rcases new y n a with a | a <;> rcases new z n b with b | b
      · rw [a.1, b.1]
      · exact absurd a.2 b.2
      · exact absurd b.2 a.2
      · exact h.inj y z n a.1 b.1
    bound := by
      intro y n e
      rcases new y n e with a | a
      · exact a.2 ▸ lt
      · exact h.bound y n a.1
    len := h.len
    vals := by
      intro i f v hf hv
      have old := h.vals i f v hf hv
      unfold VRel at old ⊢
      split at old
      all_goals first
        | exact old.elim
        | exact old
        | trivial
        | skip
      all_goals first
        | exact ⟨keep _ _ old.1, old.2⟩
        | exact ⟨old.1, keep _ _ old.2.1, old.2.2⟩
    distinct := h.distinct
    baseLe := h.baseLe
    floor := h.floor
    cover := h.cover
    usedLt := h.usedLt
    nodup := h.nodup
    memLe := h.memLe
    mine := by
      intro y n e node
      rcases new y n e with a | a
      · exact a.2 ▸ mine (a.1 ▸ node)
      · exact h.mine y n a.1 node }

/-- A site that names nothing may name a new storage object. -/
theorem Rel.grow {ρ A s} (h : Rel ρ A s) (x : Site) (free : ρ x = none) (c : Cell) :
    Rel (ρ.set x (some s.mem.length)) A { s with mem := s.mem ++ [c] } :=
  (h.memory (kept_snoc s.mem.length s.mem c) h.bound).name x s.mem.length free
    (fun y e => Nat.lt_irrefl _ (h.bound y _ e)) (by simp) (fun _ => h.memLe)

/-! ## End a lifetime -/

theorem Rel.endLife {ρ A s} (h : Rel ρ A s) {x : Site} {st : Nat} {c : Cell} (hx : ρ x = some st)
    (hc : s.mem[st]? = some c) :
    Rel ρ { A with ended := x :: A.ended } { s with mem := s.mem.set st { c with live := false } } where
  inj := h.inj
  bound := fun y n e => by simpa using h.bound y n e
  len := h.len
  vals := by
    intro i f v hf hv
    have old := h.vals i f v hf hv
    -- another site names another storage object, which is untouched or keeps its bytes
    have cell : ∀ (n : Nat) (d : Cell), s.mem[n]? = some d → ∃ d', (s.mem.set st { c with live := false })[n]? = some d' ∧
        d'.bytes = d.bytes ∧ (n ≠ st → d' = d) := by
      intro n d e
      by_cases hn : n = st
      · subst hn
        rw [hc] at e; cases e
        exact ⟨_, List.getElem?_set_self (lt_of_get hc), rfl, fun ne => absurd rfl ne⟩
      · exact ⟨d, by rw [List.getElem?_set_ne (Ne.symm hn)]; exact e, rfl, fun _ => rfl⟩
    have alive : ∀ y n (d : Cell), ρ y = some n → y ∉ x :: A.ended → s.mem[n]? = some d →
        (y ∉ A.ended → d.live = true) →
        ∃ d', (s.mem.set st { c with live := false })[n]? = some d' ∧ d'.live = true ∧ d'.bytes = d.bytes := by
      intro y n d hy ny e hl
      simp only [List.mem_cons, not_or] at ny
      have ne : n ≠ st := fun q => ny.1 (h.inj y x st (q ▸ hy) hx)
      obtain ⟨d', e', b, same⟩ := cell n d e
      exact ⟨d', e', by rw [same ne]; exact hl ny.2, b⟩
    unfold VRel Unspent at old ⊢
    split at old
    all_goals first
      | exact old.elim
      | exact old
      | trivial
      | skip
    · rename_i f n off ext perm
      obtain ⟨a, b, c', d, m, e, hb, hl⟩ := old
      obtain ⟨m', e', bytes, _⟩ := cell _ _ e
      refine ⟨a, b, c', d, m', e', by rw [bytes]; exact hb, fun ny => ?_⟩
      obtain ⟨d', e'', l, _⟩ := alive _ _ _ a ny e hl
      rw [e'] at e''; cases e''; exact l
    · obtain ⟨u, a, m, e, hl⟩ := old
      obtain ⟨m', e', _, _⟩ := cell _ _ e
      refine ⟨u, a, m', e', fun ny => ?_⟩
      obtain ⟨d', e'', l, _⟩ := alive _ _ _ a ny e hl
      rw [e'] at e''; cases e''; exact l
    · obtain ⟨u, a, m, e, hb, hf⟩ := old
      obtain ⟨m', e', bytes, _⟩ := cell _ _ e
      have same : ∀ i, readByte m' i = readByte m i := fun i => by unfold readByte; rw [bytes]
      exact ⟨u, a, m', e', fun i hi => by rw [same]; exact hb i hi,
        fun q i hi => by rw [same]; exact hf q i (bytes ▸ hi)⟩
  distinct := h.distinct
  baseLe := h.baseLe
  floor := h.floor
  cover := h.cover
  usedLt := h.usedLt
  nodup := h.nodup
  memLe := by simpa using h.memLe
  mine := h.mine

/-! ## Take back control from a callee -/

/-- A callee creates linear values from `s.next` on and consumes all of them. Those held before are as they were. -/
theorem Rel.absorb {ρ A s} (h : Rel ρ A s) (used : List Nat) (next : Nat) (le : s.next ≤ next)
    (old : ∀ id, id < s.next → (id ∈ used ↔ id ∈ s.used)) (all : ∀ id, s.next ≤ id → id < next → id ∈ used)
    (lt : ∀ id ∈ used, id < next) (nd : used.Nodup) : Rel ρ A { s with used := used, next := next } := by
  have sub : ∀ id ∈ s.used, id ∈ used := fun id m => (old id (h.usedLt id m)).mpr m
  have up : ∀ id, Unspent s id → Unspent { s with used := used, next := next } id :=
    fun id u => ⟨fun m => u.1 ((old id u.2).mp m), Nat.lt_of_lt_of_le u.2 le⟩
  exact {
    inj := h.inj
    bound := h.bound
    len := h.len
    vals := by
      intro i f v hf hv
      have r := h.vals i f v hf hv
      unfold VRel at r ⊢
      split at r
      all_goals first
        | exact r.elim
        | exact r
        | trivial
        | exact up _ r
        | exact ⟨up _ r.1, r.2⟩
        | (obtain ⟨j, e, m⟩ := r; exact ⟨j, e, sub _ m⟩)
    distinct := h.distinct
    baseLe := Nat.le_trans h.baseLe le
    floor := h.floor
    cover := by
      intro id hb hid
      by_cases q : id < s.next
      · rcases h.cover id hb q with m | held
        · exact .inl (sub id m)
        · exact .inr held
      · exact .inl (all id (Nat.not_lt.mp q) hid)
    usedLt := lt
    nodup := nd
    memLe := h.memLe
    mine := h.mine }

/-! ## Weaken facts at a join -/

theorem le_nonspent {g o : Fact} (h : Fact.le g o = true) : g ≠ .spent ∧ o ≠ .spent := by
  constructor <;> (intro e; subst e; unfold Fact.le at h; split at h <;> simp_all)

theorem VRel.le {ρ e e' s g o v} (h : VRel ρ e s o v) (hle : Fact.le g o = true) (sub : ∀ x ∈ e, x ∈ e') :
    VRel ρ e' s g v := by
  have weaker : ∀ (x : Site) (P : Prop), (x ∉ e → P) → (x ∉ e' → P) := fun x _ k n => k fun m => n (sub x m)
  cases g <;> cases o <;> (try (simp [Fact.le] at hle; done))
  case int.int => cases v <;> first | exact h.elim | trivial
  case ptr.ptr g o =>
    simp only [Fact.le, Bool.or_eq_true, beq_iff_eq] at hle
    rcases hle with rfl | rfl
    · cases o <;> cases v <;> first | exact h.elim | trivial
    · cases g with
      | none => cases v <;> first | exact h.elim | trivial
      | some f =>
        cases v <;> first | exact h.elim | skip
        obtain ⟨a, b, c, d, cell, q, hb, hl⟩ := h
        exact ⟨a, b, c, d, cell, q, hb, weaker _ _ hl⟩
  case own.own g o =>
    simp only [Fact.le, Bool.or_eq_true, beq_iff_eq] at hle
    rcases hle with rfl | rfl
    · cases o with
      | none => cases v <;> exact h
      | some x =>
        cases v <;> first | exact h.elim | skip
        rename_i st
        cases st with
        | none => exact h.elim
        | some st => exact h.1
    · cases g with
      | none => cases v <;> exact h
      | some x =>
        cases v <;> first | exact h.elim | skip
        rename_i st
        cases st with
        | none => exact h.elim
        | some st =>
          obtain ⟨u, a, cell, q, hl⟩ := h
          exact ⟨u, a, cell, q, weaker _ _ hl⟩
  case tok.tok g o =>
    cases g with
    | none =>
      cases v <;> first | (cases o <;> exact h.elim) | skip
      cases o with
      | none => exact h
      | some p => exact h.1
    | some g =>
      cases o with
      | none => simp [Fact.le] at hle
      | some o =>
        obtain ⟨x, g⟩ := g
        obtain ⟨y, o⟩ := o
        simp only [Fact.le, Bool.and_eq_true, beq_iff_eq, List.all_eq_true, List.contains_iff_mem] at hle
        obtain ⟨rfl, hsub⟩ := hle
        cases v <;> first | exact h.elim | skip
        obtain ⟨u, a, cell, q, hb, hf⟩ := h
        exact ⟨u, a, cell, q, fun i hi => hb i (hsub i hi), hf⟩

theorem zipWith_all {α β} {f : α → β → Bool} {l : List α} {m : List β} (h : (List.zipWith f l m).all id = true)
    {i : Nat} {a : α} {b : β} (ha : l[i]? = some a) (hb : m[i]? = some b) : f a b = true := by
  rw [List.all_eq_true] at h
  apply h (f a b)
  apply List.mem_of_getElem? (i := i)
  simp [List.getElem?_zipWith, ha, hb]

theorem Rel.weaken {ρ o g s} (h : Rel ρ o s) (hle : AState.le g o = true) : Rel ρ g s := by
  simp only [AState.le, Bool.and_eq_true, beq_iff_eq, List.all_eq_true (l := o.ended), List.contains_iff_mem] at hle
  obtain ⟨⟨⟨len, facts⟩, _⟩, ended⟩ := hle
  have pair : ∀ (i : Nat) (a : Fact), g.env[i]? = some a → ∃ b, o.env[i]? = some b ∧ Fact.le a b = true := by
    intro i a ha
    have hi : i < o.env.length := len ▸ lt_of_get ha
    exact ⟨o.env[i], List.getElem?_eq_getElem hi, zipWith_all facts ha (List.getElem?_eq_getElem hi)⟩
  exact {
    inj := h.inj
    bound := h.bound
    len := len.trans h.len
    vals := by
      intro i a v ha hv
      obtain ⟨b, hb, q⟩ := pair i a ha
      exact (h.vals i b v hb hv).le q ended
    distinct := by
      intro i j a₁ a₂ v₁ v₂ id h₁ h₂ _ _
      obtain ⟨b₁, q₁, l₁⟩ := pair i a₁ h₁
      obtain ⟨b₂, q₂, l₂⟩ := pair j a₂ h₂
      exact h.distinct i j b₁ b₂ v₁ v₂ id q₁ q₂ (le_nonspent l₁).2 (le_nonspent l₂).2
    baseLe := h.baseLe
    floor := by
      intro i a v id ha _ hv l
      obtain ⟨b, hb, q⟩ := pair i a ha
      exact h.floor i b v id hb (le_nonspent q).2 hv l
    cover := by
      intro id hlo hid
      rcases h.cover id hlo hid with hu | ⟨i, b, v, hb, _, hv, l⟩
      · exact .inl hu
      · have hi : i < g.env.length := len ▸ lt_of_get hb
        exact .inr ⟨i, g.env[i], v, List.getElem?_eq_getElem hi,
          (le_nonspent (zipWith_all facts (List.getElem?_eq_getElem hi) hb)).1, hv, l⟩
    usedLt := h.usedLt
    nodup := h.nodup
    memLe := h.memLe
    mine := h.mine }

end Xax
