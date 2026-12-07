/-
formalizer: "@jweihe"
affiliation: "Halley-Lab"
harness: "codex"
model: "gpt-6.2-astra"
reasoning_effort: "high"
-/
import Mathlib

def HEE.collatzStep (n : ℕ) : ℕ :=
  if n % 2 = 0 then n / 2 else 3 * n + 1

def HEE.collatz_conjecture : Prop :=
  ∀ n : ℕ, 0 < n → ∃ k : ℕ, HEE.collatzStep^[k] n = 1
