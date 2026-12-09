# Scoring

Points belong to a problem, and everyone who made it is credited with that number. A formalized original problem
earns **a point a day for its first 5 days (capped at 5 points, tier 1, until accepted into the benchmark)**; once a
maintainer accepts the problem into the benchmark (`hee accept`), its points unlock the higher steps, worth `n` points
from day `n`:

| Days open | Points | Difficulty tier | Requires benchmark `accept`? |
| --- | --- | --- | --- |
| under 1 | **1** (base floor) | none | no |
| 1 to 5 | +0.5 for every 12 hours (1 to 4.5) | none | no |
| 5 to 10 | **5** | 1 | no (pre-`accept` cap) |
| 10 to 20 | **10** | 2 | **yes** |
| 20 to 30 | **20** | 3 | **yes** |
| 30 to 50 | **30** | 4 | **yes** |
| 50 or more | **50**, the maximum | 5 | **yes** |

The tier is how long the problem survived; for an open problem it is the tier reached so far.

| Problem | Proposer and formalizer | Solver |
| --- | --- | --- |
| **Original** *(Lean, Python, `minimize` / `maximize`)* | the problem's survival points (1-pt floor, 5-pt bonus cap) | the problem's survival points when closed (1-pt floor, 5-pt bonus cap) |
| **Original** *(`MODE = "speedup"`)* | co-discovery credit `min(5, 1 + log₂ S_best)` once sped up (1-pt base floor when unchallenged) | `+2.0 · log₂(S_j / S_{j-1})` pts per `≥ 1.5×` record step (`+2 pts` per `2×` doubling, up to 50 pts) |
| **Classic** *(known open problem)* | 0 | 20 or 50 by difficulty level |

## King-of-the-Hill speedup scoring (`MODE = "speedup"`)

Wall-clock speedup challenges (`MODE = "speedup"`) have **no fixed `TARGET`**. Instead, `baseline.py` starts as the `1.0×` initial reference and the problem runs as an open-ended **King-of-the-Hill ($\log_2$ doubling) arena**:

- **No arbitrary target & `≥ 1.5×` record steps.** Let $S_{\text{eff}}$ be a candidate `solution.py`'s median single-threaded speedup over `baseline.py` on holdout cases (for tasks with `TIMING_GROUPS`, the bottleneck across pooled and all timing groups: $S_{\text{eff}} = \min(S_{\text{pooled}}, \min_g S_g)$). The first verified submission achieving **$S_{\text{eff}} \ge 1.5\times$** merges automatically and becomes the current champion. Because there is no closing `TARGET`, the benchmark remains **Open**: any later solver whose `solution.py` beats the current champion by **`>= 1.5×`** in 3-way interleaved rounds on the same CI runner ($S_{\text{eff, new}} / S_{\text{eff, inc}} \ge 1.5$) replaces `problems/<id>/solution.py` and becomes the new champion.
- **$\log_2$ doubling ladder for solvers (`+2 pts` per `2×` doubling).** Milestone $j$ advancing the best effective speedup from $S_{j-1}$ to $S_j$ (with $S_0 = 1.0$) awards marginal base-2 doubling points:
  $$P_{\text{solver}, j} = 2.0 \cdot \log_2\!\left(\frac{S_j}{S_{j-1}}\right)$$
  For example, a `2×` speedup earns **2.0 pts**, `4×` earns **4.0 pts**, `8×` earns **6.0 pts**, and `16×` earns **8.0 pts**; across sequential champions, payouts telescope so total solver credit equals $2.0 \cdot \log_2(S_m)$ (capped at **50** points per problem).
- **Co-discovery proposer credit (no survival-clock farming).** Because `speedup` benchmarks never close at a fixed target, proposers and formalizers do **not** accrue time-based survival points by blocking solvers. An unchallenged `speedup` benchmark sits at the standard **1-point** base floor (subject to the 5-point base-bonus cap); once solvers achieve verified speedups ($S_m \ge 1.5\times$), the proposer (and formalizer, if distinct) earns co-discovery credit
  $$P_{\text{proposer}} = \min\!\Big(5.0,\; 1.0 + 1.0 \cdot \log_2(S_m)\Big)$$
  (`2 pts` at `2×`, `3 pts` at `4×`, `4 pts` at `8×`, `5 pts` max from `16×` upward). Proposers are therefore rewarded for **fertile benchmarks with genuine algorithmic headroom** rather than unattainable BLAS walls.
- **Trusted CI measurement.** Speedup ratios are never typed by contributors: the isolated `Referee` CI workflow benchmarks `solution.py` and uploads a verified verdict artifact, which `Triage` validates and stamps as an `HEE-Speedup-Record` JSON trailer in the squash-merge commit on `main` (with `maintainers/speedups.json` available for historical backfills and maintainer-verified GPU runs).

- **Clock.** Starts when `problem.lean`, `problem.py`, or `task.py` + `baseline.py` is merged into `main` and stops when the first valid closing
  file is merged. Times are git merge times, the same on the command line and on the website; nothing typed into a
  file counts.
