/-
solver: "@2018cx"
harness: "dot"
model: "undisclosed"
-/
import Mathlib

/- The obstruction is at D = 1000000 and n = 2999999. Alternating
values force a nearly saturated family of cubic fibers. The finite critical
partition produces three long inverse branches with consecutive interval
indices. Their Vieta coefficients would be collinear, contrary to the
quantitative determinant bound. -/





open scoped BigOperators Polynomial

namespace HEE.FoldingAux

theorem eval_degree_bound (G : MvPolynomial (Fin 2) ℝ) (k H : ℕ)
    (hG : G.IsHomogeneous k) (P : Fin 2 → ℝ[X])
    (hP : ∀ i, (P i).natDegree ≤ H) :
    (MvPolynomial.aeval P G).natDegree ≤ k * H := by
  rw [MvPolynomial.aeval_def, MvPolynomial.eval₂_eq]
  apply Polynomial.natDegree_sum_le_of_forall_le
  intro d hd
  have hsum := hG.degree_eq_sum_deg_support hd
  calc
    _ ≤ (algebraMap ℝ ℝ[X] (G.coeff d)).natDegree +
        (∏ i ∈ d.support, P i ^ d i).natDegree :=
      Polynomial.natDegree_mul_le
    _ = (∏ i ∈ d.support, P i ^ d i).natDegree := by
      simp
    _ ≤ ∑ i ∈ d.support, (P i ^ d i).natDegree :=
      Polynomial.natDegree_prod_le _ _
    _ ≤ ∑ i ∈ d.support, d i * H := by
      exact Finset.sum_le_sum (fun i _ => Polynomial.natDegree_pow_le_of_le (d i) (hP i))
    _ = k * H := by rw [← Finset.sum_mul, ← hsum]

end HEE.FoldingAux


open scoped BigOperators Polynomial
open Set
namespace HEE.FoldingAux

theorem select_alternating_roots (F : ℝ[X]) (n : ℕ)
    (h : ∀ t : ℕ, t ≤ n → 0 < (-1 : ℝ)^t * F.eval (t : ℝ)) :
    ∃ r : Fin n → ℝ, (∀ i : Fin n, ((i : ℕ) : ℝ) < r i ∧ r i < ((i : ℕ) : ℝ) + 1 ∧ F.eval (r i) = 0) ∧
      Function.Injective r := by
  classical
  have hroot : ∀ i : Fin n, ∃ x : ℝ,
      ((i : ℕ) : ℝ) < x ∧ x < ((i : ℕ) : ℝ) + 1 ∧ F.eval x = 0 := by
    intro i
    have hi := h (i : ℕ) i.isLt.le
    have hj := h ((i : ℕ)+1) i.isLt
    rw [pow_succ, mul_neg_one, Nat.cast_add, Nat.cast_one] at hj
    rcases mul_pos_iff.mp hi with ⟨hs, hf⟩ | ⟨hs, hf⟩
    · have hf' : F.eval (((i : ℕ):ℝ)+1) < 0 := by
        rcases mul_pos_iff.mp hj with ⟨hbad, _⟩ | ⟨_, ht⟩
        · linarith
        · exact ht
      have hx := intermediate_value_Ioo' (f := F.eval)
        (show ((i : ℕ) : ℝ) ≤ ((i : ℕ):ℝ)+1 by linarith) F.continuousOn
        (show (0 : ℝ) ∈ Ioo (F.eval (((i : ℕ):ℝ)+1)) (F.eval ((i : ℕ):ℝ)) from ⟨hf', hf⟩)
      obtain ⟨x, hx, hval⟩ := hx
      exact ⟨x, hx.1, hx.2, hval⟩
    · have hf' : 0 < F.eval (((i : ℕ):ℝ)+1) := by
        rcases mul_pos_iff.mp hj with ⟨_, ht⟩ | ⟨hbad, _⟩
        · exact ht
        · linarith
      have hx := intermediate_value_Ioo (f := F.eval)
        (show ((i : ℕ) : ℝ) ≤ ((i : ℕ):ℝ)+1 by linarith) F.continuousOn
        (show (0 : ℝ) ∈ Ioo (F.eval ((i : ℕ):ℝ)) (F.eval (((i : ℕ):ℝ)+1)) from ⟨hf, hf'⟩)
      obtain ⟨x, hx, hval⟩ := hx
      exact ⟨x, hx.1, hx.2, hval⟩
  choose r hr using hroot
  refine ⟨r, hr, ?_⟩
  intro i j hij
  by_contra hn
  rcases lt_or_gt_of_ne hn with hlt | hlt
  · have hle : ((i : ℕ) : ℝ)+1 ≤ ((j : ℕ):ℝ) := by exact_mod_cast Nat.succ_le_of_lt hlt
    have h1 := (hr i).2.1
    have h2 := (hr j).1
    linarith
  · have hle : ((j : ℕ) : ℝ)+1 ≤ ((i : ℕ):ℝ) := by exact_mod_cast Nat.succ_le_of_lt hlt
    have h1 := (hr j).2.1
    have h2 := (hr i).1
    linarith

theorem degree_of_alternating (F : ℝ[X]) (n : ℕ)
    (h : ∀ t : ℕ, t ≤ n → 0 < (-1 : ℝ)^t * F.eval (t : ℝ)) :
    n ≤ F.natDegree := by
  classical
  have hF : F ≠ 0 := by
    intro he
    have hn := h 0 (Nat.zero_le n)
    simp [he] at hn
  obtain ⟨r, hr, hinj⟩ := select_alternating_roots F n h
  let S := Finset.univ.image r
  have hc : S.card = n := by
    simp [S, Finset.card_image_of_injective _ hinj]
  have hS : S ⊆ F.roots.toFinset := by
    intro x hx
    obtain ⟨i, _, rfl⟩ := Finset.mem_image.mp hx
    exact Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hF).mpr (hr i).2.2)
  calc
    n = S.card := hc.symm
    _ ≤ F.roots.toFinset.card := Finset.card_mono hS
    _ ≤ F.roots.card := Multiset.toFinset_card_le _
    _ ≤ F.natDegree := Polynomial.card_roots' F

end HEE.FoldingAux
open scoped BigOperators Polynomial

namespace HEE.FoldingAux

theorem eval_scale (G : MvPolynomial (Fin 2) ℝ) (k : ℕ)
    (hG : G.IsHomogeneous k) (q : ℝ[X]) (P : Fin 2 → ℝ[X]) :
    MvPolynomial.aeval (fun i => q * P i) G = q ^ k * MvPolynomial.aeval P G := by
  simp only [MvPolynomial.aeval_def, MvPolynomial.eval₂_eq, mul_pow,
    Finset.prod_mul_distrib, Finset.prod_pow_eq_pow_sum, Finset.mul_sum]
  apply Finset.sum_congr rfl
  intro d hd
  rw [← hG.degree_eq_sum_deg_support hd]
  ring

theorem no_common_root (G : MvPolynomial (Fin 2) ℝ) (k n : ℕ)
    (hG : G.IsHomogeneous k)
    (P : Fin 2 → ℝ[X]) (hP : ∀ i, (P i).natDegree ≤ 3)
    (hn : 2*k+1 < n)
    (h : ∀ t : ℕ, t ≤ n → 0 < (-1 : ℝ)^t * (MvPolynomial.aeval P G).eval (t : ℝ)) :
    ¬ ∃ a : ℝ, ∀ i, (P i).eval a = 0 := by
  classical
  intro ⟨a, ha⟩
  have hdiv : ∀ i, ∃ Q : ℝ[X], P i = (Polynomial.X - Polynomial.C a) * Q := by
    intro i
    exact Polynomial.dvd_iff_isRoot.mpr (ha i)
  choose Q hQ using hdiv
  have hQc : ∀ i, (Q i).natDegree ≤ 2 := by
    intro i
    by_cases hz : Q i = 0
    · simp [hz]
    · have hX : (Polynomial.X - Polynomial.C a) ≠ 0 := Polynomial.X_sub_C_ne_zero a
      have hp := hP i
      rw [hQ i, Polynomial.natDegree_mul hX hz, Polynomial.natDegree_X_sub_C] at hp
      omega
  let F := MvPolynomial.aeval P G
  let F2 := MvPolynomial.aeval Q G
  have heq : F = (Polynomial.X - Polynomial.C a)^k * F2 := by
    change MvPolynomial.aeval P G = _
    have hp : P = fun i => (Polynomial.X - Polynomial.C a) * Q i := funext hQ
    rw [hp, eval_scale G k hG]
  have hF2 : F2 ≠ 0 := by
    intro hz
    have h0 := h 0 (Nat.zero_le n)
    change 0 < (-1 : ℝ)^0 * F.eval (0 : ℝ) at h0
    simp [heq, hz] at h0
  obtain ⟨r, hr, hinj⟩ := select_alternating_roots F n h
  let S := (Finset.univ.image r)
  have hc : S.card = n := by simp [S, Finset.card_image_of_injective _ hinj]
  have hsub : S.erase a ⊆ F2.roots.toFinset := by
    intro x hx
    have hxa := (Finset.mem_erase.mp hx).1
    obtain ⟨i, _, rfl⟩ := Finset.mem_image.mp (Finset.mem_erase.mp hx).2
    have hzero := (hr i).2.2
    rw [heq, Polynomial.eval_mul, Polynomial.eval_pow, Polynomial.eval_sub,
      Polynomial.eval_X, Polynomial.eval_C, mul_eq_zero] at hzero
    have hnot : (r i - a)^k ≠ 0 := pow_ne_zero _ (sub_ne_zero.mpr hxa)
    exact Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hF2).mpr (hzero.resolve_left hnot))
  have hcard : n-1 ≤ (S.erase a).card := by
    rw [←hc]
    by_cases haS : a ∈ S
    · rw [Finset.card_erase_of_mem haS]
    · rw [Finset.erase_eq_of_notMem haS]
      omega
  have hbound : F2.natDegree ≤ k*2 := eval_degree_bound G k 2 hG Q hQc
  have hlast : n-1 ≤ k*2 := by
    calc
      n-1 ≤ (S.erase a).card := hcard
      _ ≤ F2.roots.toFinset.card := Finset.card_mono hsub
      _ ≤ F2.roots.card := Multiset.toFinset_card_le _
      _ ≤ F2.natDegree := Polynomial.card_roots' F2
      _ ≤ k*2 := hbound
  omega

end HEE.FoldingAux
namespace HEE.FoldingAux

lemma eval_comp_two (G : MvPolynomial (Fin 2) ℝ) (P : Fin 2 → ℝ[X]) (t : ℝ) :
    (MvPolynomial.aeval P G).eval t = MvPolynomial.eval (fun i => (P i).eval t) G := by
  change Polynomial.aeval t (MvPolynomial.aeval P G) = _
  rw [MvPolynomial.comp_aeval_apply]
  rfl

