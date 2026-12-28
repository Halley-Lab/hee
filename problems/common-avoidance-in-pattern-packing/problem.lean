/-
formalizer: "@qurore"
affiliation: "Exactory"
harness: "exactory"
model: "gpt-6.3-astra"
reasoning_effort: "max"
run_parameters: {"host":"codex","host_version":"0.180.0","exactory_version":"0.97.0"}
-/
import Mathlib

open MeasureTheory
open scoped ENNReal

namespace HEE.PatternPacking

/-- Both coordinate laws are uniform on the unit interval. -/
def IsPermuton (μ : Measure (ℝ × ℝ)) : Prop :=
  IsProbabilityMeasure μ ∧
  μ.map Prod.fst = volume.restrict (Set.Icc (0 : ℝ) 1) ∧
  μ.map Prod.snd = volume.restrict (Set.Icc (0 : ℝ) 1)

/-- The probability of the pattern with the sample already in increasing
    first-coordinate order. Multiplication by k! gives its usual density. -/
noncomputable def orderedMass {k : ℕ} (τ : Equiv.Perm (Fin k))
    (μ : Measure (ℝ × ℝ)) : ℝ≥0∞ :=
  (Measure.pi (fun _ : Fin k => μ))
    {z : Fin k → ℝ × ℝ | StrictMono (fun i => (z i).1) ∧
      ∀ i j, (z i).2 < (z j).2 ↔ τ i < τ j}

end HEE.PatternPacking

open HEE.PatternPacking

def HEE.common_avoidance_in_pattern_packing : Prop :=
  ∀ k : ℕ, 2 ≤ k → ∀ τ : Equiv.Perm (Fin k),
    ∃ m : ℕ, 2 ≤ m ∧ ∃ σ : Equiv.Perm (Fin m),
      ∀ μ : Measure (ℝ × ℝ), IsPermuton μ →
        (∀ ν : Measure (ℝ × ℝ), IsPermuton ν → orderedMass τ ν ≤ orderedMass τ μ) →
        orderedMass σ μ = 0