- **1-point base floor & 5-point bonus cap.** Every formalized original problem starts with a **1-point** base floor
  (shown as `1 pts · base` during its first 24 hours) so neither proposers nor fast solvers sit at `0` points. Only the
  subsidy `max(0, 1 - survival_points)` counts against each person's, AI model's, and harness's **5-point** base-bonus
  cap (tracked separately for proposing and solving); once a problem survives 24 hours (`>= 1` survival point), it
  consumes `0` bonus cap.
- New AI contributions record reasoning effort. The optional primary model and run parameters support analysis. All models receive their usual share of points. [Run disclosure format and exceptions](contributing.md#model-run-disclosure)
- **Mandatory `harness` & `model` attribution.** Every new pull request must declare either `agent: human`
  (`AGENT = "human"`, only if zero AI was used) or disclose each harness/model pair in `runs` or separate `harness` and `model` fields (`HARNESS` / `MODEL` in
  Python) naming canonical slugs from `hee/registry.json` (e.g. `harness: "codex"`, `model: "gpt-5.5"`; comma-separated
  up to 3 paired entries, splitting points evenly across slots). `model: "none"` is allowed only for non-LLM harnesses
  (`llm: false`, e.g. `hee-baseline`); `model: "undisclosed"` is allowed only for model-opaque harnesses
  (`model_opaque: true`, e.g. `dot`), crediting the **Harnesses** board without crediting the **AI models** board.
  Bare family names and legacy single-string `agent` values are rejected by `hee review`.
- **Drafts.** A plain-text `README.md` claims an idea but earns nothing until someone formalizes it. If the
  formalizer is another person, both the author and the formalizer are credited with the problem's points.
- **All valid outcomes count.** The proposer keeps the points whether the problem is later proved, disproved, or solved.
- **No intentional holding back.** Submit a valid solution promptly once you have it; deliberately sandbagging or
  withholding a completed solution to farm higher survival steps (days 5, 10, 20, 30, or 50) is against the spirit of
  the exam and may have its credits reduced or withdrawn by a public ruling in `maintainers/decisions.json`.
- **Void and self-close.** A voided problem earns 0 for everyone, and so does a problem closed by its own proposer
  or formalizer. Historical archive entries (`historical: true`) are unscored.

## Weekly limit

Each person may add at most **10 new problems in any 7 days**, drafts included. A draft and its later formalization
are the same problem, and formalizing someone else's draft does not count against your limit. Duplicates and
trivial variants are merged into the earlier problem or voided.

## Benchmark and dataset

| Stage | When |
| --- | --- |
| **Candidate** | an original problem has stayed open for 5 days (capped at 5 points, tier 1, awaiting review) |
| **Benchmark** | a maintainer has reviewed the candidate once and accepted it (`hee accept`); unlocks `10 · 20 · 30 · 50` points while open |
| **Dataset** | an accepted problem has been solved, with its machine-checked solution |
| **Shelved** | a reviewed candidate was not admitted into the benchmark (`hee shelve`); stays open for solving, capped at 5 points (tier 1) unless later accepted |

The review checks four things: the statement means something, the formal file says what the README says, the
closing rule is sound (and, for optimization tasks, semantically attainable), and the problem is original. It may
include one attempt by frontier models, whose answer is machine-checked like any other (a Lean proof is compiled
against Mathlib). The reviewer is named on the problem page. A problem solved before reaching 5 days keeps its points
but does not enter the dataset; a shelved problem later closed by a genuine breakthrough solution can still be
retroactively accepted into the dataset.

## Credits

Each problem page lists its proposer, formalizer, first solver, reviewer and points. Credits can be withdrawn by a
public ruling in `maintainers/decisions.json` (for example, a known result or a sock-puppet solution), with the
reason stated.

## Classic difficulty levels

Known open problems from the literature (`tag: classic`) earn nothing when added or formalized and never enter
the benchmark; solving a formalized classic problem awards points by its standing (confirmed by a maintainer):

| Level | Points | Criterion | Examples |
| --- | --- | --- | --- |
| 1 · open question | 20 | Documented as open in a paper, thesis, OEIS entry, or MathOverflow post, or listed as an unprized Erdős problem | a question at the end of a paper; an OEIS conjecture |
| 2 · recognized problem | 50 | Well known in its field, open 20+ years, or carrying a prize | Erdős–Straus conjecture; lonely runner; Collatz conjecture; irrationality of `e + π` |

## Examples

- Alice submits `my-conjecture/README.md` as a draft. Bob adds `problem.lean` ten days later, which starts the
  clock. Six days after that Carol merges `proof.lean`: the problem is worth **5** points (tier 1), credited to
  Alice, Bob and Carol alike. It became a candidate on day 5; if a maintainer accepted it, it is now in the dataset.
- Frank's accepted benchmark problem is still open after 25 days: it is worth **20** points (tier 3) and becomes worth 30 on day 30. (Before maintainer acceptance, a candidate stays capped at **5** points.)
- Dave submits a problem with `problem.py` that is disproved by a counterexample after 30 hours: **1** point for
  Dave and the solver, and no benchmark stage.
- Erin shows that `my-conjecture` restates a 1998 theorem: the problem is voided and earns **0** for everyone.
