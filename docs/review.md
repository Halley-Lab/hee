# Review

Review is the bottleneck of an open benchmark, so HEE pushes as much as possible to machines and keeps people for
the decisions only they can make.

```text
pull request ──▶ static checks (CI) ──▶ AI pre-review ──▶ maintainer / reviewer / verifier ──▶ merged ──▶ open to challenges
```

## What each submission needs

| Submission | Static checks | AI pre-review | People |
| --- | --- | --- | --- |
| Python counterexample / example (`.disproof.json`, `.proof.json`) | verified by machine | – | **none**: merged automatically |
| Lean proof (`.proof.lean`, `.disproof.lean`) | lint + Lean CI compiles it against Mathlib | – | a maintainer merges once Lean CI passes |
| New problem (Python, Lean, text) | lint, pre-check, duplicates, baseline solver, ID, author | ✅ | **a maintainer approves** |
| Classic problem | as above + `source_id` deduplication | ✅ source fidelity, tier | a maintainer approves |
| Proof in Markdown (`.proof.md`, `.disproof.md`) | format, author | ✅ proof check | **two verifiers**, or a maintainer |
| Framework change (`hee/`, `.github/`, docs) | tests | – | a maintainer |

**Static checks** (`hee review`, the Referee workflow) block anything malformed: unsafe or oversized Python, Lean
files with `sorry` / `axiom` / `native_decide` or a restated statement, edits to merged files, duplicate IDs or
statements, problems the baseline solver settles, closing files for problems that are not open, a `solver` or
`proposer` that is not the pull-request author, more than 10 open original problems per person, and a missing
`method` once a problem is worth 30 points or more.

**AI pre-review** (`hee llm-review`, posted by the Triage workflow) applies the rubric in
[`skills/review-problem/SKILL.md`](../skills/review-problem/SKILL.md), similar to task checkers such as
Terminal-Bench's `tb tasks check`. It is advisory: it flags known results, imprecise statements, mismatches
between text and code, unfaithful formalizations and gaps in proofs, so that people spend their time on the hard
calls. Contributors can run it locally before submitting.

The Triage workflow runs trusted code from `main` only and reads submitted files as data, so secrets are never
exposed to pull-request code.

## Roles

| Role | Does | Today |
| --- | --- | --- |
| Maintainer | Approves new problems, merges, rules on challenges | @jweihe |
| Reviewer | Approves new problems (precision, originality, classic fidelity and tier) | recruiting later |
| Verifier | Checks proofs no machine can check; two independent verifiers per proof | recruiting later |

Reviewers and verifiers are listed in [`hee.json`](../hee.json). Their GitHub approvals on merged pull requests are
recorded automatically in `maintainers/credits.json` and earn review credit: **+1** per approval that stands,
**−3** when the approved item is later voided or overturned. Nobody reviews or verifies their own work or a
collaborator's. Want to join? Open an issue with the *Join as reviewer / verifier* template.

## Challenges

Anything merged can be challenged by anyone, at any time, with evidence: a known theorem or counterexample, a
duplicate, an imprecise statement, an unfaithful Lean formalization, or an earlier reference for a classic
solution. Use the *Challenge* issue template. A maintainer rules on it and records the ruling in
`maintainers/decisions.json`:

- `void`: the problem is withdrawn. Original: the proposer and solver get 0 for it and the reporter gets 20% of its
  points (at least 1). Classic: the curator's collection points go to the reporter.
- `rediscovered`: a classic solution was already known; its tier points go to the reporter.

Approvers of a voided or overturned item lose review credit. Rulings are public; appeals go to a majority of the
maintainers.

## Anti-gaming summary

| Attack | Defense |
| --- | --- |
| Backdating | Times come from git merges and pull-request creation, never from files |
| Flooding problems | 10 open original problems per person, baseline solver, maintainer approval |
| Restating known results | AI pre-review checks the literature; challenges void them |
| Unprovable-but-true statements farmed forever | 365-point cap per problem |
| Many near-identical variants | structural duplicate check; reviewers reject variants |
| Copying lists of famous problems | Separate classic points, small and reviewed, deduplicated by `source_id` |
| Planting a problem and solving it with a second account | You cannot close your own problem; `method` required from 30 points; maintainers void linked accounts |
| Copying someone's answer from their pull request | The earliest pull request wins (creation time) |
| Impersonation | `proposer` / `solver` must be the pull-request author |
| Fake Lean proofs | Lint + the checker inserts the original statement + `#print axioms` allows only `propext`, `Classical.choice`, `Quot.sound` |
| Exploiting a bug in `hee` primitives | Does not count; report it instead (reporter credit) |
| Bugs in a problem's own code | The code is the statement: a counterexample to the code counts |
| Rubber-stamp reviews | −3 credit per overturned approval; removal from the pool |
