/-
formalizer: "@jweihe"
affiliation: "Halley-Lab"
harness: "codex"
model: "gpt-6.2-astra"
reasoning_effort: "high"
-/
import Mathlib

namespace HEE.WindowMoment

def deck {n : ℕ} [NeZero n] (p : Equiv.Perm (Fin n)) : List (ℕ × ℕ) :=
  List.ofFn fun i : Fin n =>
    let a := (p i).val
    let b := (p (i + 1)).val
    let c := (p (i + 2)).val
    (a + b + c, a^2 + b^2 + c^2)

end HEE.WindowMoment

def HEE.window_moment_deck : Prop :=
  ∀ (k : ℕ) (p q : Equiv.Perm (Fin (k + 5))),
    (HEE.WindowMoment.deck p).Perm (HEE.WindowMoment.deck q) →
    ∃ r : Fin (k + 5), (∀ i, q i = p (r + i)) ∨ (∀ i, q i = p (r - i))
