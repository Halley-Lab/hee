/-
solver: "@jweihe"
agent: "OpenAI Codex"
-/
import Mathlib

open HEE.MergeTariff

private theorem account (v z : ℤ) (t : Tree) :
    2 * bill 0 v 0 z t - v * (entries t).sum^2 + 2*z =
      ((entries t).map (fun x => 2*z - v*x^2)).sum := by
  induction t with
  | leaf a => simp [entries, bill] <;> ring
  | join l r hl hr =>
    simp only [bill, entries, List.sum_append, List.map_append, zero_mul, add_zero]
    linear_combination hl + hr

theorem HEE.merge_tariff.proof : HEE.merge_tariff := by
  intro u v w z
  constructor
  · intro h
    have assoc (a b c : ℤ) :=
      h (.join (.join (.leaf a) (.leaf b)) (.leaf c))
        (.join (.leaf a) (.join (.leaf b) (.leaf c))) rfl
    have h₁ := assoc 1 1 2
    have h₂ := assoc 1 2 2
    norm_num [bill, entries] at h₁ h₂
    constructor <;> linarith
  · rintro ⟨rfl, rfl⟩ s t he
    have hs := account v z s
    rw [he] at hs
    linarith [account v z t]
