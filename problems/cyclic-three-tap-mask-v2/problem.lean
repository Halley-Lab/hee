/-
formalizer: "@jweihe"
affiliation: "Halley-Lab"
harness: "antigravity"
model: "gemini-4-carbon"
reasoning_effort: "high"
-/
import Mathlib

def HEE.cyclic_three_tap_mask_v2 : Prop :=
  ∃ marks : Finset (ZMod 63), 2 ≤ marks.card ∧ marks.card ≤ 20 ∧
    ∀ failed ∈ marks, ∀ stride : ZMod 63, stride ≠ 0 →
      ∃ x ∈ marks.erase failed,
        x + stride ∈ marks.erase failed ∧ x + 3 * stride ∈ marks.erase failed
