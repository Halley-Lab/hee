/-
formalizer: "@qurore"
affiliation: "Exactory"
harness: "codex"
model: "gpt-6.3-astra"
reasoning_effort: "max"
run_parameters: {"harness_version":"0.179.0"}
-/
import Mathlib

namespace WalshPrice

open scoped Classical
noncomputable section

abbrev Sites := Finset (ℝ × ℝ)

/-- The projection length in direction t, unchanged on taking the convex hull. -/
def width (P : Sites) (t : ℝ) : ℝ :=
  let f := fun p : P => p.val.1 * Real.cos t + p.val.2 * Real.sin t
  sSup (Set.range f) - sInf (Set.range f)

/-- Cauchy's projection formula for half the perimeter, counting a segment twice. -/
def delta (P : Sites) : ℝ :=
  if P.Nonempty then (∫ t in (0 : ℝ)..Real.pi, width P t) / 2 else 0

/-- Each local basis is finite. Multiple factors at a site are grouped into one basis. -/
abbrev Tensor {P : Sites} (A : P → Type) := ((p : P) → A p) → ℝ

section Operations

variable {P : Sites} {A B : P → Type}

/-- Group the two local indices at every site. -/
def product (T : Tensor A) (U : Tensor B) : Tensor (fun p => A p × B p) :=
  fun v => T (fun p => (v p).1) * U (fun p => (v p).2)

/-- Apply one real matrix at each site. -/
def restrict [∀ p, Fintype (A p)] (M : ∀ p, B p → A p → ℝ) (T : Tensor A) :
    Tensor B :=
  fun v => ∑ u : (p : P) → A p, T u * ∏ p : P, M p (v p) (u p)

/-- The only nonzero blocks can be the all-left and all-right blocks. -/
def directSum [∀ p, Fintype (A p)] [∀ p, Fintype (B p)] (T : Tensor A) (U : Tensor B) :
    Tensor (fun p => A p ⊕ B p) :=
  fun z =>
    (∑ u : (p : P) → A p, if z = (fun p => Sum.inl (u p)) then T u else 0) +
    (∑ v : (p : P) → B p, if z = (fun p => Sum.inr (v p)) then U v else 0)

def diagonal (P : Sites) (q : ℕ) : Tensor (fun _ : P => Fin q) :=
  fun v => if ∃ j : Fin q, ∀ p : P, v p = j then 1 else 0

end Operations

abbrev Evaluation :=
  ∀ (P : Sites) (A : P → Type) [∀ p, Fintype (A p)], Tensor A → ℝ

/-- Use the extended reals to retain the price of zero and the order of both extrema. -/
def price (F : Evaluation) (P : Sites) (A : P → Type) [∀ p, Fintype (A p)]
    (T : Tensor A) : EReal :=
  if T = 0 then ⊥ else ↑(delta P * Real.logb 2 (F P A T))

/-- One family of normalized spectral points on the whole plane.
At zero width the auxiliary evaluation is 1 on nonzero tensors.
Compatibility compares prices, since the normalization changes with the set of sites. -/
structure System where
  phi : Evaluation
  zero : ∀ (P : Sites) (A : P → Type) [∀ p, Fintype (A p)], phi P A 0 = 0
  lower : ∀ (P : Sites) (A : P → Type) [∀ p, Fintype (A p)]
    (T : Tensor A), T ≠ 0 → 1 ≤ phi P A T
  zeroWidth : ∀ (P : Sites) (A : P → Type) [∀ p, Fintype (A p)]
    (T : Tensor A), delta P = 0 → T ≠ 0 → phi P A T = 1
  shared : ∀ (P : Sites), 0 < delta P → ∀ q : ℕ, 0 < q →
    phi P _ (diagonal P q) = (q : ℝ)
  mono : ∀ (P : Sites) (A B : P → Type) [∀ p, Fintype (A p)] [∀ p, Fintype (B p)]
    (M : ∀ p, B p → A p → ℝ) (T : Tensor A), phi P B (restrict M T) ≤ phi P A T
  mul : ∀ (P : Sites) (A B : P → Type) [∀ p, Fintype (A p)] [∀ p, Fintype (B p)]
    (T : Tensor A) (U : Tensor B), phi P _ (product T U) = phi P A T * phi P B U
  blocks : ∀ (P : Sites) (A B : P → Type) [∀ p, Fintype (A p)] [∀ p, Fintype (B p)]
    (T : Tensor A) (U : Tensor B), 0 < delta P →
      phi P _ (directSum T U) = phi P A T + phi P B U
  scale : ∀ (P : Sites) (A : P → Type) [∀ p, Fintype (A p)]
    (c : ℝ) (T : Tensor A), c ≠ 0 → phi P A (c • T) = phi P A T
  subadd : ∀ (P : Sites) (A : P → Type) [∀ p, Fintype (A p)]
    (T U : Tensor A), phi P A (T + U) ≤ phi P A T + phi P A U
  idle : ∀ (P Q : Sites) (h : P ⊆ Q) (B : Q → Type) [∀ q, Fintype (B q)],
    (∀ q : Q, q.val ∉ P → Fintype.card (B q) = 1) →
    ∀ T : Tensor (fun p : P => B ⟨p.val, h p.property⟩),
      price phi P _ T = price phi Q B (fun v => T (fun p => v ⟨p.val, h p.property⟩))

def square : Sites := {(0, 0), (1, 0), (0, 1), (1, 1)}

def a : square := ⟨(0, 0), by simp [square]⟩
def b : square := ⟨(1, 0), by simp [square]⟩
def a' : square := ⟨(0, 1), by simp [square]⟩
def b' : square := ⟨(1, 1), by simp [square]⟩

abbrev Bits (k : ℕ) := Fin k → Fin 2
abbrev Table (k : ℕ) := Bits k → Bits k → ℝ

def walsh (k : ℕ) : Table k :=
  fun x y => (-1 : ℝ) ^ ((∑ i : Fin k, (x i).val * (y i).val) % 2)

def corners {k : ℕ} (X : Table k) : Tensor (fun _ : square => Bits k) :=
  fun v => if v a = v a' ∧ v b = v b' then X (v a) (v b) else 0

def planarPrice {k : ℕ} (X : Table k) : EReal :=
  ⨆ F : System, price F.phi square _ (corners X)

def sigma (k : ℕ) : EReal :=
  ⨅ X : {X : Table k // ∀ x y, X x y * walsh k x y > 0}, planarPrice X.val

end
end WalshPrice

/-- Divergence to positive infinity, clearing the positive denominator for k ≥ 2. -/
def HEE.walsh_hadamard_sign_price : Prop :=
  ∀ C : ℝ, ∃ k₀ : ℕ, 2 ≤ k₀ ∧ ∀ k : ℕ, k₀ ≤ k →
    (↑(2 * (k : ℝ) + C * Real.logb 2 k) : EReal) < WalshPrice.sigma k
