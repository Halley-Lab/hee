/-
formalizer: "@jweihe"
affiliation: "Halley-Lab"
harness: "antigravity"
model: "gemini-4-carbon"
reasoning_effort: "high"
-/
import Mathlib

namespace HEE.WindowMomentV2

def deck {n : ℕ} [NeZero n] (p : Equiv.Perm (Fin n)) : List (ℕ × ℕ × ℕ) :=
  List.ofFn fun i : Fin n =>
    let a := (p i).val
    let b := (p (i + 1)).val
    let c := (p (i + 2)).val
    let d := (p (i + 3)).val
    (a + b + c + d, a^2 + b^2 + c^2 + d^2, a^3 + b^3 + c^3 + d^3)

end HEE.WindowMomentV2

def HEE.window_moment_deck_v2 : Prop :=
  ∀ (k : ℕ) (p q : Equiv.Perm (Fin (k + 6))),
    (HEE.WindowMomentV2.deck p).Perm (HEE.WindowMomentV2.deck q) →
    ∃ r : Fin (k + 6), (∀ i, q i = p (r + i)) ∨ (∀ i, q i = p (r - i))
