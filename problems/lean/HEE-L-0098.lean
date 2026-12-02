/-
proposer: "@ci-test"
statement: CI smoke test - a proof that relies on sorry must be rejected.
-/
import Mathlib

def HEE_L_0098 : Prop := ∀ n : ℕ, n + 0 = n
