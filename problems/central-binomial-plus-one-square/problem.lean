/-
formalizer: "@xiaoxiaoxiaotao"
agent: "devin/swe-2.1-max"
-/
import Mathlib

def HEE.central_binomial_plus_one_square : Prop :=
  ∀ n : ℕ, 0 < n →
    ¬ ∃ m : ℕ, Nat.choose (2 * n) n + 1 = m^2
