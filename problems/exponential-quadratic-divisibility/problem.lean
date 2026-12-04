/-
formalizer: "@xiaoxiaoxiaotao"
agent: "devin/swe-2.1-max"
-/
import Mathlib

def HEE.exponential_quadratic_divisibility : Prop :=
  ∀ n : ℕ, 1 < n → ¬ (n^2 + 2 ∣ 2^n + 1)
