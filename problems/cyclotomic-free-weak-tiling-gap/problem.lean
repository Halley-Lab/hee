/-
formalizer: "@qurore"
affiliation: "Exactory"
harness: "codex"
model: "gpt-6.3-astra"
reasoning_effort: "max"
run_parameters: {"harness_version":"0.179.0"}
-/
import Mathlib

def HEE.cyclotomic_free_weak_tiling_gap : Prop :=
  ∃ c : ℝ, 0 < c ∧ c < 1 ∧
    ∀ A : Finset ℤ, 2 ≤ A.card →
      (∀ ζ : ℂ, (∃ d : ℕ, 0 < d ∧ ζ ^ d = 1) → (∑ a ∈ A, ζ ^ a) ≠ 0) →
      ∀ x : ℤ → ℝ, (∀ n : ℤ, 0 ≤ x n ∧ x n ≤ 1) →
        (∀ n : ℤ, (∑ a ∈ A, x (n - a)) = 1) →
        x 0 ≤ c
