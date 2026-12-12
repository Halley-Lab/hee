"""Repository configuration (`hee.json`) and maintainer decisions (`maintainers/decisions.json`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

DEFAULTS: Dict[str, Any] = {
    # Scoring: a formalized original problem gains 0.5 for every full 12 hours it stays open (1 point a day) until
    # the first step; from day `n` of each step `n` it is worth exactly `n` points (no growth in between, nothing
    # beyond the last step). A step may also be `[day, points]`. Difficulty tier k = the k-th step reached (1-5).
    "points_per_period": 0.5,
    "period_hours": 12,
    "point_steps": [5, 10, 20, 30, 50],
    # Base floor: every formalized original problem starts with a 1-pt floor (`max(base_points, survival_points)`),
    # credited to both proposers/formalizers and solvers; each person's (and each AI model's) cumulative base top-up
    # (`max(0, base_points - survival_points)`) is capped at `base_points_cap` (5 pts) per role.
    "base_points": 1,
    "base_points_cap": 5,
    "solver_base_points": 1,
    "solver_base_cap": 5,
    # Before a maintainer reviews and `accept`s an original problem into the benchmark, survival points cap here (tier 1).
    "unreviewed_max_points": 5,
    # Target-free King-of-the-Hill speedup scoring (`MODE = "speedup"`):
    # - Any verified `solution.py` beating `baseline.py` (or the current `main` champion `solution.py`) by at least
    #   `speedup_step_ratio` (1.5x) merges automatically and becomes the new champion.
    # - Solvers earn `speedup_points_per_doubling * log2(same-run gain)` (2.0 pts per 2x doubling, capped at 50 pts).
    # - Proposers/formalizers earn co-discovery credit `min(speedup_proposer_cap, speedup_proposer_base + speedup_proposer_per_doubling * subsequent_doublings)`
    #   once sped up (1-pt base floor when unchallenged), rewarding fertile benchmarks rather than impossible targets.
    "speedup_step_ratio": 1.5,
    "speedup_points_per_doubling": 2.0,
    "speedup_max_points": 50.0,
    "speedup_proposer_base": 1.0,
    "speedup_proposer_per_doubling": 1.0,
    "speedup_proposer_cap": 5.0,
    # An original problem open this many days (tier 1) becomes a benchmark candidate (one maintainer review).
    "benchmark_days": 5,
    # New problem folders a person may add in any 7-day window (drafts included).
    "weekly_new_problems": 10,
    # Classic problems (known open problems): solving a formalized one earns the points of its level.
    "classic_points": {"1": 20, "2": 50},
    "method_required_from": 20,  # points at which a closing JSON must explain its method
    # People.
    "maintainers": [],
    # Automation.
    "challenger": {
        "models": [],
        "schedule_days": [0, 1, 7, 30, 90, 180, 365],  # baseline solver ages (Python problems)
        "max_model_calls_per_run": 10,
        "baseline_steps": 20000,
    },
    "llm_review": {"model": "", "max_per_pr": 3},
}

DECISION_ACTIONS = ("accept", "void", "shelve")


def load_config(repo_root: Path) -> Dict[str, Any]:
    cfg = json.loads(json.dumps(DEFAULTS))
    path = repo_root / "hee.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        for key, val in data.items():
            if isinstance(val, dict) and isinstance(cfg.get(key), dict):
                cfg[key].update(val)
            else:
                cfg[key] = val
    return cfg


def load_decisions(repo_root: Path) -> List[Dict[str, Any]]:
    """Maintainer rulings, one row per problem and action:

    * `{"id": "my-conjecture", "action": "accept", "reviewer": "@jweihe", "date": "2027-01-05"}`: a candidate passed
      the one-time review (meaning, formalization, closing rule, originality) and enters the benchmark (unlocking >5 pts).
    * `{"id": "my-conjecture", "action": "shelve", "reviewer": "@jweihe", "note": "..."}`: a reviewed candidate is not
      admitted to the benchmark and stays permanently capped at `unreviewed_max_points` (5 pts, tier 1) unless later accepted.
    * `{"id": "my-conjecture", "action": "void", "reporter": "@dave", "reason": "...", "ref": "#12"}`: the problem
      is withdrawn (a known result, an unfaithful formalization, or an unattainable/flawed benchmark) and earns nothing.
    """
    path = repo_root / "maintainers" / "decisions.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("decisions", []) if isinstance(data, dict) else data
    for row in rows:
        if row.get("action") not in DECISION_ACTIONS or not row.get("id"):
            raise ValueError(f"maintainers/decisions.json: bad entry {row!r} (actions: {DECISION_ACTIONS}).")
    return rows


def is_maintainer(cfg: Dict[str, Any], handle: str) -> bool:
    handle = handle if handle.startswith("@") else "@" + handle
    return handle.lower() in {h.lower() for h in cfg.get("maintainers", [])}


def load_speedup_overrides(repo_root: Path) -> List[Dict[str, Any]]:
    """Optional maintainer speedup ledger (`maintainers/speedups.json`) for manual/GPU merges:

    Each entry records `{"id": "<problem-id>", "sha": "<commit-sha>", "effective_speedup": 5.3, ...}`.
    """
    path = repo_root / "maintainers" / "speedups.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("records", []) if isinstance(data, dict) else data
    for row in rows:
        spd = row.get("effective_speedup", row.get("speedup"))
        if not row.get("id") or not isinstance(spd, (int, float)) or isinstance(spd, bool) or float(spd) <= 1.0:
            raise ValueError(f"maintainers/speedups.json: bad entry {row!r} (needs id and effective_speedup > 1.0).")
    return rows