lemma nonconstant_pencil (G : MvPolynomial (Fin 2) ℝ) (k n : ℕ)
    (hG : G.IsHomogeneous k)
    (P : Fin 2 → ℝ[X])
    (hn : 0 < n)
    (hC : ¬ ∃ t : ℝ, ∀ i, (P i).eval t = 0)
    (h : ∀ t : ℕ, t ≤ n → 0 < (-1 : ℝ)^t * (MvPolynomial.aeval P G).eval (t : ℝ)) :
    P 1 ≠ 0 ∧ ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0 := by
  have hp0 (t : ℝ) : ¬ ((P 0).eval t = 0 ∧ (P 1).eval t = 0) := by
    intro ⟨h0,h1⟩
    apply hC
    refine ⟨t, ?_⟩
    intro i
    fin_cases i <;> assumption
  let F := MvPolynomial.aeval P G
  obtain ⟨r, hr, _⟩ := select_alternating_roots F n h
  let t := r ⟨0, hn⟩
  have ht : F.eval t = 0 := (hr ⟨0, hn⟩).2.2
  have h0 : F.eval 0 ≠ 0 := by
    have hpos := h 0 (Nat.zero_le n)
    simpa [F] using ne_of_gt (show 0 < F.eval 0 by simpa [F] using hpos)
  have hconst : ¬ ∃ (q : ℝ[X]) (v : Fin 2 → ℝ),
      (∀ t : ℝ, q.eval t ≠ 0) ∧ (∀ i : Fin 2, P i = Polynomial.C (v i) * q) := by
    intro ⟨q,v,hq,hv⟩
    have hv' (x : ℝ) : F.eval x = q.eval x ^ k * MvPolynomial.eval v G := by
      rw [show F.eval x = MvPolynomial.eval (fun i => (P i).eval x) G from eval_comp_two G P x]
      have hh : (fun i => (P i).eval x) = (q.eval x) • v := by
        funext i
        rw [hv i, Polynomial.eval_mul, Polynomial.eval_C]
        simp [Pi.smul_apply, smul_eq_mul, mul_comm]
      rw [hh, hG.eval_smul]
    have hV : MvPolynomial.eval v G = 0 := by
      rw [hv', mul_eq_zero] at ht
      exact ht.resolve_left (pow_ne_zero _ (hq t))
    apply h0
    rw [hv',hV,mul_zero]
  constructor
  · intro he
    apply hconst
    refine ⟨P 0, ![1, 0], ?_, ?_⟩
    · intro x hx
      exact hp0 x ⟨hx, by simp [he]⟩
    · intro i
      fin_cases i <;> simp [he]
  · intro z he
    have hp := sub_eq_zero.mp he
    apply hconst
    refine ⟨P 1, ![z,1], ?_, ?_⟩
    · intro x hx
      exact hp0 x ⟨by simp [hp,hx],hx⟩
    · intro i
      fin_cases i <;> simp [hp]

end HEE.FoldingAux


open scoped BigOperators Polynomial
namespace HEE.FoldingAux

lemma eval_homogenize_infinity (p : ℝ[X]) (k : ℕ) :
    MvPolynomial.eval ![(1:ℝ), 0] (p.homogenize k) = p.coeff k := by
  classical
  simp only [Polynomial.homogenize, Finset.Nat.sum_antidiagonal_eq_sum_range_succ_mk,
    MvPolynomial.eval_sum, MvPolynomial.eval_monomial]
  have hprod : ∀ x, (fun₀ | 0 => x | 1 => k-x).prod
      (fun n e => ![(1:ℝ), 0] n ^ e) = (0:ℝ)^(k-x) := by
    intro x
    rw [Finsupp.update_eq_add_single, Finsupp.prod_add_index',
      Finsupp.prod_single_index, Finsupp.prod_single_index]
    all_goals simp_all [pow_add]
  simp_rw [hprod]
  rw [Finset.sum_eq_single k]
  · simp
  · intro b hb hbne
    have hlt : b < k := by
      have hb' := Finset.mem_range.mp hb
      omega
    simp [zero_pow (Nat.sub_ne_zero_of_lt hlt)]
  · simp

end HEE.FoldingAux

namespace HEE.FoldingAux

theorem level_budget (G : MvPolynomial (Fin 2) ℝ) (k : ℕ)
    (hG : G.IsHomogeneous k) (hne : G ≠ 0)
    (S : Finset ℝ) (hS : ∀ r ∈ S, MvPolynomial.eval ![r, 1] G = 0)
    (infRoot : Bool) (hInf : infRoot = true → MvPolynomial.eval ![(1:ℝ),0] G = 0) :
    S.card + (if infRoot then 1 else 0) ≤ k := by
  classical
  let p : ℝ[X] := MvPolynomial.aeval ![Polynomial.X, 1] G
  have hEq : p.homogenize k = G :=
    Polynomial.homogenize_eq_of_isHomogeneous hG rfl
  have hp : p ≠ 0 := by
    intro h
    rw [h, Polynomial.homogenize_zero] at hEq
    exact hne hEq.symm
  have hd : p.natDegree ≤ k := by
    have h := eval_degree_bound G k 1 hG ![Polynomial.X, 1] (by
      intro i
      fin_cases i <;> simp)
    simpa [p] using h
  have hR : S ⊆ p.roots.toFinset := by
    intro r hr
    have hv := hS r hr
    rw [← hEq, Polynomial.eval_homogenize hd ![r,1] (by simp)] at hv
    simp at hv
    exact Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hp).mpr hv)
  have hc : S.card ≤ p.natDegree :=
    (Finset.card_mono hR).trans ((Multiset.toFinset_card_le _).trans (Polynomial.card_roots' p))
  cases infRoot
  · simp; omega
  · have hi := hInf rfl
    rw [← hEq, eval_homogenize_infinity] at hi
    have hd' : p.natDegree < k := by
      by_contra hn
      have he : p.natDegree = k := by omega
      have hcoeff : p.coeff p.natDegree ≠ 0 := by
        rw [Polynomial.coeff_natDegree]
        exact Polynomial.leadingCoeff_ne_zero.mpr hp
      rw [he, hi] at hcoeff
      contradiction
    simp
    omega

end HEE.FoldingAux


open scoped BigOperators
namespace HEE.FoldingAux

theorem almost_all_triple {α β : Type*} [DecidableEq α] [DecidableEq β]
    (s : Finset α) (f : α → β) (D : ℕ)
    (hc : s.card + 1 = 3*D)
    (hl : (s.image f).card ≤ D)
    (hcap : ∀ z ∈ s.image f, (s.filter (fun x => f x = z)).card ≤ 3) :
    (s.image f).card = D ∧
      ((s.image f).filter (fun z => (s.filter (fun x => f x = z)).card < 3)).card ≤ 1 := by
  let T := s.image f
  let c : β → ℕ := fun z => (s.filter (fun x => f x = z)).card
  have hsum : s.card = ∑ z ∈ T, c z := Finset.card_eq_sum_card_image f s
  have hcap' : ∀ z ∈ T, c z ≤ 3 := hcap
  have hsum2 : (∑ z ∈ T, c z) ≤ 3*T.card := by
    calc
      _ ≤ ∑ _z ∈ T, (3:ℕ) := Finset.sum_le_sum hcap'
      _ = 3*T.card := by simp [Nat.mul_comm]
  have hT : T.card = D := by
    change T.card ≤ D at hl
    omega
  have hd : (∑ z ∈ T, (3-c z)) + (∑ z ∈ T, c z) = 3*T.card := by
    rw [← Finset.sum_add_distrib]
    calc
      _ = ∑ _z ∈ T, (3:ℕ) := Finset.sum_congr rfl fun z hz => Nat.sub_add_cancel (hcap' z hz)
      _ = 3*T.card := by simp [Nat.mul_comm]
  have hbad : (T.filter fun z => c z < 3).card ≤ ∑ z ∈ T, (3-c z) := by
    calc
      _ = ∑ z ∈ T.filter (fun z => c z < 3), (1:ℕ) := by simp
      _ ≤ ∑ z ∈ T.filter (fun z => c z < 3), (3-c z) := by
        apply Finset.sum_le_sum
        intro z hz
        have h := (Finset.mem_filter.mp hz).2
        omega
      _ ≤ ∑ z ∈ T, (3-c z) := Finset.sum_le_sum_of_subset (Finset.filter_subset _ _)
  exact ⟨hT, by change (T.filter fun z => c z < 3).card ≤ 1; omega⟩

end HEE.FoldingAux
open scoped BigOperators Polynomial
namespace HEE.FoldingAux

noncomputable def projectiveLevel (P : Fin 2 → ℝ[X]) (t : ℝ) : Option ℝ := by
  classical
  exact if (P 1).eval t = 0 then none else some ((P 0).eval t / (P 1).eval t)

lemma level_some (P : Fin 2 → ℝ[X]) (t z : ℝ)
    (h : projectiveLevel P t = some z) :
    (P 1).eval t ≠ 0 ∧ (P 0).eval t = z * (P 1).eval t := by
  classical
  by_cases he : (P 1).eval t = 0
  · simp [projectiveLevel,he] at h
  · have hz : (P 0).eval t / (P 1).eval t = z := by simpa [projectiveLevel,he] using h
    exact ⟨he, (div_eq_iff he).mp hz⟩

lemma level_none (P : Fin 2 → ℝ[X]) (t : ℝ)
    (h : projectiveLevel P t = none) : (P 1).eval t = 0 := by
  classical
  by_contra he
  simp [projectiveLevel,he] at h

lemma projective_level_budget (G : MvPolynomial (Fin 2) ℝ) (k : ℕ)
    (hG : G.IsHomogeneous k) (hGne : G ≠ 0) (P : Fin 2 → ℝ[X])
    (hC : ¬ ∃ t : ℝ, ∀ i, (P i).eval t = 0)
    (S : Finset ℝ) (hS : ∀ t ∈ S, (MvPolynomial.aeval P G).eval t = 0) :
    (S.image (projectiveLevel P)).card ≤ k := by
  classical
  let T := S.image (projectiveLevel P)
  have hs : ∀ z ∈ T.eraseNone, MvPolynomial.eval ![z,1] G = 0 := by
    intro z hz
    obtain ⟨t, ht, hlev⟩ := Finset.mem_image.mp (Finset.mem_eraseNone.mp hz)
    obtain ⟨h1,h0⟩ := level_some P t z hlev
    have hvec : (fun i => (P i).eval t) = (P 1).eval t • ![z,1] := by
      funext i
      fin_cases i <;> simp [Pi.smul_apply, smul_eq_mul, h0, mul_comm]
    have hzero := hS t ht
    rw [eval_comp_two, hvec, hG.eval_smul, mul_eq_zero] at hzero
    exact hzero.resolve_left (pow_ne_zero _ h1)
  by_cases hi : none ∈ T
  · have hInf : MvPolynomial.eval ![(1:ℝ),0] G = 0 := by
      obtain ⟨t, ht, hlev⟩ := Finset.mem_image.mp hi
      have h1 := level_none P t hlev
      have h0 : (P 0).eval t ≠ 0 := by
        intro hz
        apply hC
        refine ⟨t, ?_⟩
        intro i
        fin_cases i <;> assumption
      have hvec : (fun i => (P i).eval t) = (P 0).eval t • ![1,0] := by
        funext i
        fin_cases i <;> simp [Pi.smul_apply, smul_eq_mul, h1]
      have hzero := hS t ht
      rw [eval_comp_two, hvec, hG.eval_smul, mul_eq_zero] at hzero
      exact hzero.resolve_left (pow_ne_zero _ h0)
    have hB := level_budget G k hG hGne T.eraseNone hs true (fun _ => hInf)
    simp only [ite_true] at hB
    rw [Finset.card_eraseNone_of_mem hi] at hB
    change T.card ≤ k
    omega
  · have hB := level_budget G k hG hGne T.eraseNone hs false (by simp)
    rw [Finset.card_eraseNone_of_notMem hi] at hB
    exact hB

lemma fiber_cap (P : Fin 2 → ℝ[X])
    (hP : ∀ i, (P i).natDegree ≤ 3)
    (hnc : P 1 ≠ 0 ∧ ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0)
    (S : Finset ℝ) (z : Option ℝ) :
    (S.filter (fun t => projectiveLevel P t = z)).card ≤ 3 := by
  classical
  cases z with
  | none =>
    have h : S.filter (fun t => projectiveLevel P t = none) ⊆ (P 1).roots.toFinset := by
      intro t ht
      exact Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hnc.1).mpr
        (level_none P t (Finset.mem_filter.mp ht).2))
    exact (Finset.card_mono h).trans ((Multiset.toFinset_card_le _).trans ((Polynomial.card_roots' _).trans (hP 1)))
  | some z =>
    let Q := P 0 - Polynomial.C z * P 1
    have hQ : Q ≠ 0 := hnc.2 z
    have hD : Q.natDegree ≤ 3 := by
      change (P 0 - Polynomial.C z * P 1).natDegree ≤ 3
      have hC : (Polynomial.C z * P 1).natDegree ≤ 3 := (Polynomial.natDegree_C_mul_le _ _).trans (hP 1)
      simpa using Polynomial.natDegree_sub_le_of_le (hP 0) hC
    have h : S.filter (fun t => projectiveLevel P t = some z) ⊆ Q.roots.toFinset := by
      intro t ht
      obtain ⟨_, hv⟩ := level_some P t z (Finset.mem_filter.mp ht).2
      apply Multiset.mem_toFinset.mpr
      apply (Polynomial.mem_roots hQ).mpr
      simp [Polynomial.IsRoot, Q, hv]
    exact (Finset.card_mono h).trans ((Multiset.toFinset_card_le _).trans ((Polynomial.card_roots' _).trans hD))

end HEE.FoldingAux

namespace HEE.FoldingAux
theorem saturation_structure (D n k : ℕ) (hD : 3 ≤ D) (hnD : n+1 = 3*D)
    (hk : k ≤ D) (G : MvPolynomial (Fin 2) ℝ) (hG : G.IsHomogeneous k)
    (P : Fin 2 → ℝ[X]) (hP : ∀ i, (P i).natDegree ≤ 3)
    (h : ∀ t : ℕ, t ≤ n → 0 < (-1 : ℝ)^t * (MvPolynomial.aeval P G).eval (t : ℝ)) :
    k = D ∧
    (¬ ∃ t : ℝ, ∀ i, (P i).eval t = 0) ∧
    (P 1 ≠ 0 ∧ ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0) ∧
    ∃ r : Fin n → ℝ,
      (∀ i : Fin n, ((i : ℕ):ℝ) < r i ∧ r i < ((i : ℕ):ℝ)+1 ∧ (MvPolynomial.aeval P G).eval (r i) = 0) ∧
      Function.Injective r ∧
      (Finset.univ.image (fun i => projectiveLevel P (r i))).card = D ∧
      ((Finset.univ.image (fun i => projectiveLevel P (r i))).filter
        (fun z => (Finset.univ.filter (fun i => projectiveLevel P (r i) = z)).card < 3)).card ≤ 1 := by
  classical
  have hd := eval_degree_bound G k 3 hG P hP
  have hr := degree_of_alternating _ n h
  have hke : k = D := by omega
  have hC := no_common_root G k n hG P hP (by omega) h
  have hnc := nonconstant_pencil G k n hG P (by omega) hC h
  have hg : G ≠ 0 := by
    intro hz
    have hh := h 0 (Nat.zero_le n)
    simp [hz] at hh
  obtain ⟨r, hroot, hinj⟩ := select_alternating_roots _ n h
  let S := Finset.univ.image r
  have hS : ∀ t ∈ S, (MvPolynomial.aeval P G).eval t = 0 := by
    intro t ht
    obtain ⟨i, _, rfl⟩ := Finset.mem_image.mp ht
    exact (hroot i).2.2
  have hc : S.card + 1 = 3*D := by
    simp [S, Finset.card_image_of_injective _ hinj, hnD]
  have hl := projective_level_budget G k hG hg P hC S hS
  rw [hke] at hl
  have hh := almost_all_triple S (projectiveLevel P) D hc hl (fun z _ => fiber_cap P hP hnc S z)
  refine ⟨hke,hC,hnc,r,hroot,hinj,?_ ,?_⟩
  · simpa [S,Finset.image_image,Function.comp_def] using hh.1
  · have himage (z : Option ℝ) :
        (Finset.univ.filter (fun i => projectiveLevel P (r i) = z)).image r =
          S.filter (fun t => projectiveLevel P t = z) := by
      ext t
      simp only [S,Finset.mem_filter,Finset.mem_image,Finset.mem_univ,true_and]
      constructor
      · rintro ⟨i, hzi, rfl⟩
        exact ⟨⟨i,rfl⟩,hzi⟩
      · rintro ⟨⟨i,rfl⟩,hzi⟩
        exact ⟨i,hzi,rfl⟩
    have hcards (z : Option ℝ) :
        (S.filter (fun t => projectiveLevel P t = z)).card =
          (Finset.univ.filter (fun i => projectiveLevel P (r i) = z)).card := by
      rw [← himage z, Finset.card_image_of_injective _ hinj]
    simpa [S,Finset.image_image,Function.comp_def,hcards] using hh.2

end HEE.FoldingAux


open scoped BigOperators Polynomial
namespace HEE.FoldingAux

lemma eval_cubic (p : ℝ[X]) (hp : p.natDegree ≤ 3) (t : ℝ) :
    p.eval t = p.coeff 3*t^3 + p.coeff 2*t^2 + p.coeff 1*t + p.coeff 0 := by
  rw [Polynomial.eval_eq_sum_range' (n := 4) (show p.natDegree < 4 by omega)]
  norm_num [Finset.sum_range_succ]
  ring

lemma cubic_vieta (a b c d x y z : ℝ)
    (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hx : a*x^3+b*x^2+c*x+d=0)
    (hy : a*y^3+b*y^2+c*y+d=0)
    (hz : a*z^3+b*z^2+c*z+d=0) :
    b = -a*(x+y+z) ∧ c = a*(x*y+x*z+y*z) := by
  have h1 : (x-y)*(a*(x^2+x*y+y^2)+b*(x+y)+c) = 0 := by
    linear_combination hx - hy
  have h2 : (y-z)*(a*(y^2+y*z+z^2)+b*(y+z)+c) = 0 := by
    linear_combination hy - hz
  have h3 := (mul_eq_zero.mp h1).resolve_left (sub_ne_zero.mpr hxy)
  have h4 := (mul_eq_zero.mp h2).resolve_left (sub_ne_zero.mpr hyz)
  have h5 : (x-z)*(a*(x+y+z)+b) = 0 := by
    linear_combination h3 - h4
  have h6 := (mul_eq_zero.mp h5).resolve_left (sub_ne_zero.mpr hxz)
  have hb : b = -a*(x+y+z) := by linarith
  rw [hb] at h3
  exact ⟨hb, by linear_combination h3⟩

lemma pencil_vieta_collinear
    (A B C U V W z0 z1 z2 s0 s1 s2 t0 t1 t2 : ℝ)
    (ha0 : A-z0*U ≠ 0) (ha1 : A-z1*U ≠ 0) (ha2 : A-z2*U ≠ 0)
    (hb0 : B-z0*V = -(A-z0*U)*s0) (hb1 : B-z1*V = -(A-z1*U)*s1)
    (hb2 : B-z2*V = -(A-z2*U)*s2)
    (hc0 : C-z0*W = (A-z0*U)*t0) (hc1 : C-z1*W = (A-z1*U)*t1)
    (hc2 : C-z2*W = (A-z2*U)*t2) :
    (s1-s0)*(t2-t0) - (s2-s0)*(t1-t0) = 0 := by
  have he : (A-z0*U)*((B-z1*V)*(C-z2*W)-(B-z2*V)*(C-z1*W))
      -(B-z0*V)*((A-z1*U)*(C-z2*W)-(A-z2*U)*(C-z1*W))
      +(C-z0*W)*((A-z1*U)*(B-z2*V)-(A-z2*U)*(B-z1*V)) = 0 := by ring
  rw [hb0,hb1,hb2,hc0,hc1,hc2] at he
  have hp : ((A-z0*U)*(A-z1*U)*(A-z2*U))*((s1-s0)*(t2-t0)-(s2-s0)*(t1-t0)) = 0 := by
    linear_combination -he
  exact (mul_eq_zero.mp hp).resolve_left (mul_ne_zero (mul_ne_zero ha0 ha1) ha2)

end HEE.FoldingAux

namespace HEE.FoldingAux

lemma cubic_coefficients (p : ℝ[X]) (hp : p.natDegree ≤ 3) (hn : p ≠ 0)
    (x y z : ℝ) (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hx : p.eval x = 0) (hy : p.eval y = 0) (hz : p.eval z = 0) :
    p.coeff 3 ≠ 0 ∧
    p.coeff 2 = -p.coeff 3*(x+y+z) ∧
    p.coeff 1 = p.coeff 3*(x*y+x*z+y*z) := by
  classical
  let S : Finset ℝ := {x,y,z}
  have hc : S.card = 3 := by simp [S,hxy,hxz,hyz]
  have hsub : S ⊆ p.roots.toFinset := by
    intro t ht
    simp [S] at ht
    rcases ht with rfl | rfl | rfl
    all_goals exact Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hn).mpr (by assumption))
  have hdeg : 3 ≤ p.natDegree := by
    rw [← hc]
    exact (Finset.card_mono hsub).trans ((Multiset.toFinset_card_le _).trans (Polynomial.card_roots' p))
  have he : p.natDegree = 3 := le_antisymm hp hdeg
  have hcoeff : p.coeff 3 ≠ 0 := by
    rw [← he, Polynomial.coeff_natDegree]
    exact Polynomial.leadingCoeff_ne_zero.mpr hn
  rw [eval_cubic p hp] at hx hy hz
  exact ⟨hcoeff,cubic_vieta _ _ _ _ x y z hxy hxz hyz hx hy hz⟩

end HEE.FoldingAux
namespace HEE.FoldingAux

lemma derivative_at_simple_cubic_root (p : ℝ[X]) (hp : p.natDegree ≤ 3) (hn : p ≠ 0)
    (x y z : ℝ) (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hx : p.eval x = 0) (hy : p.eval y = 0) (hz : p.eval z = 0) :
    p.derivative.eval x ≠ 0 := by
  obtain ⟨ha,hb,hc⟩ := cubic_coefficients p hp hn x y z hxy hxz hyz hx hy hz
  have hdeg : p.derivative.natDegree ≤ 3 := (Polynomial.natDegree_derivative_le p).trans (by omega)
  have h4 : p.coeff 4 = 0 := Polynomial.coeff_eq_zero_of_natDegree_lt (by omega)
  rw [eval_cubic _ hdeg]
  simp only [Polynomial.coeff_derivative, h4, hb,hc]
  norm_num
  have he : (-(p.coeff 3 * (x + y + z)) * 2 * x + p.coeff 3 * (x * y + x * z + y * z) * 1) +
      p.coeff 3 * 3 * x ^ 2 = p.coeff 3 * (x-y)*(x-z) := by ring
  have hprod := mul_ne_zero (mul_ne_zero ha (sub_ne_zero.mpr hxy)) (sub_ne_zero.mpr hxz)
  intro hzero
  apply hprod
  linear_combination hzero

noncomputable def wronskian (p q : ℝ[X]) : ℝ[X] := p.derivative*q-p*q.derivative

lemma wronskian_degree_le (p q : ℝ[X]) (hp : p.natDegree ≤ 3) (hq : q.natDegree ≤ 3) :
    (wronskian p q).natDegree ≤ 4 := by
  have hpd : p.derivative.natDegree ≤ 2 := (Polynomial.natDegree_derivative_le p).trans (by omega)
  have hqd : q.derivative.natDegree ≤ 2 := (Polynomial.natDegree_derivative_le q).trans (by omega)
  have hdeg : (wronskian p q).natDegree ≤ 5 := by
    have h1 := Polynomial.natDegree_mul_le_of_le hpd hq
    have h2 := Polynomial.natDegree_mul_le_of_le hp hqd
    simpa [wronskian] using Polynomial.natDegree_sub_le_of_le h1 h2
  have hp4 : p.coeff 4 = 0 := Polynomial.coeff_eq_zero_of_natDegree_lt (by omega)
  have hp5 : p.coeff 5 = 0 := Polynomial.coeff_eq_zero_of_natDegree_lt (by omega)
  have hp6 : p.coeff 6 = 0 := Polynomial.coeff_eq_zero_of_natDegree_lt (by omega)
  have hq4 : q.coeff 4 = 0 := Polynomial.coeff_eq_zero_of_natDegree_lt (by omega)
  have hq5 : q.coeff 5 = 0 := Polynomial.coeff_eq_zero_of_natDegree_lt (by omega)
  have hq6 : q.coeff 6 = 0 := Polynomial.coeff_eq_zero_of_natDegree_lt (by omega)
  have h5 : (wronskian p q).coeff 5 = 0 := by
    simp only [wronskian, Polynomial.coeff_sub, Polynomial.coeff_mul,
      Finset.Nat.sum_antidiagonal_eq_sum_range_succ_mk, Finset.sum_range_succ, Polynomial.coeff_derivative]
    norm_num [hp4,hp5,hp6,hq4,hq5,hq6]
    ring
  by_contra hh
  have he : (wronskian p q).natDegree = 5 := by omega
  have hn : wronskian p q ≠ 0 := by
    intro hz
    simp [hz] at he
  have hne : (wronskian p q).coeff 5 ≠ 0 := by
    rw [← he, Polynomial.coeff_natDegree]
    exact Polynomial.leadingCoeff_ne_zero.mpr hn
  exact hne h5

lemma wronskian_nonzero_of_fiber (p q : ℝ[X]) (hp : p.natDegree ≤ 3) (hq : q.natDegree ≤ 3)
    (v x y z : ℝ) (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hqn : q.eval x ≠ 0)
    (hne : p - Polynomial.C v*q ≠ 0)
    (hx : (p - Polynomial.C v*q).eval x = 0)
    (hy : (p - Polynomial.C v*q).eval y = 0)
    (hz : (p - Polynomial.C v*q).eval z = 0) :
    wronskian p q ≠ 0 := by
  let f := p - Polynomial.C v*q
  have hD : f.natDegree ≤ 3 := by
    have h1 := (Polynomial.natDegree_C_mul_le v q).trans hq
    simpa [f] using Polynomial.natDegree_sub_le_of_le hp h1
  have hd := derivative_at_simple_cubic_root f hD hne x y z hxy hxz hyz hx hy hz
  have hz0 : p.eval x = v*q.eval x := by
    simpa [Polynomial.eval_sub, Polynomial.eval_mul, Polynomial.eval_C, sub_eq_zero] using hx
  have he : (wronskian p q).eval x = f.derivative.eval x * q.eval x := by
    simp only [wronskian, f, Polynomial.eval_sub, Polynomial.eval_mul, Polynomial.eval_C,
      Polynomial.derivative_sub, Polynomial.derivative_mul, Polynomial.derivative_C,
      zero_mul, zero_add, hz0]
    ring
  intro h0
  have h := mul_ne_zero hd hqn
  rw [← he,h0,Polynomial.eval_zero] at h
  exact h rfl

lemma ratio_hasDerivAt (p q : ℝ[X]) (x : ℝ) (hq : q.eval x ≠ 0) :
    HasDerivAt (fun t => p.eval t / q.eval t)
      ((wronskian p q).eval x / (q.eval x)^2) x := by
  have h := (p.hasDerivAt x).div (q.hasDerivAt x) hq
  change HasDerivAt ((fun t => p.eval t) / (fun t => q.eval t))
    ((wronskian p q).eval x / (q.eval x)^2) x
  rw [wronskian, Polynomial.eval_sub, Polynomial.eval_mul, Polynomial.eval_mul]
  exact h

end HEE.FoldingAux

namespace HEE.FoldingAux

open Set
lemma ratio_strict_mono_or_anti (p q : ℝ[X]) (a b : ℝ)
    (hq : ∀ x ∈ Ioo a b, q.eval x ≠ 0)
    (hW : ∀ x ∈ Ioo a b, (wronskian p q).eval x ≠ 0) :
    StrictMonoOn (fun t => p.eval t / q.eval t) (Ioo a b) ∨
    StrictAntiOn (fun t => p.eval t / q.eval t) (Ioo a b) := by
  have hcont : ContinuousOn (fun t => p.eval t / q.eval t) (Ioo a b) :=
    p.continuousOn.div q.continuousOn hq
  by_cases hpos : ∃ x ∈ Ioo a b, 0 < (wronskian p q).eval x
  · obtain ⟨x,hx,hxpos⟩ := hpos
    have hall : ∀ y ∈ Ioo a b, 0 < (wronskian p q).eval y := by
      intro y hy
      by_contra hh
      have hnonpos : (wronskian p q).eval y ≤ 0 := le_of_not_gt hh
      have hmem := isPreconnected_Ioo.intermediate_value hy hx (wronskian p q).continuousOn
          (show (0:ℝ) ∈ Icc ((wronskian p q).eval y) ((wronskian p q).eval x) from ⟨hnonpos,hxpos.le⟩)
      obtain ⟨z,hz,hval⟩ := hmem
      exact hW z hz hval
    left
    apply strictMonoOn_of_deriv_pos (convex_Ioo a b) hcont
    intro y hy
    have hy' : y ∈ Ioo a b := interior_subset hy
    rw [(ratio_hasDerivAt p q y (hq y hy')).deriv]
    exact div_pos (hall y hy') (sq_pos_of_ne_zero (hq y hy'))
  · right
    have hall : ∀ y ∈ Ioo a b, (wronskian p q).eval y < 0 := by
      intro y hy
      have hnonpos : (wronskian p q).eval y ≤ 0 := by
        by_contra hbad
        exact hpos ⟨y,hy,lt_of_not_ge hbad⟩
      exact lt_of_le_of_ne hnonpos (hW y hy)
    apply strictAntiOn_of_deriv_neg (convex_Ioo a b) hcont
    intro y hy
    have hy' : y ∈ Ioo a b := interior_subset hy
    rw [(ratio_hasDerivAt p q y (hq y hy')).deriv]
    exact div_neg_of_neg_of_pos (hall y hy') (sq_pos_of_ne_zero (hq y hy'))

end HEE.FoldingAux

namespace HEE.FoldingAux
open Set

lemma cubic_eval_factor (p : ℝ[X]) (hp : p.natDegree ≤ 3) (hn : p ≠ 0)
    (x y z : ℝ) (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hx : p.eval x = 0) (hy : p.eval y = 0) (hz : p.eval z = 0) (t : ℝ) :
    p.eval t = p.coeff 3*(t-x)*(t-y)*(t-z) := by
  obtain ⟨_,hb,hc⟩ := cubic_coefficients p hp hn x y z hxy hxz hyz hx hy hz
  rw [eval_cubic p hp] at hx ⊢
  rw [hb,hc] at hx ⊢
  linear_combination hx

lemma product_outside_pos (a b x : ℝ) (hab : a < b)
    (hx : x < a ∨ b < x) : 0 < (a-x)*(b-x) := by
  rcases hx with hx | hx
  · exact mul_pos (by linarith) (by linarith)
  · exact mul_pos_of_neg_of_neg (by linarith) (by linarith)

lemma gap_opposite_signs (p : ℝ[X]) (hp : p.natDegree ≤ 3) (hn : p ≠ 0)
    (x y z a b : ℝ) (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hx : p.eval x = 0) (hy : p.eval y = 0) (hz : p.eval z = 0)
    (hax : a < x) (hxb : x < b) (hyout : y < a ∨ b < y)
    (hzout : z < a ∨ b < z) :
    p.eval a * p.eval b < 0 := by
  have hA := (cubic_coefficients p hp hn x y z hxy hxz hyz hx hy hz).1
  rw [cubic_eval_factor p hp hn x y z hxy hxz hyz hx hy hz a,
    cubic_eval_factor p hp hn x y z hxy hxz hyz hx hy hz b]
  have hPx : (a-x)*(b-x) < 0 := mul_neg_of_neg_of_pos (by linarith) (by linarith)
  have hPy := product_outside_pos a b y (lt_trans hax hxb) hyout
  have hPz := product_outside_pos a b z (lt_trans hax hxb) hzout
  have hP := mul_neg_of_neg_of_pos (mul_neg_of_neg_of_pos
      (mul_neg_of_pos_of_neg (sq_pos_of_ne_zero hA) hPx) hPy) hPz
  convert hP using 1
  ring

lemma linear_no_cross_sign (A B v w : ℝ)
    (h : ∀ u ∈ uIcc v w, A-u*B ≠ 0) :
    0 < (A-v*B)*(A-w*B) := by
  have hv := h v left_mem_uIcc
  have hw := h w right_mem_uIcc
  rcases lt_or_gt_of_ne hv with hv' | hv'
  · have hw' : A-w*B < 0 := by
      by_contra nh
      have hwpos : 0 < A-w*B := lt_of_le_of_ne (le_of_not_gt nh) (Ne.symm hw)
      have hcont : ContinuousOn (fun u : ℝ => A-u*B) (uIcc v w) := by fun_prop
      have hmem := (isPreconnected_Icc.intermediate_value
        (show v ∈ uIcc v w from left_mem_uIcc)
        (show w ∈ uIcc v w from right_mem_uIcc) hcont)
        (show (0:ℝ) ∈ Icc (A-v*B) (A-w*B) from ⟨hv'.le,hwpos.le⟩)
      obtain ⟨z,hz,hzero⟩ := hmem
      exact h z hz hzero
    exact mul_pos_of_neg_of_neg hv' hw'
  · have hw' : 0 < A-w*B := by
      by_contra nh
      have hwneg : A-w*B < 0 := lt_of_le_of_ne (le_of_not_gt nh) hw
      have hcont : ContinuousOn (fun u : ℝ => A-u*B) (uIcc v w) := by fun_prop
      have hmem := (isPreconnected_Icc.intermediate_value
        (show w ∈ uIcc v w from right_mem_uIcc)
        (show v ∈ uIcc v w from left_mem_uIcc) hcont)
        (show (0:ℝ) ∈ Icc (A-w*B) (A-v*B) from ⟨hwneg.le,hv'.le⟩)
      obtain ⟨z,hz,hzero⟩ := hmem
      exact h z hz hzero
    exact mul_pos hv' hw'

lemma transfer_root_between_levels (p q : ℝ[X]) (v w a b : ℝ) (hab : a < b)
    (hOpp : (p.eval a-v*q.eval a)*(p.eval b-v*q.eval b) < 0)
    (ha : ∀ u ∈ uIcc v w, p.eval a-u*q.eval a ≠ 0)
    (hb : ∀ u ∈ uIcc v w, p.eval b-u*q.eval b ≠ 0) :
    ∃ t ∈ Ioo a b, (p - Polynomial.C w*q).eval t = 0 := by
  have ha' := linear_no_cross_sign (p.eval a) (q.eval a) v w ha
  have hb' := linear_no_cross_sign (p.eval b) (q.eval b) v w hb
  have hcont : ContinuousOn (fun t => (p-Polynomial.C w*q).eval t) (Icc a b) :=
    (p-Polynomial.C w*q).continuousOn
  rcases mul_neg_iff.mp hOpp with ⟨hva,hvb⟩ | ⟨hva,hvb⟩
  · rcases mul_pos_iff.mp ha' with ⟨_,hwa⟩ | ⟨hn,_⟩
    · rcases mul_pos_iff.mp hb' with ⟨hp,_⟩ | ⟨_,hwb⟩
      · linarith
      · have hh := intermediate_value_Ioo' hab.le hcont
          (show (0:ℝ) ∈ Ioo ((p-Polynomial.C w*q).eval b) ((p-Polynomial.C w*q).eval a) from
            ⟨by simpa using hwb,by simpa using hwa⟩)
        exact hh
    · linarith
  · rcases mul_pos_iff.mp ha' with ⟨hp,_⟩ | ⟨_,hwa⟩
    · linarith
    · rcases mul_pos_iff.mp hb' with ⟨_,hwb⟩ | ⟨hn,_⟩
      · have hh := intermediate_value_Ioo hab.le hcont
          (show (0:ℝ) ∈ Ioo ((p-Polynomial.C w*q).eval a) ((p-Polynomial.C w*q).eval b) from
            ⟨by simpa using hwa,by simpa using hwb⟩)
        exact hh
      · linarith

end HEE.FoldingAux
open scoped BigOperators
open Set
namespace HEE.FoldingAux

noncomputable def bandRank (C : Finset ℝ) (v : ℝ) : ℕ := by
  classical
  exact (C.filter fun c => c < v).card

lemma bandRank_le (C : Finset ℝ) (v : ℝ) : bandRank C v ≤ C.card := by
  classical
  exact Finset.card_le_card (Finset.filter_subset _ _)

lemma same_band_no_cut (C : Finset ℝ) (v w : ℝ) (hv : v ∉ C) (hw : w ∉ C)
    (h : bandRank C v = bandRank C w) :
    ∀ u ∈ uIcc v w, u ∉ C := by
  classical
  wlog hvw : v ≤ w generalizing v w
  · intro u hu
    exact this w v hw hv h.symm (le_of_not_ge hvw) u (by simpa [uIcc_comm] using hu)
  have hsub : C.filter (fun c => c < v) ⊆ C.filter (fun c => c < w) := by
    intro x hx
    exact Finset.mem_filter.mpr ⟨(Finset.mem_filter.mp hx).1,
      lt_of_lt_of_le (Finset.mem_filter.mp hx).2 hvw⟩
  have he : C.filter (fun c => c < v) = C.filter (fun c => c < w) := by
    exact Finset.eq_of_subset_of_card_le hsub (by simpa [bandRank] using h.symm.le)
  intro u hu huC
  rw [uIcc_of_le hvw] at hu
  have huv : ¬ u < v := not_lt_of_ge hu.1
  have huw : u < w := lt_of_le_of_ne hu.2 (fun hEq => hw (hEq ▸ huC))
  have hmem : u ∈ C.filter (fun c => c < w) := Finset.mem_filter.mpr ⟨huC,huw⟩
  rw [← he] at hmem
  exact huv (Finset.mem_filter.mp hmem).2

lemma long_band (C S : Finset ℝ) (hc : C.card ≤ 7) (hs : 999991 ≤ S.card) :
    ∃ b : ℕ, 124999 ≤ (S.filter (fun v => bandRank C v = b)).card := by
  classical
  by_contra h
  push Not at h
  let T := S.image (bandRank C)
  have ht : T ⊆ Finset.range 8 := by
    intro b hb
    obtain ⟨v,_,rfl⟩ := Finset.mem_image.mp hb
    exact Finset.mem_range.mpr (by have := bandRank_le C v; omega)
  have hT : T.card ≤ 8 := by simpa using Finset.card_le_card ht
  have he : S.card = ∑ b ∈ T, (S.filter (fun v => bandRank C v = b)).card :=
    Finset.card_eq_sum_card_image _ _
  have hbnd : S.card ≤ 124998*T.card := by
    rw [he]
    calc
      _ ≤ ∑ _ ∈ T, (124998:ℕ) := Finset.sum_le_sum fun b _ => by have := h b; omega
      _ = 124998*T.card := by simp [Nat.mul_comm]
  omega

lemma exists_gap (B : Finset ℝ) (lo hi x : ℝ)
    (hlo : lo ∈ B) (hhi : hi ∈ B) (hlx : lo < x) (hxh : x < hi) (hx : x ∉ B) :
    ∃ a ∈ B, ∃ b ∈ B, a < x ∧ x < b ∧ ∀ t ∈ Ioo a b, t ∉ B := by
  classical
  have hl : (B.filter fun y => y < x).Nonempty := ⟨lo,Finset.mem_filter.mpr ⟨hlo,hlx⟩⟩
  have hr : (B.filter fun y => x < y).Nonempty := ⟨hi,Finset.mem_filter.mpr ⟨hhi,hxh⟩⟩
  let a := (B.filter fun y => y < x).max' hl
  let b := (B.filter fun y => x < y).min' hr
  have ha := Finset.mem_filter.mp (Finset.max'_mem _ hl)
  have hb := Finset.mem_filter.mp (Finset.min'_mem _ hr)
  refine ⟨a,ha.1,b,hb.1,ha.2,hb.2,?_⟩
  intro t ht htB
  have hne : t ≠ x := fun h => hx (h ▸ htB)
  rcases lt_or_gt_of_ne hne with hlt | hgt
  · have hm : t ∈ B.filter (fun y => y < x) := Finset.mem_filter.mpr ⟨htB,hlt⟩
    have hle : t ≤ a := Finset.le_max' _ _ hm
    exact (not_lt_of_ge hle) ht.1
  · have hm : t ∈ B.filter (fun y => x < y) := Finset.mem_filter.mpr ⟨htB,hgt⟩
    have hle : b ≤ t := Finset.min'_le _ _ hm
    exact (not_lt_of_ge hle) ht.2

lemma two_gaps_disjoint_or_same (B : Finset ℝ) (a b c d : ℝ)
    (ha : a ∈ B) (hb : b ∈ B) (hc : c ∈ B) (hd : d ∈ B)
    (_hab : a < b) (_hcd : c < d)
    (hgap1 : ∀ x ∈ Ioo a b, x ∉ B) (hgap2 : ∀ x ∈ Ioo c d, x ∉ B) :
    b ≤ c ∨ d ≤ a ∨ (a = c ∧ b = d) := by
  by_cases hbc : b ≤ c
  · exact Or.inl hbc
  by_cases hda : d ≤ a
  · exact Or.inr (Or.inl hda)
  right; right
  have hac : a = c := by
    by_contra hn
    rcases lt_or_gt_of_ne hn with hlt | hlt
    · exact hgap1 c ⟨hlt,lt_of_not_ge hbc⟩ hc
    · exact hgap2 a ⟨hlt,lt_of_not_ge hda⟩ ha
  have hbd : b = d := by
    by_contra hn
    rcases lt_or_gt_of_ne hn with hlt | hlt
    · exact hgap2 b ⟨by linarith, hlt⟩ hb
    · exact hgap1 d ⟨by linarith, hlt⟩ hd
  exact ⟨hac,hbd⟩

end HEE.FoldingAux

set_option maxHeartbeats 3000000

namespace HEE.FoldingAux

lemma mul_abs_bound (x y X Y : ℝ)
    (hx : |x| ≤ X) (hy : |y| ≤ Y) :
    |x*y| ≤ X*Y := by
  rw [abs_mul]
  exact mul_le_mul hx hy (abs_nonneg _) (le_trans (abs_nonneg _) hx)

lemma det_perturbation
    (a b c d e f g h : ℝ)
    (ha : |a| ≤ 180000) (hb : |b| ≤ 360000)
    (hc : |c| ≤ 1080000000000) (hd : |d| ≤ 2160000000000)
    (he : |e| ≤ 3) (hf : |f| ≤ 3)
    (hg : |g| ≤ 18000003) (hh : |h| ≤ 18000003) :
    |((a+e)*(d+h)-(b+f)*(c+g))-(a*d-b*c)| ≤ 19440109620018 := by
  have h1 := mul_abs_bound a h 180000 18000003 ha hh
  have h2 := mul_abs_bound e d 3 2160000000000 he hd
  have h3 := mul_abs_bound e h 3 18000003 he hh
  have h4 := mul_abs_bound b g 360000 18000003 hb hg
  have h5 := mul_abs_bound f c 3 1080000000000 hf hc
  have h6 := mul_abs_bound f g 3 18000003 hf hg
  rw [show ((a+e)*(d+h)-(b+f)*(c+g))-(a*d-b*c) =
      (a*h+e*d+e*h) - (b*g+f*c+f*g) by ring]
  calc
    |(a*h+e*d+e*h)-(b*g+f*c+f*g)| ≤ |a*h+e*d+e*h|+|b*g+f*c+f*g| :=
      by simpa only [sub_eq_add_neg, abs_neg] using (abs_add_le (a*h+e*d+e*h) (-(b*g+f*c+f*g)))
    _ ≤ (|a*h+e*d|+|e*h|)+(|b*g+f*c|+|f*g|) := by
      exact add_le_add (abs_add_le _ _) (abs_add_le _ _)
    _ ≤ ((|a*h|+|e*d|)+|e*h|)+((|b*g|+|f*c|)+|f*g|) := by
      exact add_le_add (add_le_add (abs_add_le (a*h) (e*d)) le_rfl) (add_le_add (abs_add_le (b*g) (f*c)) le_rfl)
    _ ≤ ((180000*18000003 + 3*2160000000000) + 3*18000003) +
        ((360000*18000003 + 3*1080000000000) + 3*18000003) :=
      add_le_add (add_le_add (add_le_add h1 h2) h3) (add_le_add (add_le_add h4 h5) h6)
    _ ≤ 19440109620018 := by norm_num

/-- Algebraic obstruction given three approximately equally spaced roots
on each monotone inverse branch, reduced to the ideal Vieta determinant. -/
lemma curvature_impossible
    (u v w e f g h : ℝ)
    (hu1 : 1 ≤ |u|) (hu3 : |u| ≤ 3)
    (hw : 1 ≤ |w|)
    (hc : |v*60000+w*60000^2| ≤ 1080000000000)
    (hd : |2*v*60000+4*w*60000^2| ≤ 2160000000000)
    (he : |e| ≤ 3) (hf : |f| ≤ 3)
    (hg : |g| ≤ 18000003) (hh : |h| ≤ 18000003) :
    (u*60000+e)*(2*v*60000+4*w*60000^2+h) ≠
      (2*u*60000+f)*(v*60000+w*60000^2+g) := by
  have ha : |u*60000| ≤ 180000 := by
    rw [abs_mul]
    norm_num
    linarith
  have hb : |2*u*60000| ≤ 360000 := by
    rw [abs_mul, abs_mul]
    norm_num
    linarith
  have hp := det_perturbation (u*60000) (2*u*60000) (v*60000+w*60000^2)
    (2*v*60000+4*w*60000^2) e f g h ha hb hc hd he hf hg hh
  have hmul : (1:ℝ) ≤ |u| * |w| := by
    have hwu := mul_le_mul hu1 hw (by norm_num : (0:ℝ) ≤ 1) (abs_nonneg u)
    simpa using hwu
  have hi : |u*60000*(2*v*60000+4*w*60000^2) -
      (2*u*60000)*(v*60000+w*60000^2)| ≥ 432000000000000 := by
    rw [show u*60000*(2*v*60000+4*w*60000^2) -
      (2*u*60000)*(v*60000+w*60000^2) = (u*w)*432000000000000 by ring]
    rw [abs_mul, abs_mul]
    norm_num
    nlinarith
  intro hz
  rw [sub_eq_zero.mpr hz, zero_sub, abs_neg] at hp
  linarith

end HEE.FoldingAux


open scoped BigOperators Polynomial
open Set
namespace HEE.FoldingAux

noncomputable def levelIndices {n : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ) (z : Option ℝ) :
    Finset (Fin n) := by classical exact Finset.univ.filter (fun i => projectiveLevel P (r i) = z)

noncomputable def goodFinite (T : Finset (Option ℝ)) (c : Option ℝ → ℕ) : Finset ℝ := by
  classical exact T.eraseNone.filter fun z => c (some z) = 3

noncomputable def badFinite (T : Finset (Option ℝ)) (c : Option ℝ → ℕ) : Finset ℝ := by
  classical exact T.eraseNone.filter fun z => c (some z) < 3

lemma good_bad_counts (T : Finset (Option ℝ)) (c : Option ℝ → ℕ)
    (D : ℕ) (hT : T.card = D) (hc : ∀ z ∈ T, c z ≤ 3)
    (hb : (T.filter fun z => c z < 3).card ≤ 1) :
    (badFinite T c).card ≤ 1 ∧ D - 2 ≤ (goodFinite T c).card := by
  classical
  have hbsub : (badFinite T c).image some ⊆ T.filter (fun z => c z < 3) := by
    intro z hz
    obtain ⟨y,hy,rfl⟩ := Finset.mem_image.mp hz
    have hy' := Finset.mem_filter.mp hy
    exact Finset.mem_filter.mpr ⟨Finset.mem_eraseNone.mp hy'.1,hy'.2⟩
  have hb' : (badFinite T c).card ≤ 1 := by
    rw [← Finset.card_image_of_injective (badFinite T c) (Option.some_injective ℝ)]
    exact (Finset.card_le_card hbsub).trans hb
  have hpart : (goodFinite T c).card + (badFinite T c).card = T.eraseNone.card := by
    have he : T.eraseNone.filter (fun z => ¬ c (some z) = 3) = badFinite T c := by
      ext z
      simp only [badFinite,Finset.mem_filter]
      constructor
      · rintro ⟨hz,hn⟩
        exact ⟨hz,by have := hc (some z) (Finset.mem_eraseNone.mp hz); omega⟩
      · rintro ⟨hz,hn⟩
        exact ⟨hz,by omega⟩
    rw [← he]
    exact Finset.card_filter_add_card_filter_not (fun z => c (some z) = 3)
  have hT' : D-1 ≤ T.eraseNone.card := by
    by_cases hn : none ∈ T
    · rw [Finset.card_eraseNone_of_mem hn, hT]
    · rw [Finset.card_eraseNone_of_notMem hn,hT]
      omega
  exact ⟨hb',by omega⟩

lemma levelIndices_membership {n : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ) (z : Option ℝ) (i : Fin n) :
    i ∈ levelIndices P r z ↔ projectiveLevel P (r i) = z := by
  classical simp [levelIndices]

lemma finite_fiber_triplet {n : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ) (z : ℝ)
    (h : (levelIndices P r (some z)).card = 3) :
    ∃ i j l : Fin n, i ≠ j ∧ i ≠ l ∧ j ≠ l ∧
      levelIndices P r (some z) = {i,j,l} ∧
      ∀ a ∈ ({i,j,l}:Finset (Fin n)), (P 1).eval (r a) ≠ 0 ∧
        (P 0 - Polynomial.C z * P 1).eval (r a) = 0 := by
  classical
  obtain ⟨i,j,l,hij,hil,hjl,he⟩ := Finset.card_eq_three.mp h
  refine ⟨i,j,l,hij,hil,hjl,he,?_⟩
  intro a ha
  rw [← he,levelIndices_membership] at ha
  obtain ⟨h1,h0⟩ := level_some P (r a) z ha
  exact ⟨h1,by simp [h0]⟩

noncomputable def domainCuts (p q : ℝ[X]) (n : ℕ) : Finset ℝ := by
  classical exact (q.roots.toFinset ∪ (wronskian p q).roots.toFinset) ∪ {0,(n:ℝ)}

noncomputable def targetCuts (p q : ℝ[X]) (n : ℕ) (bad : Finset ℝ) : Finset ℝ := by
  classical
  let B : Finset ℝ := (wronskian p q).roots.toFinset ∪ {0,(n:ℝ)}
  exact (B.filter (fun x => q.eval x ≠ 0)).image (fun x => p.eval x / q.eval x) ∪ bad

lemma targetCuts_card (p q : ℝ[X]) (n : ℕ) (bad : Finset ℝ)
    (hp : p.natDegree ≤ 3) (hq : q.natDegree ≤ 3) (hb : bad.card ≤ 1) :
    (targetCuts p q n bad).card ≤ 7 := by
  classical
  let T := (wronskian p q).roots.toFinset ∪ {0,(n:ℝ)}
  have hw : (wronskian p q).roots.toFinset.card ≤ 4 :=
    (Multiset.toFinset_card_le _).trans ((Polynomial.card_roots' _).trans (wronskian_degree_le p q hp hq))
  have hT : T.card ≤ 6 := by
    have h := Finset.card_union_le (wronskian p q).roots.toFinset ({0,(n:ℝ)} : Finset ℝ)
    have h2 : ({0,(n:ℝ)} : Finset ℝ).card ≤ 2 := Finset.card_insert_le _ _
    change ((wronskian p q).roots.toFinset ∪ {0,(n:ℝ)}).card ≤ 6
    omega
  have hI : ((T.filter (fun x => q.eval x ≠ 0)).image (fun x => p.eval x / q.eval x)).card ≤ 6 :=
    (Finset.card_image_le).trans ((Finset.card_filter_le _ _).trans hT)
  have hU := Finset.card_union_le ((T.filter (fun x => q.eval x ≠ 0)).image (fun x => p.eval x / q.eval x)) bad
  change (((T.filter (fun x => q.eval x ≠ 0)).image (fun x => p.eval x / q.eval x)) ∪ bad).card ≤ 7
  omega

lemma noncut_fiber_at_boundary (p q : ℝ[X]) (n : ℕ) (bad : Finset ℝ) (x v : ℝ)
    (hx : x ∈ domainCuts p q n)
    (hv : v ∉ targetCuts p q n bad)
    (hnc : ¬(p.eval x = 0 ∧ q.eval x = 0)) :
    p.eval x - v*q.eval x ≠ 0 := by
  classical
  intro h
  have he := sub_eq_zero.mp h
  by_cases hq : q.eval x = 0
  · apply hnc
    simp [hq] at he
    exact ⟨he,hq⟩
  · have hx' : x ∈ (wronskian p q).roots.toFinset ∪ {0,(n:ℝ)} := by
      simp only [domainCuts,Finset.mem_union,Finset.mem_insert,Finset.mem_singleton] at hx ⊢
      rcases hx with (hroot|hw) | hend
      · exact False.elim (hq (Polynomial.isRoot_of_mem_roots (Multiset.mem_toFinset.mp hroot)))
      · exact Or.inl hw
      · exact Or.inr hend
    apply hv
    unfold targetCuts
    apply Finset.mem_union_left
    apply Finset.mem_image.mpr
    exact ⟨x,Finset.mem_filter.mpr ⟨hx',hq⟩,(div_eq_iff hq).mpr he⟩

end HEE.FoldingAux

namespace HEE.FoldingAux
open scoped BigOperators Polynomial
open Set

lemma wronskian_eval_ne_zero_of_fiber (p q : ℝ[X]) (hp : p.natDegree ≤ 3) (hq : q.natDegree ≤ 3)
    (v x y z : ℝ) (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hqn : q.eval x ≠ 0)
    (hne : p - Polynomial.C v*q ≠ 0)
    (hx : (p - Polynomial.C v*q).eval x = 0)
    (hy : (p - Polynomial.C v*q).eval y = 0)
    (hz : (p - Polynomial.C v*q).eval z = 0) :
    (wronskian p q).eval x ≠ 0 := by
  let f := p - Polynomial.C v*q
  have hD : f.natDegree ≤ 3 := by
    have h1 := (Polynomial.natDegree_C_mul_le v q).trans hq
    simpa [f] using Polynomial.natDegree_sub_le_of_le hp h1
  have hd := derivative_at_simple_cubic_root f hD hne x y z hxy hxz hyz hx hy hz
  have hz0 : p.eval x = v*q.eval x := by
    simpa [Polynomial.eval_sub, Polynomial.eval_mul, Polynomial.eval_C, sub_eq_zero] using hx
  have he : (wronskian p q).eval x = f.derivative.eval x * q.eval x := by
    simp only [wronskian, f, Polynomial.eval_sub, Polynomial.eval_mul, Polynomial.eval_C,
      Polynomial.derivative_sub, Polynomial.derivative_mul, Polynomial.derivative_C,
      zero_mul, zero_add, hz0]
    ring
  rw [he]
  exact mul_ne_zero hd hqn

lemma fiber_poly_degree (P : Fin 2 → ℝ[X]) (hP : ∀ i, (P i).natDegree ≤ 3) (z : ℝ) :
    (P 0 - Polynomial.C z * P 1).natDegree ≤ 3 := by
  have hC : (Polynomial.C z * P 1).natDegree ≤ 3 := (Polynomial.natDegree_C_mul_le _ _).trans (hP 1)
  simpa using Polynomial.natDegree_sub_le_of_le (hP 0) hC

lemma good_fiber_selected_all_roots {n : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ)
    (hinj : Function.Injective r) (hP : ∀ i, (P i).natDegree ≤ 3)
    (hnc : ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0)
    (z : ℝ) (hg : (levelIndices P r (some z)).card = 3) :
    ∀ t : ℝ, (P 0 - Polynomial.C z * P 1).eval t = 0 →
      ∃ i : Fin n, r i = t ∧ projectiveLevel P (r i) = some z := by
  obtain ⟨i,j,l,hij,hil,hjl,he,hroots⟩ := finite_fiber_triplet P r z hg
  have hi := hroots i (by simp)
  have hj := hroots j (by simp)
  have hl := hroots l (by simp)
  have hr1 : r i ≠ r j := fun h => hij (hinj h)
  have hr2 : r i ≠ r l := fun h => hil (hinj h)
  have hr3 : r j ≠ r l := fun h => hjl (hinj h)
  intro t ht
  let Q := P 0 - Polynomial.C z * P 1
  have hD : Q.natDegree ≤ 3 := fiber_poly_degree P hP z
  have hne : Q ≠ 0 := hnc z
  have hfac := cubic_eval_factor Q hD hne (r i) (r j) (r l) hr1 hr2 hr3 hi.2 hj.2 hl.2 t
  have hlead := (cubic_coefficients Q hD hne (r i) (r j) (r l) hr1 hr2 hr3 hi.2 hj.2 hl.2).1
  change Q.eval t = 0 at ht
  rw [hfac, mul_eq_zero, mul_eq_zero, mul_eq_zero, sub_eq_zero, sub_eq_zero, sub_eq_zero] at ht
  have hx : t = r i ∨ t = r j ∨ t = r l := by tauto
  have hf (a : Fin n) (ha : a ∈ ({i,j,l}:Finset (Fin n))) : projectiveLevel P (r a) = some z := by
    rw [←he, levelIndices_membership] at ha
    exact ha
  rcases hx with h | h | h
  · exact ⟨i,h.symm,hf i (by simp)⟩
  · exact ⟨j,h.symm,hf j (by simp)⟩
  · exact ⟨l,h.symm,hf l (by simp)⟩

lemma gap_ratio_monotone (p q : ℝ[X]) (n : ℕ) (a b : ℝ)
    (hq : q ≠ 0) (hW : wronskian p q ≠ 0)
    (hgap : ∀ x ∈ Ioo a b, x ∉ domainCuts p q n) :
    StrictMonoOn (fun t => p.eval t / q.eval t) (Ioo a b) ∨
    StrictAntiOn (fun t => p.eval t / q.eval t) (Ioo a b) := by
  classical
  apply ratio_strict_mono_or_anti
  · intro x hx hz
    apply hgap x hx
    unfold domainCuts
    exact Finset.mem_union_left _ (Finset.mem_union_left _
      (Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hq).mpr hz)))
  · intro x hx hz
    apply hgap x hx
    unfold domainCuts
    exact Finset.mem_union_left _ (Finset.mem_union_right _
      (Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hW).mpr hz)))

lemma gap_denominator_ne (p q : ℝ[X]) (n : ℕ) (a b x : ℝ)
    (hq : q ≠ 0) (hx : x ∈ Ioo a b)
    (hgap : ∀ t ∈ Ioo a b, t ∉ domainCuts p q n) :
    q.eval x ≠ 0 := by
  classical
  intro hz
  apply hgap x hx
  unfold domainCuts
  exact Finset.mem_union_left _ (Finset.mem_union_left _
    (Multiset.mem_toFinset.mpr ((Polynomial.mem_roots hq).mpr hz)))

lemma distinct_fibers_same_gap_impossible (P : Fin 2 → ℝ[X]) (n : ℕ) (a b x y z : ℝ)
    (hq : P 1 ≠ 0) (hW : wronskian (P 0) (P 1) ≠ 0)
    (hgap : ∀ t ∈ Ioo a b, t ∉ domainCuts (P 0) (P 1) n)
    (hx : x ∈ Ioo a b) (hy : y ∈ Ioo a b)
    (hlevelx : projectiveLevel P x = some z) (hlevely : projectiveLevel P y = some z) :
    x = y := by
  obtain ⟨hx1,hx0⟩ := level_some P x z hlevelx
  obtain ⟨hy1,hy0⟩ := level_some P y z hlevely
  have hxratio := (div_eq_iff hx1).mpr hx0
  have hyratio := (div_eq_iff hy1).mpr hy0
  have he : (P 0).eval x / (P 1).eval x = (P 0).eval y / (P 1).eval y := hxratio.trans hyratio.symm
  rcases gap_ratio_monotone (P 0) (P 1) n a b hq hW hgap with h | h
  · exact h.injOn hx hy he
  · exact h.injOn hx hy he

end HEE.FoldingAux

namespace HEE.FoldingAux
open scoped BigOperators Polynomial
open Set

lemma ratio_level_of_qroot (P : Fin 2 → ℝ[X]) (t v : ℝ)
    (hq : (P 1).eval t ≠ 0) (h : (P 0 - Polynomial.C v * P 1).eval t = 0) :
    projectiveLevel P t = some v := by
  classical
  simp only [Polynomial.eval_sub, Polynomial.eval_mul, Polynomial.eval_C, sub_eq_zero] at h
  simp [projectiveLevel,hq,(div_eq_iff hq).mpr h]

lemma boundary_avoid (P : Fin 2 → ℝ[X]) (n : ℕ) (bad : Finset ℝ)
    (hC : ¬ ∃ t : ℝ, ∀ i, (P i).eval t = 0)
    (a : ℝ) (ha : a ∈ domainCuts (P 0) (P 1) n)
    (v : ℝ) (hv : v ∉ targetCuts (P 0) (P 1) n bad) :
    (P 0 - Polynomial.C v * P 1).eval a ≠ 0 := by
  have hn : ¬ ((P 0).eval a = 0 ∧ (P 1).eval a = 0) := by
    intro ⟨h0,h1⟩
    apply hC
    refine ⟨a,?_⟩
    intro i
    fin_cases i <;> assumption
  simpa [Polynomial.eval_sub,Polynomial.eval_mul,Polynomial.eval_C] using
    noncut_fiber_at_boundary (P 0) (P 1) n bad a v ha hv hn

lemma transfer_good_gap {n : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ)
    (hinj : Function.Injective r) (hP : ∀ i, (P i).natDegree ≤ 3)
    (hnc : P 1 ≠ 0 ∧ ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0)
    (hW : wronskian (P 0) (P 1) ≠ 0)
    (hC : ¬ ∃ t : ℝ, ∀ i, (P i).eval t = 0)
    (bad : Finset ℝ) (a b v w x y z : ℝ)
    (ha : a ∈ domainCuts (P 0) (P 1) n) (hb : b ∈ domainCuts (P 0) (P 1) n)
    (hgap : ∀ t ∈ Ioo a b, t ∉ domainCuts (P 0) (P 1) n)
    (hx : x ∈ Ioo a b)
    (hxy : x ≠ y) (hxz : x ≠ z) (hyz : y ≠ z)
    (hlx : projectiveLevel P x = some v)
    (hly : projectiveLevel P y = some v)
    (hlz : projectiveLevel P z = some v)
    (hband : ∀ t ∈ uIcc v w, t ∉ targetCuts (P 0) (P 1) n bad)
    (hw : (levelIndices P r (some w)).card = 3) :
    ∃ i : Fin n, r i ∈ Ioo a b ∧ projectiveLevel P (r i) = some w := by
  have hv : v ∉ targetCuts (P 0) (P 1) n bad := hband v left_mem_uIcc
  have qroot (t : ℝ) (ht : projectiveLevel P t = some v) :
      (P 0 - Polynomial.C v * P 1).eval t = 0 := by
    obtain ⟨_,h0⟩ := level_some P t v ht
    simp [h0]
  have hqa := boundary_avoid P n bad hC a ha v hv
  have hqb := boundary_avoid P n bad hC b hb v hv
  have hout (t : ℝ) (htx : x ≠ t) (ht : projectiveLevel P t = some v) :
      t < a ∨ b < t := by
    have hta : t ≠ a := fun he => hqa (he ▸ qroot t ht)
    have htb : t ≠ b := fun he => hqb (he ▸ qroot t ht)
    by_contra hh
    push Not at hh
    have htgap : t ∈ Ioo a b :=
      ⟨lt_of_le_of_ne hh.1 (Ne.symm hta), lt_of_le_of_ne hh.2 htb⟩
    exact htx (distinct_fibers_same_gap_impossible P n a b x t v hnc.1 hW hgap hx htgap hlx ht)
  have hop := gap_opposite_signs (P 0 - Polynomial.C v*P 1)
      (fiber_poly_degree P hP v) (hnc.2 v) x y z a b hxy hxz hyz
      (qroot x hlx) (qroot y hly) (qroot z hlz) hx.1 hx.2 (hout y hxy hly) (hout z hxz hlz)
  have hae (u : ℝ) (hu : u ∈ uIcc v w) : (P 0).eval a - u*(P 1).eval a ≠ 0 := by
    simpa using boundary_avoid P n bad hC a ha u (hband u hu)
  have hbe (u : ℝ) (hu : u ∈ uIcc v w) : (P 0).eval b - u*(P 1).eval b ≠ 0 := by
    simpa using boundary_avoid P n bad hC b hb u (hband u hu)
  obtain ⟨t,ht,htr⟩ := transfer_root_between_levels (P 0) (P 1) v w a b
    (lt_trans hx.1 hx.2) (by simpa using hop) hae hbe
  obtain ⟨i,hir,hil⟩ := good_fiber_selected_all_roots P r hinj hP hnc.2 w hw t htr
  exact ⟨i,hir.symm ▸ ht,hil⟩

end HEE.FoldingAux

namespace HEE.FoldingAux
open scoped BigOperators Polynomial
open Set

lemma bandRank_mono (C : Finset ℝ) : Monotone (bandRank C) := by
  classical
  intro v w h
  exact Finset.card_le_card (fun x hx => Finset.mem_filter.mpr
    ⟨(Finset.mem_filter.mp hx).1,lt_of_lt_of_le (Finset.mem_filter.mp hx).2 h⟩)

noncomputable def bandLevels (T : Finset (Option ℝ)) (c : Option ℝ → ℕ)
    (C : Finset ℝ) (b : ℕ) : Finset ℝ := by
  classical exact ((goodFinite T c) \ C).filter (fun v => bandRank C v = b)

lemma bandLevels_mem (T : Finset (Option ℝ)) (c : Option ℝ → ℕ) (C : Finset ℝ)
    (b : ℕ) (z : ℝ) :
    z ∈ bandLevels T c C b ↔ some z ∈ T ∧ c (some z) = 3 ∧ z ∉ C ∧ bandRank C z = b := by
  classical
  simp [bandLevels,goodFinite,and_assoc]

lemma between_in_band (T : Finset (Option ℝ)) (c : Option ℝ → ℕ) (C : Finset ℝ) (b : ℕ)
    (hcap : ∀ z ∈ T, c z ≤ 3) (hbad : badFinite T c ⊆ C)
    (v w z : ℝ) (hv : v ∈ bandLevels T c C b) (hw : w ∈ bandLevels T c C b)
    (hz : some z ∈ T) (hvz : v < z) (hzw : z < w) :
    z ∈ bandLevels T c C b := by
  classical
  obtain ⟨_,_,hvC,hvr⟩ := (bandLevels_mem T c C b v).mp hv
  obtain ⟨_,_,hwC,hwr⟩ := (bandLevels_mem T c C b w).mp hw
  have hr := hvr.trans hwr.symm
  have hzC : z ∉ C := same_band_no_cut C v w hvC hwC hr z
    (by rw [uIcc_of_le (lt_trans hvz hzw).le]; exact ⟨hvz.le,hzw.le⟩)
  have hcg : c (some z) = 3 := by
    have hc' := hcap (some z) hz
    by_contra hn
    have hbadz : z ∈ badFinite T c := by
      apply Finset.mem_filter.mpr
      exact ⟨Finset.mem_eraseNone.mpr hz,by omega⟩
    exact hzC (hbad hbadz)
  have hr1 := bandRank_mono C hvz.le
  have hr2 := bandRank_mono C hzw.le
  have hzr : bandRank C z = b := by omega
  exact (bandLevels_mem T c C b z).mpr ⟨hz,hcg,hzC,hzr⟩

lemma index_roots_strictMono {n : ℕ} (r : Fin n → ℝ)
    (hr : ∀ i : Fin n, ((i : ℕ):ℝ) < r i ∧ r i < ((i : ℕ):ℝ)+1) :
    StrictMono r := by
  intro i j hij
  have hle : ((i : ℕ):ℝ)+1 ≤ ((j : ℕ):ℝ) := by exact_mod_cast Nat.succ_le_of_lt hij
  exact lt_trans (hr i).2 (lt_of_le_of_lt hle (hr j).1)

lemma adjacent_order_levels {k : ℕ} (S : Finset ℝ) (hk : S.card = k)
    (j : ℕ) (hj : j+1 < k) :
    ¬ ∃ v ∈ S, S.orderEmbOfFin hk ⟨j,by omega⟩ < v ∧ v < S.orderEmbOfFin hk ⟨j+1,hj⟩ := by
  intro ⟨v,hv,h1,h2⟩
  obtain ⟨i,hi⟩ := (show v ∈ Set.range (S.orderEmbOfFin hk) by
    rw [Finset.range_orderEmbOfFin]; exact hv)
  rw [← hi] at h1 h2
  have ha : (⟨j,by omega⟩ : Fin k) < i := (S.orderEmbOfFin hk).lt_iff_lt.mp h1
  have hb : i < (⟨j+1,hj⟩:Fin k) := (S.orderEmbOfFin hk).lt_iff_lt.mp h2
  change j < i.val at ha
  change i.val < j+1 at hb
  omega

end HEE.FoldingAux

namespace HEE.FoldingAux
open Set

lemma branch_affine_indices {n L : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ)
    (hr : StrictMono r) (hq : P 1 ≠ 0) (hW : wronskian (P 0) (P 1) ≠ 0)
    (a b : ℝ) (hgap : ∀ x ∈ Ioo a b, x ∉ domainCuts (P 0) (P 1) n)
    (T : Finset (Option ℝ)) (c : Option ℝ → ℕ) (C : Finset ℝ) (band : ℕ)
    (hT : ∀ i, projectiveLevel P (r i) ∈ T)
    (hcap : ∀ z ∈ T, c z ≤ 3) (hbad : badFinite T c ⊆ C)
    (hS : (bandLevels T c C band).card = L) (hL : 0 < L)
    (idx : Fin L → Fin n)
    (hidxgap : ∀ j, r (idx j) ∈ Ioo a b)
    (hidxlev : ∀ j, projectiveLevel P (r (idx j)) =
      some ((bandLevels T c C band).orderEmbOfFin hS j)) :
    ∃ eps : ℝ, (eps = 1 ∨ eps = -1) ∧
      ∀ j : Fin L, ((idx j : Fin n).val : ℝ) =
        ((idx ⟨0,hL⟩ : Fin n).val : ℝ) + eps*(j.val:ℝ) := by
  let S := bandLevels T c C band
  let lev := S.orderEmbOfFin hS
  let R := fun t : ℝ => (P 0).eval t / (P 1).eval t
  have hratio (j : Fin L) : R (r (idx j)) = lev j := by
    obtain ⟨hn,h0⟩ := level_some P _ _ (hidxlev j)
    exact (div_eq_iff hn).mpr h0
  have hlmem (j : Fin L) : lev j ∈ S := S.orderEmbOfFin_mem hS j
  have hbetween (j : ℕ) (hj : j+1 < L) (i : Fin n)
      (hig : r i ∈ Ioo a b)
      (h1 : lev ⟨j,by omega⟩ < R (r i))
      (h2 : R (r i) < lev ⟨j+1,hj⟩) : False := by
    have hqi := gap_denominator_ne (P 0) (P 1) n a b (r i) hq hig hgap
    have hp : projectiveLevel P (r i) = some (R (r i)) := by
      classical simp [projectiveLevel,hqi,R]
    have hmem := hT i
    rw [hp] at hmem
    have hh := between_in_band T c C band hcap hbad (lev ⟨j,by omega⟩) (lev ⟨j+1,hj⟩)
      (R (r i)) (hlmem _) (hlmem _) hmem h1 h2
    exact adjacent_order_levels S hS j hj ⟨R (r i),hh,h1,h2⟩
  rcases gap_ratio_monotone (P 0) (P 1) n a b hq hW hgap with hm | hm
  · have him : StrictMono idx := by
      intro i j hij
      have hle : lev i < lev j := lev.strictMono hij
      rw [←hratio i,←hratio j] at hle
      exact hr.lt_iff_lt.mp ((hm.lt_iff_lt (hidxgap i) (hidxgap j)).mp hle)
    have hstep (j : ℕ) (hj : j+1 < L) :
        (idx ⟨j+1,hj⟩).val = (idx ⟨j,by omega⟩).val + 1 := by
      let l : Fin L := ⟨j,by omega⟩
      let u : Fin L := ⟨j+1,hj⟩
      have hlt : idx l < idx u := him (show l<u from by change j<j+1; omega)
      change (idx l).val < (idx u).val at hlt
      by_contra hn
      have hmidv : (idx l).val+1 < (idx u).val := by
        change (idx u).val ≠ (idx l).val+1 at hn
        omega
      let mid : Fin n := ⟨(idx l).val+1, lt_trans hmidv (idx u).isLt⟩
      have hm1 : idx l < mid := by change (idx l).val < (idx l).val+1; omega
      have hm2 : mid < idx u := hmidv
      have hr1 := hr hm1
      have hr2 := hr hm2
      have hg : r mid ∈ Ioo a b :=
        ⟨lt_trans (hidxgap l).1 hr1, lt_trans hr2 (hidxgap u).2⟩
      have h1 := hm (hidxgap l) hg hr1
      have h2 := hm hg (hidxgap u) hr2
      change R (r (idx l)) < R (r mid) at h1
      change R (r mid) < R (r (idx u)) at h2
      rw [hratio l] at h1
      rw [hratio u] at h2
      exact hbetween j hj mid hg h1 h2
    have hnat (j : ℕ) (hj : j < L) :
        (idx ⟨j,hj⟩).val = (idx ⟨0,hL⟩).val+j := by
      induction j with
      | zero => simp
      | succ j ih =>
        have hh := hstep j hj
        rw [ih (by omega)] at hh
        exact hh
    refine ⟨1,Or.inl rfl,?_⟩
    intro j
    have h := hnat j.val j.isLt
    simpa using congrArg (fun x : ℕ => (x:ℝ)) h
  · have him : StrictAnti idx := by
      intro i j hij
      have hle : lev i < lev j := lev.strictMono hij
      rw [←hratio i,←hratio j] at hle
      exact hr.lt_iff_lt.mp ((hm.lt_iff_gt (hidxgap i) (hidxgap j)).mp hle)
    have hstep (j : ℕ) (hj : j+1 < L) :
        (idx ⟨j,by omega⟩).val = (idx ⟨j+1,hj⟩).val+1 := by
      let l : Fin L := ⟨j,by omega⟩
      let u : Fin L := ⟨j+1,hj⟩
      have hlt : idx u < idx l := him (show l<u from by change j<j+1; omega)
      change (idx u).val < (idx l).val at hlt
      by_contra hn
      have hmidv : (idx u).val+1 < (idx l).val := by
        change (idx l).val ≠ (idx u).val+1 at hn
        omega
      let mid : Fin n := ⟨(idx u).val+1,lt_trans hmidv (idx l).isLt⟩
      have hm1 : idx u < mid := by change (idx u).val < (idx u).val+1; omega
      have hm2 : mid < idx l := hmidv
      have hr1 := hr hm1
      have hr2 := hr hm2
      have hg : r mid ∈ Ioo a b :=
        ⟨lt_trans (hidxgap u).1 hr1,lt_trans hr2 (hidxgap l).2⟩
      have h2 := hm (hidxgap u) hg hr1
      have h1 := hm hg (hidxgap l) hr2
      change R (r mid) < R (r (idx u)) at h2
      change R (r (idx l)) < R (r mid) at h1
      rw [hratio l] at h1
      rw [hratio u] at h2
      exact hbetween j hj mid hg h1 h2
    have hnat (j : ℕ) (hj : j < L) :
        (idx ⟨0,hL⟩).val = (idx ⟨j,hj⟩).val+j := by
      induction j with
      | zero => simp
      | succ j ih =>
        have hh := hstep j hj
        have hi := ih (by omega)
        omega
    refine ⟨-1,Or.inr rfl,?_⟩
    intro j
    have h := hnat j.val j.isLt
    have h' := congrArg (fun x : ℕ => (x:ℝ)) h
    push_cast at h'
    linarith

end HEE.FoldingAux

namespace HEE.FoldingAux
open scoped BigOperators Polynomial
open Set

lemma chosen_root_gap (p q : ℝ[X]) (n : ℕ) (x : ℝ)
    (hx0 : 0 < x) (hxn : x < n)
    (hq : q.eval x ≠ 0) (hW : (wronskian p q).eval x ≠ 0) :
    ∃ a ∈ domainCuts p q n, ∃ b ∈ domainCuts p q n,
      x ∈ Ioo a b ∧ ∀ t ∈ Ioo a b, t ∉ domainCuts p q n := by
  classical
  let B := domainCuts p q n
  have hlo : (0:ℝ) ∈ B := by simp [B,domainCuts]
  have hhi : (n:ℝ) ∈ B := by simp [B,domainCuts]
  have hx : x ∉ B := by
    intro he
    simp only [B,domainCuts,Finset.mem_union,Finset.mem_insert,Finset.mem_singleton] at he
    rcases he with (hq0|hw0) | he0 | hen
    · exact hq (Polynomial.isRoot_of_mem_roots (Multiset.mem_toFinset.mp hq0))
    · exact hW (Polynomial.isRoot_of_mem_roots (Multiset.mem_toFinset.mp hw0))
    · linarith
    · linarith
  obtain ⟨a,ha,b,hb,hax,hxb,hgap⟩ := exists_gap B 0 n x hlo hhi hx0 hxn hx
  exact ⟨a,ha,b,hb,⟨hax,hxb⟩,hgap⟩

lemma disjoint_gaps_of_reference (P : Fin 2 → ℝ[X]) (n : ℕ)
    (a b c d x y v : ℝ)
    (hq : P 1 ≠ 0) (hW : wronskian (P 0) (P 1) ≠ 0)
    (ha : a ∈ domainCuts (P 0) (P 1) n) (hb : b ∈ domainCuts (P 0) (P 1) n)
    (hc : c ∈ domainCuts (P 0) (P 1) n) (hd : d ∈ domainCuts (P 0) (P 1) n)
    (hgap1 : ∀ t ∈ Ioo a b, t ∉ domainCuts (P 0) (P 1) n)
    (hgap2 : ∀ t ∈ Ioo c d, t ∉ domainCuts (P 0) (P 1) n)
    (hx : x ∈ Ioo a b) (hy : y ∈ Ioo c d) (hxy : x ≠ y)
    (hlx : projectiveLevel P x = some v) (hly : projectiveLevel P y = some v) :
    ∀ t, t ∈ Ioo a b → t ∈ Ioo c d → False := by
  rcases two_gaps_disjoint_or_same (domainCuts (P 0) (P 1) n) a b c d ha hb hc hd
      (lt_trans hx.1 hx.2) (lt_trans hy.1 hy.2) hgap1 hgap2 with h | h | ⟨h1,h2⟩
  · intro t ht1 ht2
    linarith [ht1.2,ht2.1]
  · intro t ht1 ht2
    linarith [ht1.1,ht2.2]
  · subst c
    subst d
    exact False.elim (hxy (distinct_fibers_same_gap_impossible P n a b x y v hq hW hgap1 hx hy hlx hly))

lemma indexed_fiber_cap {n : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ)
    (hinj : Function.Injective r) (hP : ∀ i, (P i).natDegree ≤ 3)
    (hnc : P 1 ≠ 0 ∧ ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0)
    (z : Option ℝ) : (levelIndices P r z).card ≤ 3 := by
  classical
  let S := Finset.univ.image r
  have hmap : (levelIndices P r z).image r = S.filter (fun t => projectiveLevel P t = z) := by
    ext t
    simp only [levelIndices,S,Finset.mem_filter,Finset.mem_image,Finset.mem_univ,true_and]
    constructor
    · rintro ⟨i, hzi, rfl⟩
      exact ⟨⟨i,rfl⟩,hzi⟩
    · rintro ⟨⟨i,rfl⟩,hzi⟩
      exact ⟨i,hzi,rfl⟩
  rw [← Finset.card_image_of_injective (levelIndices P r z) hinj,hmap]
  exact fiber_cap P hP hnc S z

end HEE.FoldingAux

namespace HEE.FoldingAux
open scoped BigOperators Polynomial
open Set

structure TripleRun (n : ℕ) (P : Fin 2 → ℝ[X]) where
  r : Fin n → ℝ
  bounds : ∀ i : Fin n, ((i : ℕ):ℝ) < r i ∧ r i < ((i : ℕ):ℝ)+1
  rinj : Function.Injective r
  L : ℕ
  large : 124999 ≤ L
  lev : Fin L → ℝ
  idx : Fin 3 → Fin L → Fin n
  separate : ∀ j, Function.Injective (fun s => idx s j)
  sameLevel : ∀ s j, projectiveLevel P (r (idx s j)) = some (lev j)
  eps : Fin 3 → ℝ
  sign : ∀ s, eps s = 1 ∨ eps s = -1
  affine : ∀ s j, ((idx s j).val : ℝ) =
    ((idx s ⟨0,by omega⟩).val : ℝ) + eps s * (j.val : ℝ)

lemma package_run {n L : ℕ} (P : Fin 2 → ℝ[X]) (r : Fin n → ℝ)
    (hroot : ∀ i : Fin n, ((i:ℕ):ℝ) < r i ∧ r i < ((i:ℕ):ℝ)+1)
    (hinj : Function.Injective r) (hL : 124999 ≤ L)
    (lev : Fin L → ℝ) (f0 f1 f2 : Fin L → Fin n)
    (n01 : ∀ t, f0 t ≠ f1 t) (n02 : ∀ t, f0 t ≠ f2 t) (n12 : ∀ t, f1 t ≠ f2 t)
    (h0 : ∀ t, projectiveLevel P (r (f0 t)) = some (lev t))
    (h1 : ∀ t, projectiveLevel P (r (f1 t)) = some (lev t))
    (h2 : ∀ t, projectiveLevel P (r (f2 t)) = some (lev t))
    (e0 e1 e2 : ℝ) (hs0 : e0=1 ∨ e0= -1) (hs1 : e1=1 ∨ e1= -1) (hs2 : e2=1 ∨ e2= -1)
    (he0 : ∀ t : Fin L, ((f0 t).val:ℝ) = ((f0 ⟨0,by omega⟩).val:ℝ)+e0*(t.val:ℝ))
    (he1 : ∀ t : Fin L, ((f1 t).val:ℝ) = ((f1 ⟨0,by omega⟩).val:ℝ)+e1*(t.val:ℝ))
    (he2 : ∀ t : Fin L, ((f2 t).val:ℝ) = ((f2 ⟨0,by omega⟩).val:ℝ)+e2*(t.val:ℝ)) :
    Nonempty (TripleRun n P) := by
  let idx : Fin 3 → Fin L → Fin n := ![f0,f1,f2]
  let eps : Fin 3 → ℝ := ![e0,e1,e2]
  refine ⟨⟨r,hroot,hinj,L,hL,lev,idx,?_ ,?_,eps,?_,?_⟩⟩
  · intro t u w heq
    have h01 := n01 t
    have h02 := n02 t
    have h12 := n12 t
    fin_cases u <;> fin_cases w <;> simp [idx] at heq ⊢ <;> tauto
  · intro s t
    fin_cases s
    · simpa [idx] using h0 t
    · simpa [idx] using h1 t
    · simpa [idx] using h2 t
  · intro s
    fin_cases s
    · simpa [eps] using hs0
    · simpa [eps] using hs1
    · simpa [eps] using hs2
  · intro s t
    fin_cases s
    · simpa [idx,eps] using he0 t
    · simpa [idx,eps] using he1 t
    · simpa [idx,eps] using he2 t

set_option maxHeartbeats 1500000 in
theorem large_triple_run (n k : ℕ) (hnD : n+1 = 3*1000000)
    (hk : k ≤ 1000000) (G : MvPolynomial (Fin 2) ℝ) (hG : G.IsHomogeneous k)
    (P : Fin 2 → ℝ[X]) (hP : ∀ i, (P i).natDegree ≤ 3)
    (h : ∀ t : ℕ, t ≤ n → 0 < (-1 : ℝ)^t * (MvPolynomial.aeval P G).eval (t : ℝ)) :
    Nonempty (TripleRun n P) := by
  classical
  obtain ⟨hke,hC,hnc,r,hroot,hinj,hT,hbad⟩ :=
    saturation_structure 1000000 n k (by norm_num) hnD hk G hG P hP h
  let T := Finset.univ.image (fun i => projectiveLevel P (r i))
  let c := fun z => (levelIndices P r z).card
  have hc : ∀ z ∈ T, c z ≤ 3 := by
    intro z _
    exact indexed_fiber_cap P r hinj hP hnc z
  have hTm : ∀ i, projectiveLevel P (r i) ∈ T := fun i => Finset.mem_image.mpr ⟨i,Finset.mem_univ _,rfl⟩
  obtain ⟨hb,hg⟩ := good_bad_counts T c 1000000 hT hc hbad
  let bad := badFinite T c
  let C := targetCuts (P 0) (P 1) n bad
  have hbadC : badFinite T c ⊆ C := by
    intro v hv
    unfold C targetCuts
    exact Finset.mem_union_right _ hv
  have hCcard : C.card ≤ 7 := targetCuts_card _ _ n bad (hP 0) (hP 1) hb
  let U := goodFinite T c \ C
  have hU : 999991 ≤ U.card := by
    have hl := Finset.le_card_sdiff C (goodFinite T c)
    change (goodFinite T c).card - C.card ≤ U.card at hl
    omega
  obtain ⟨band,hL⟩ := long_band C U hCcard hU
  let S := bandLevels T c C band
  let L := S.card
  have hS : S.card = L := rfl
  have hL' : 124999 ≤ L := hL
  have hS0 : 0 < L := by omega
  let lev := S.orderEmbOfFin hS
  let v := lev ⟨0,hS0⟩
  have hvm : v ∈ S := S.orderEmbOfFin_mem hS _
  obtain ⟨hvT,hvg,hvC,hvb⟩ := (bandLevels_mem T c C band v).mp hvm
  obtain ⟨i,j,l,hij,hil,hjl,he,hroots⟩ := finite_fiber_triplet P r v hvg
  have hi := hroots i (by simp)
  have hj := hroots j (by simp)
  have hl := hroots l (by simp)
  have hli : projectiveLevel P (r i) = some v := by
    apply (levelIndices_membership P r (some v) i).mp
    rw [he]; simp
  have hlj : projectiveLevel P (r j) = some v := by
    apply (levelIndices_membership P r (some v) j).mp
    rw [he]; simp
  have hll : projectiveLevel P (r l) = some v := by
    apply (levelIndices_membership P r (some v) l).mp
    rw [he]; simp
  have hxyr : r i ≠ r j := fun h => hij (hinj h)
  have hxzr : r i ≠ r l := fun h => hil (hinj h)
  have hyzr : r j ≠ r l := fun h => hjl (hinj h)
  have hW : wronskian (P 0) (P 1) ≠ 0 :=
    wronskian_nonzero_of_fiber _ _ (hP 0) (hP 1) v (r i) (r j) (r l)
      hxyr hxzr hyzr hi.1 (hnc.2 v) hi.2 hj.2 hl.2
  have rbound (u : Fin n) : 0 < r u ∧ r u < (n:ℝ) := by
    have hu1 := (hroot u).1
    have hu2 := (hroot u).2.1
    have hu0 : (0:ℝ) ≤ (u.val:ℝ) := by positivity
    have hu3 : (u.val:ℝ)+1 ≤ (n:ℝ) := by exact_mod_cast Nat.succ_le_of_lt u.isLt
    exact ⟨lt_of_le_of_lt hu0 hu1,lt_of_lt_of_le hu2 hu3⟩
  obtain ⟨a0,ha0,b0,hb0,hx,hgap0⟩ := chosen_root_gap (P 0) (P 1) n (r i)
    (rbound i).1 (rbound i).2 hi.1
    (wronskian_eval_ne_zero_of_fiber _ _ (hP 0) (hP 1) v (r i) (r j) (r l) hxyr hxzr hyzr
      hi.1 (hnc.2 v) hi.2 hj.2 hl.2)
  obtain ⟨a1,ha1,b1,hb1,hy,hgap1⟩ := chosen_root_gap (P 0) (P 1) n (r j)
    (rbound j).1 (rbound j).2 hj.1
    (wronskian_eval_ne_zero_of_fiber _ _ (hP 0) (hP 1) v (r j) (r i) (r l)
      (Ne.symm hxyr) hyzr hxzr hj.1 (hnc.2 v) hj.2 hi.2 hl.2)
  obtain ⟨a2,ha2,b2,hb2,hz,hgap2⟩ := chosen_root_gap (P 0) (P 1) n (r l)
    (rbound l).1 (rbound l).2 hl.1
    (wronskian_eval_ne_zero_of_fiber _ _ (hP 0) (hP 1) v (r l) (r i) (r j)
      (Ne.symm hxzr) (Ne.symm hyzr) hxyr hl.1 (hnc.2 v) hl.2 hi.2 hj.2)
  have hdis01 := disjoint_gaps_of_reference P n a0 b0 a1 b1 (r i) (r j) v hnc.1 hW
    ha0 hb0 ha1 hb1 hgap0 hgap1 hx hy hxyr hli hlj
  have hdis02 := disjoint_gaps_of_reference P n a0 b0 a2 b2 (r i) (r l) v hnc.1 hW
    ha0 hb0 ha2 hb2 hgap0 hgap2 hx hz hxzr hli hll
  have hdis12 := disjoint_gaps_of_reference P n a1 b1 a2 b2 (r j) (r l) v hnc.1 hW
    ha1 hb1 ha2 hb2 hgap1 hgap2 hy hz hyzr hlj hll
  have hlevel (t : Fin L) : some (lev t) ∈ T ∧ c (some (lev t))=3 ∧ lev t ∉ C ∧ bandRank C (lev t)=band :=
    (bandLevels_mem T c C band (lev t)).mp (S.orderEmbOfFin_mem hS t)
  have hBand (t : Fin L) : ∀ u ∈ uIcc v (lev t), u ∉ C :=
    same_band_no_cut C v (lev t) hvC (hlevel t).2.2.1 (hvb.trans (hlevel t).2.2.2.symm)
  have hbranch0 (t : Fin L) : ∃ o : Fin n, r o ∈ Ioo a0 b0 ∧ projectiveLevel P (r o) = some (lev t) :=
    transfer_good_gap P r hinj hP hnc hW hC bad a0 b0 v (lev t) (r i) (r j) (r l)
      ha0 hb0 hgap0 hx hxyr hxzr hyzr hli hlj hll (hBand t) (hlevel t).2.1
  have hbranch1 (t : Fin L) : ∃ o : Fin n, r o ∈ Ioo a1 b1 ∧ projectiveLevel P (r o) = some (lev t) :=
    transfer_good_gap P r hinj hP hnc hW hC bad a1 b1 v (lev t) (r j) (r i) (r l)
      ha1 hb1 hgap1 hy (Ne.symm hxyr) hyzr hxzr hlj hli hll (hBand t) (hlevel t).2.1
  have hbranch2 (t : Fin L) : ∃ o : Fin n, r o ∈ Ioo a2 b2 ∧ projectiveLevel P (r o) = some (lev t) :=
    transfer_good_gap P r hinj hP hnc hW hC bad a2 b2 v (lev t) (r l) (r i) (r j)
      ha2 hb2 hgap2 hz (Ne.symm hxzr) (Ne.symm hyzr) hxyr hll hli hlj (hBand t) (hlevel t).2.1
  choose f0 hf0 using hbranch0
  choose f1 hf1 using hbranch1
  choose f2 hf2 using hbranch2
  have hmono := index_roots_strictMono r (fun i => ⟨(hroot i).1,(hroot i).2.1⟩)
  obtain ⟨e0,hs0,he0⟩ := branch_affine_indices P r hmono hnc.1 hW a0 b0 hgap0 T c C band
    hTm hc hbadC hS hS0 f0 (fun t => (hf0 t).1) (fun t => (hf0 t).2)
  obtain ⟨e1,hs1,he1⟩ := branch_affine_indices P r hmono hnc.1 hW a1 b1 hgap1 T c C band
    hTm hc hbadC hS hS0 f1 (fun t => (hf1 t).1) (fun t => (hf1 t).2)
  obtain ⟨e2,hs2,he2⟩ := branch_affine_indices P r hmono hnc.1 hW a2 b2 hgap2 T c C band
    hTm hc hbadC hS hS0 f2 (fun t => (hf2 t).1) (fun t => (hf2 t).2)
  have n01 (t : Fin L) : f0 t ≠ f1 t := by
    intro he
    have hh := (hf0 t).1
    rw [he] at hh
    exact hdis01 (r (f1 t)) hh (hf1 t).1
  have n02 (t : Fin L) : f0 t ≠ f2 t := by
    intro he
    have hh := (hf0 t).1
    rw [he] at hh
    exact hdis02 (r (f2 t)) hh (hf2 t).1
  have n12 (t : Fin L) : f1 t ≠ f2 t := by
    intro he
    have hh := (hf1 t).1
    rw [he] at hh
    exact hdis12 (r (f2 t)) hh (hf2 t).1
  exact package_run P r (fun i => ⟨(hroot i).1,(hroot i).2.1⟩) hinj hL'
    lev f0 f1 f2 n01 n02 n12 (fun t => (hf0 t).2) (fun t => (hf1 t).2) (fun t => (hf2 t).2)
    e0 e1 e2 hs0 hs1 hs2 he0 he1 he2

end HEE.FoldingAux

open scoped BigOperators Polynomial
namespace HEE.FoldingAux

lemma pair_delta_bound (a b A B t : ℝ) (_ht : 0 ≤ t)
    (ha : 0 ≤ a ∧ a ≤ 3000000) (_hb : 0 ≤ b ∧ b ≤ 3000000)
    (_hA : 0 ≤ A ∧ A ≤ 3000000) (hB : 0 ≤ B ∧ B ≤ 3000000)
    (hda : |A-a| ≤ t) (hdb : |B-b| ≤ t) :
    |A*B-a*b| ≤ 6000000*t := by
  rw [show A*B-a*b = (A-a)*B+a*(B-b) by ring]
  have h1 := mul_abs_bound (A-a) B t 3000000 hda (by rw [abs_of_nonneg hB.1]; exact hB.2)
  have h2 := mul_abs_bound a (B-b) 3000000 t (by rw [abs_of_nonneg ha.1]; exact ha.2) hdb
  exact (abs_add_le _ _).trans (by linarith)

lemma pair_error_bound (a b x y : ℝ)
    (ha : 0 ≤ a ∧ a ≤ 3000000) (hb : 0 ≤ b ∧ b ≤ 3000000)
    (hx : a < x ∧ x < a+1) (hy : b < y ∧ y < b+1) :
    0 ≤ x*y-a*b ∧ x*y-a*b ≤ 6000001 := by
  let e := x-a
  let f := y-b
  have he : 0≤e ∧ e≤1 := by dsimp [e]; constructor <;> linarith [hx.1,hx.2]
  have hf : 0≤f ∧ f≤1 := by dsimp [f]; constructor <;> linarith [hy.1,hy.2]
  have h1 : 0 ≤ a*f := mul_nonneg ha.1 hf.1
  have h2 : 0 ≤ b*e := mul_nonneg hb.1 he.1
  have h3 : 0 ≤ e*f := mul_nonneg he.1 hf.1
  have h4 : a*f ≤ 3000000*1 := mul_le_mul ha.2 hf.2 hf.1 (by norm_num)
  have h5 : b*e ≤ 3000000*1 := mul_le_mul hb.2 he.2 he.1 (by norm_num)
  have h6 : e*f ≤ 1*1 := mul_le_mul he.2 hf.2 hf.1 (by norm_num)
  rw [show x*y-a*b = a*f+b*e+e*f by dsimp [e,f]; ring]
  constructor <;> linarith

set_option maxHeartbeats 3000000 in
theorem triple_near_affine_noncollinear
    (a b c ea eb ec : ℝ)
    (hsA : ea=1 ∨ ea= -1) (hsB : eb=1 ∨ eb= -1) (hsC : ec=1 ∨ ec= -1)
    (x y z : Fin 3 → ℝ)
    (hA : ∀ i : Fin 3, 0 ≤ a+ea*(i.val:ℝ)*60000 ∧ a+ea*(i.val:ℝ)*60000 ≤ 3000000)
    (hB : ∀ i : Fin 3, 0 ≤ b+eb*(i.val:ℝ)*60000 ∧ b+eb*(i.val:ℝ)*60000 ≤ 3000000)
    (hC : ∀ i : Fin 3, 0 ≤ c+ec*(i.val:ℝ)*60000 ∧ c+ec*(i.val:ℝ)*60000 ≤ 3000000)
    (hx : ∀ i : Fin 3, a+ea*(i.val:ℝ)*60000 < x i ∧ x i < a+ea*(i.val:ℝ)*60000+1)
    (hy : ∀ i : Fin 3, b+eb*(i.val:ℝ)*60000 < y i ∧ y i < b+eb*(i.val:ℝ)*60000+1)
    (hz : ∀ i : Fin 3, c+ec*(i.val:ℝ)*60000 < z i ∧ z i < c+ec*(i.val:ℝ)*60000+1) :
    let S := fun i : Fin 3 => x i+y i+z i
    let T := fun i : Fin 3 => x i*y i+x i*z i+y i*z i
    (S 1-S 0)*(T 2-T 0) - (S 2-S 0)*(T 1-T 0) ≠ 0 := by
  dsimp
  let A := fun i : Fin 3 => a+ea*(i.val:ℝ)*60000
  let B := fun i : Fin 3 => b+eb*(i.val:ℝ)*60000
  let C := fun i : Fin 3 => c+ec*(i.val:ℝ)*60000
  let s := fun i : Fin 3 => A i+B i+C i
  let t := fun i : Fin 3 => A i*B i+A i*C i+B i*C i
  let S := fun i : Fin 3 => x i+y i+z i
  let T := fun i : Fin 3 => x i*y i+x i*z i+y i*z i
  change (S 1-S 0)*(T 2-T 0)-(S 2-S 0)*(T 1-T 0) ≠ 0
  let u := ea+eb+ec
  let v := a*eb+b*ea+a*ec+c*ea+b*ec+c*eb
  let w := ea*eb+ea*ec+eb*ec
  have hu1 : 1 ≤ |u| := by
    dsimp [u]
    rcases hsA with rfl|rfl <;> rcases hsB with rfl|rfl <;> rcases hsC with rfl|rfl <;> norm_num
  have hu3 : |u| ≤ 3 := by
    dsimp [u]
    rcases hsA with rfl|rfl <;> rcases hsB with rfl|rfl <;> rcases hsC with rfl|rfl <;> norm_num
  have hw : 1 ≤ |w| := by
    dsimp [w]
    rcases hsA with rfl|rfl <;> rcases hsB with rfl|rfl <;> rcases hsC with rfl|rfl <;> norm_num
  have hs (i : Fin 3) : 0≤S i-s i ∧ S i-s i≤3 := by
    have h1 := hx i; have h2 := hy i; have h3 := hz i
    dsimp [S,s,A,B,C]
    constructor <;> linarith [h1.1,h1.2,h2.1,h2.2,h3.1,h3.2]
  have ht (i : Fin 3) : 0≤T i-t i ∧ T i-t i≤18000003 := by
    have h1 := pair_error_bound (A i) (B i) (x i) (y i) (hA i) (hB i) (hx i) (hy i)
    have h2 := pair_error_bound (A i) (C i) (x i) (z i) (hA i) (hC i) (hx i) (hz i)
    have h3 := pair_error_bound (B i) (C i) (y i) (z i) (hB i) (hC i) (hy i) (hz i)
    change 0 ≤ (x i*y i+x i*z i+y i*z i)-(A i*B i+A i*C i+B i*C i) ∧
      (x i*y i+x i*z i+y i*z i)-(A i*B i+A i*C i+B i*C i) ≤ 18000003
    constructor <;> linarith [h1.1,h1.2,h2.1,h2.2,h3.1,h3.2]
  have hdelta (i:Fin 3) : |t i-t 0|≤18000000*(i.val:ℝ)*60000 := by
    let dt := (i.val:ℝ)*60000
    have hdt : 0≤dt := by dsimp [dt]; positivity
    have habs (e : ℝ) (he : e=1 ∨ e= -1) : |e|=1 := by rcases he with rfl|rfl <;> norm_num
    have hda : |A i-A 0| ≤ dt := by
      rw [show A i-A 0 = ea*dt by dsimp [A,dt]; norm_num; ring,abs_mul,habs _ hsA,abs_of_nonneg hdt,one_mul]
    have hdb : |B i-B 0| ≤ dt := by
      rw [show B i-B 0 = eb*dt by dsimp [B,dt]; norm_num; ring,abs_mul,habs _ hsB,abs_of_nonneg hdt,one_mul]
    have hdc : |C i-C 0| ≤ dt := by
      rw [show C i-C 0 = ec*dt by dsimp [C,dt]; norm_num; ring,abs_mul,habs _ hsC,abs_of_nonneg hdt,one_mul]
    have h1 := pair_delta_bound (A 0) (B 0) (A i) (B i) dt hdt (hA 0) (hB 0) (hA i) (hB i) hda hdb
    have h2 := pair_delta_bound (A 0) (C 0) (A i) (C i) dt hdt (hA 0) (hC 0) (hA i) (hC i) hda hdc
    have h3 := pair_delta_bound (B 0) (C 0) (B i) (C i) dt hdt (hB 0) (hC 0) (hB i) (hC i) hdb hdc
    rw [show t i-t 0 = (A i*B i-A 0*B 0)+(A i*C i-A 0*C 0)+(B i*C i-B 0*C 0) by dsimp [t]; ring]
    calc
      _ ≤ |(A i*B i-A 0*B 0)+(A i*C i-A 0*C 0)|+|B i*C i-B 0*C 0| := abs_add_le _ _
      _ ≤ (|A i*B i-A 0*B 0|+|A i*C i-A 0*C 0|)+|B i*C i-B 0*C 0| :=
        add_le_add (abs_add_le _ _) le_rfl
      _ ≤ 18000000*(i.val:ℝ)*60000 := by dsimp [dt] at h1 h2 h3; linarith
  have hs1 : s 1-s 0 = u*60000 := by dsimp [s,A,B,C,u]; norm_num; ring
  have hs2 : s 2-s 0 = 2*u*60000 := by dsimp [s,A,B,C,u]; norm_num; ring
  have ht1 : t 1-t 0 = v*60000+w*60000^2 := by dsimp [t,A,B,C,v,w]; norm_num; ring
  have ht2 : t 2-t 0 = 2*v*60000+4*w*60000^2 := by dsimp [t,A,B,C,v,w]; norm_num; ring
  let e := (S 1-s 1)-(S 0-s 0)
  let f := (S 2-s 2)-(S 0-s 0)
  let g := (T 1-t 1)-(T 0-t 0)
  let h := (T 2-t 2)-(T 0-t 0)
  have he : |e|≤3 := abs_le.mpr ⟨by dsimp [e]; linarith [(hs 0).2,(hs 1).1],
    by dsimp [e]; linarith [(hs 0).1,(hs 1).2]⟩
  have hf : |f|≤3 := abs_le.mpr ⟨by dsimp [f]; linarith [(hs 0).2,(hs 2).1],
    by dsimp [f]; linarith [(hs 0).1,(hs 2).2]⟩
  have hg : |g|≤18000003 := abs_le.mpr ⟨by dsimp [g]; linarith [(ht 0).2,(ht 1).1],
    by dsimp [g]; linarith [(ht 0).1,(ht 1).2]⟩
  have hh : |h|≤18000003 := abs_le.mpr ⟨by dsimp [h]; linarith [(ht 0).2,(ht 2).1],
    by dsimp [h]; linarith [(ht 0).1,(ht 2).2]⟩
  have hc1 := hdelta (1:Fin 3)
  have hc2 := hdelta (2:Fin 3)
  rw [ht1] at hc1
  rw [ht2] at hc2
  norm_num at hc1 hc2
  have hc1' : |v*60000+w*60000^2| ≤ 1080000000000 := by norm_num; exact hc1
  have hc2' : |2*v*60000+4*w*60000^2| ≤ 2160000000000 := by norm_num; exact hc2
  have hm := curvature_impossible u v w e f g h hu1 hu3 hw hc1' hc2' he hf hg hh
  have hS1 : S 1-S 0 = u*60000+e := by dsimp [e]; linarith [hs1]
  have hS2 : S 2-S 0 = 2*u*60000+f := by dsimp [f]; linarith [hs2]
  have hT1 : T 1-T 0 = v*60000+w*60000^2+g := by dsimp [g]; linarith [ht1]
  have hT2 : T 2-T 0 = 2*v*60000+4*w*60000^2+h := by dsimp [h]; linarith [ht2]
  rw [hS1,hS2,hT1,hT2]
  exact sub_ne_zero.mpr hm

end HEE.FoldingAux

open scoped BigOperators Polynomial
namespace HEE.FoldingAux

lemma triple_run_vieta (n : ℕ) (P : Fin 2 → ℝ[X]) (hP : ∀ i, (P i).natDegree ≤ 3)
    (hnc : ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0)
    (R : TripleRun n P) (j : Fin R.L) :
    let x := R.r (R.idx 0 j)
    let y := R.r (R.idx 1 j)
    let z := R.r (R.idx 2 j)
    let v := R.lev j
    (P 0).coeff 3 - v*(P 1).coeff 3 ≠ 0 ∧
    (P 0).coeff 2 - v*(P 1).coeff 2 = -((P 0).coeff 3-v*(P 1).coeff 3)*(x+y+z) ∧
    (P 0).coeff 1 - v*(P 1).coeff 1 = ((P 0).coeff 3-v*(P 1).coeff 3)*(x*y+x*z+y*z) := by
  dsimp
  let x := R.r (R.idx 0 j)
  let y := R.r (R.idx 1 j)
  let z := R.r (R.idx 2 j)
  let v := R.lev j
  have hne (s t : Fin 3) (h : s ≠ t) : R.r (R.idx s j) ≠ R.r (R.idx t j) :=
    fun hEq => h (R.separate j (R.rinj hEq))
  have hroot (s : Fin 3) : (P 0-Polynomial.C v*P 1).eval (R.r (R.idx s j))=0 := by
    obtain ⟨_,h₀⟩ := level_some P _ _ (R.sameLevel s j)
    simp [v,h₀]
  have h := cubic_coefficients (P 0-Polynomial.C v*P 1) (fiber_poly_degree P hP v) (hnc v)
    x y z (hne 0 1 (by decide)) (hne 0 2 (by decide)) (hne 1 2 (by decide))
    (hroot 0) (hroot 1) (hroot 2)
  simpa [Polynomial.coeff_sub,Polynomial.coeff_C_mul,x,y,z,v] using h

set_option maxHeartbeats 1500000 in
theorem triple_run_impossible (n : ℕ) (hn : n+1 = 3000000)
    (P : Fin 2 → ℝ[X]) (hP : ∀ i, (P i).natDegree ≤ 3)
    (hnc : ∀ z : ℝ, P 0 - Polynomial.C z * P 1 ≠ 0)
    (R : TripleRun n P) : False := by
  let j : Fin 3 → Fin R.L := fun i => ⟨i.val*60000,by have h:=i.isLt; have := R.large; omega⟩
  have hL : 0 < R.L := by have := R.large; omega
  let a := ((R.idx 0 ⟨0,hL⟩).val : ℝ)
  let b := ((R.idx 1 ⟨0,hL⟩).val : ℝ)
  let c := ((R.idx 2 ⟨0,hL⟩).val : ℝ)
  let ea := R.eps 0
  let eb := R.eps 1
  let ec := R.eps 2
  let x := fun i : Fin 3 => R.r (R.idx 0 (j i))
  let y := fun i : Fin 3 => R.r (R.idx 1 (j i))
  let z := fun i : Fin 3 => R.r (R.idx 2 (j i))
  have hAff (s i : Fin 3) : ((R.idx s (j i)).val : ℝ) =
      ((R.idx s ⟨0,hL⟩).val : ℝ) + R.eps s*(i.val:ℝ)*60000 := by
    have he := R.affine s (j i)
    dsimp [j] at he
    push_cast at he
    simpa [mul_assoc] using he
  have hbound (s i : Fin 3) :
      0≤((R.idx s ⟨0,hL⟩).val : ℝ) + R.eps s*(i.val:ℝ)*60000 ∧
        ((R.idx s ⟨0,hL⟩).val : ℝ) + R.eps s*(i.val:ℝ)*60000 ≤3000000 := by
    rw [←hAff s i]
    constructor
    · positivity
    · have hh : (R.idx s (j i)).val ≤ 3000000 := by have := (R.idx s (j i)).isLt; omega
      exact_mod_cast hh
  have hnear (s i : Fin 3) :
      ((R.idx s ⟨0,hL⟩).val : ℝ) + R.eps s*(i.val:ℝ)*60000 < R.r (R.idx s (j i)) ∧
        R.r (R.idx s (j i)) < ((R.idx s ⟨0,hL⟩).val : ℝ) + R.eps s*(i.val:ℝ)*60000+1 := by
    rw [←hAff s i]
    exact R.bounds (R.idx s (j i))
  have hNot := triple_near_affine_noncollinear a b c ea eb ec (R.sign 0) (R.sign 1) (R.sign 2)
    x y z (hbound 0) (hbound 1) (hbound 2) (hnear 0) (hnear 1) (hnear 2)
  obtain ⟨ha0,hb0,hc0⟩ := triple_run_vieta n P hP hnc R (j 0)
  obtain ⟨ha1,hb1,hc1⟩ := triple_run_vieta n P hP hnc R (j 1)
  obtain ⟨ha2,hb2,hc2⟩ := triple_run_vieta n P hP hnc R (j 2)
  let S := fun i : Fin 3 => x i+y i+z i
  let T := fun i : Fin 3 => x i*y i+x i*z i+y i*z i
  have hCol : (S 1-S 0)*(T 2-T 0)-(S 2-S 0)*(T 1-T 0) = 0 := by
    exact pencil_vieta_collinear ((P 0).coeff 3) ((P 0).coeff 2) ((P 0).coeff 1)
      ((P 1).coeff 3) ((P 1).coeff 2) ((P 1).coeff 1)
      (R.lev (j 0)) (R.lev (j 1)) (R.lev (j 2)) (S 0) (S 1) (S 2) (T 0) (T 1) (T 2)
      ha0 ha1 ha2 hb0 hb1 hb2 hc0 hc1 hc2
  exact hNot hCol

theorem concrete_nonfold (n k : ℕ) (hn : n+1 = 3000000) (hk : k ≤ 1000000)
    (G : MvPolynomial (Fin 2) ℝ) (hG : G.IsHomogeneous k)
    (P : Fin 2 → ℝ[X]) (hP : ∀ i, (P i).natDegree ≤ 3)
    (h : ∀ t : ℕ, t ≤ n → 0 < (-1 : ℝ)^t * (MvPolynomial.aeval P G).eval (t : ℝ)) : False := by
  obtain ⟨hr⟩ := large_triple_run n k (by omega) hk G hG P hP h
  obtain ⟨_,_,hnc,_⟩ := saturation_structure 1000000 n k (by norm_num) (by omega) hk G hG P hP h
  exact triple_run_impossible n hn P hP hnc.2 hr

end HEE.FoldingAux
theorem HEE.two_coordinate_polynomial_folding.disproof :
    ¬ HEE.two_coordinate_polynomial_folding := by
  intro h
  have hH := h 1000000 2999999 (by norm_num) (by norm_num)
  obtain ⟨P₁,P₂,h₁,h₂,k,hk,G,hG,hAlt⟩ := hH
  exact HEE.FoldingAux.concrete_nonfold 2999999 k (by norm_num) hk G hG ![P₁,P₂]
    (by intro i; fin_cases i <;> simp [h₁,h₂]) hAlt
