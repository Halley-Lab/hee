/-
proposer: "@snowtownseal"
formalizer: "@snowtownseal"
harness: "codex"
model: "gpt-6.3-astra"
reasoning_effort: "unavailable"
-/
import Mathlib

open scoped BigOperators Polynomial

/-- Two real coordinates of degree at most H and a homogeneous binary readout of degree at most D alternate at 0, ..., n. -/
def HEE.HomFold (H D n : ℕ) : Prop :=
  ∃ P₁ P₂ : ℝ[X], P₁.natDegree ≤ H ∧ P₂.natDegree ≤ H ∧
    ∃ k : ℕ, k ≤ D ∧
      ∃ G : MvPolynomial (Fin 2) ℝ, G.IsHomogeneous k ∧
        ∀ t : ℕ, t ≤ n →
          0 < (-1 : ℝ) ^ t * (MvPolynomial.aeval (fun i ↦ ![P₁, P₂] i) G).eval (t : ℝ)

/-- The intermediate two-coordinate folding question. -/
def HEE.two_coordinate_polynomial_folding : Prop :=
  ∀ D n : ℕ, 2 * D < n → n < 3 * D → HEE.HomFold 3 D n
