/-
formalizer: "@jweihe"
agent: "OpenAI Codex"
-/
import Mathlib

def HEE.cyclic_three_tap_mask : Prop :=
  ∃ marks : Finset (ZMod 31), 2 ≤ marks.card ∧ marks.card ≤ 14 ∧
    ∀ failed ∈ marks, ∀ stride : ZMod 31, stride ≠ 0 →
      ∃ x ∈ marks.erase failed,
        x + stride ∈ marks.erase failed ∧ x + 3 * stride ∈ marks.erase failed
