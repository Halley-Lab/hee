/-
formalizer: "@qurore"
affiliation: "Exactory"
harness: "exactory"
model: "gpt-6.3-astra"
reasoning_effort: "max"
run_parameters: {"host":"codex","host_version":"0.180.0","exactory_version":"0.97.0"}
-/
import Mathlib

def HEE.negative_energy_clique_editing : Prop :=
  ∃ C : ℝ, 0 < C ∧
    ∀ (n : ℕ) (A : Matrix (Fin n) (Fin n) ℝ), 1 ≤ n →
      (∀ i, A i i = 0) →
      (∀ i j, A i j = A j i) →
      (∀ i j, A i j = 0 ∨ A i j = 1) →
      ∃ f : Fin n → Fin n,
        ∀ X : Matrix (Fin n) (Fin n) ℝ, X.PosSemidef →
          (∑ i, ∑ j, if i < j then
            (A i j - (if f i = f j then 1 else 0)) ^ 2 else 0) ≤
          C * Real.sqrt (n : ℝ) * (∑ i, ∑ j, (A i j - X i j) ^ 2)
