/-
formalizer: "@Cbphcr"
harness: "claude-code, codex"
model: "claude-opus-5-5, gpt-6.2-astra"
reasoning_effort: "xhigh, xhigh"
-/
import Mathlib

namespace HEE.MatchingOverlap

/-- Completions with the given numbers of endpoints left, open arcs,
    crossings still to count, and nestings still to count. -/
def completions : ℕ → ℕ → ℕ → ℕ → ℕ
  | 0, h, c, b => if h = 0 ∧ c = 0 ∧ b = 0 then 1 else 0
  | t + 1, 0, c, b => completions t 1 c b
  | t + 1, h + 1, c, b =>
      completions t (h + 2) c b +
        ∑ j ∈ Finset.range (h + 1),
          if j ≤ c ∧ h - j ≤ b then completions t h (c - j) (b - (h - j)) else 0

end HEE.MatchingOverlap

def HEE.matching_overlap_log_concavity : Prop :=
  ∀ n c b : ℕ, c + b + 2 ≤ n.choose 2 →
    let A := HEE.MatchingOverlap.completions (2 * n) 0
    A c (b + 2) * A (c + 2) b ≤ A (c + 1) (b + 1) ^ 2
