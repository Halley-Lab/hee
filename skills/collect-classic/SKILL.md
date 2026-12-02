---
name: collect-classic
description: Add a known open problem from the literature to Humanity's Endless Exam (HEE) as a classic problem, ideally formalized in Lean, and open a pull request.
---

# Collect a classic problem

Classic problems are open problems that already exist in the literature (Erdős problems, OEIS conjectures, named
conjectures, survey problems). They earn **classic points**, a separate board from original points: the curator
gets collection points once the problem is accepted (text 1, Python 3, Lean 5), and whoever closes it gets the
fixed points of its tier.

1. Check it is not collected yet: `hee ls --all -t classic`, and search for its `source_id`.
2. Choose a stable `source_id`, e.g. `erdos:123`, `oeis:A005150`, `wiki:collatz-conjecture`. One entry per
   source and format.
3. Pick the tier from the source, not from your opinion:
   - `C`: ordinary open problem from a paper, OEIS, or an Erdős problem without a prize;
   - `B`: Erdős problem with a prize, or an open problem named in a survey;
   - `A`: famous named conjecture (Collatz, twin primes, e+π irrational, ...);
   - `Grand`: Millennium-level (hall of fame only, no points).
4. Write the file (Lean is worth the most, because it is checked by machine and has no ambiguity):
   ```lean
   /-
   proposer: "@your-github-handle"
   tag: classic
   tier: C
   source: "Erdős problem #123, https://www.erdosproblems.com/123"
   source_id: "erdos:123"
   statement: One-sentence statement in plain English.
   -/
   import Mathlib

   def HEE_L_0042 : Prop := ...
   ```
   Python: add `TAG = "classic"`, `SOURCE`, `SOURCE_ID`, `TIER`. Text: put the same keys in the front matter.
5. Faithfulness is everything. Formalize exactly the statement in the source (same quantifiers, same ranges, same
   exceptions). If the formalization is wrong, anyone can challenge it and your collection points go to them.
6. Run `hee check <ID>` and `hee review --base origin/main --author <your-login>`, then open a pull request titled
   `Collect <ID>: <source_id>`. A maintainer checks the source and the tier.
