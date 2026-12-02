"""Official challenger: attacks open Python problems on a fixed schedule and records every round.

`hee challenge` (run daily by `.github/workflows/challenge.yml`) gives every open Python problem a round at
ages 0, 1, 7, 30, 90, 180 and 365 days (configurable in `hee.json`), once per challenger: the baseline
local-search solver and every configured model (OpenAI-compatible API, `OPENAI_API_KEY`). A model added
later attacks every open problem at its current milestone. Rounds go to `challenges/<ID>.json`, which the
website shows as "survived N rounds". If a challenger closes a problem, it writes the closing file with
solver `@hee-challenger` and the model in `agent`, so AI results land on the same leaderboard as people.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from hee import llm
from hee.arena import load_arena_snapshot
from hee.config import load_config
from hee.formats import load_record
from hee.history import format_iso, parse_iso
from hee.sandbox import evaluate_solution, search_solution

BOT = "@hee-challenger"
BASELINE = "hee-baseline"
EXAMPLES = {
    "integers": {"val": 5777},
    "diophantine": {"values": [27, 84, 110, 133, 144]},
    "graphs": {"n": 5, "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]]},
    "matrices": {"rows": [[0, 1], [1, 0]]},
    "sequences": {"elements": [0, 2, 3, 7]},
}


def _milestone(age_days: float, schedule: List[int]) -> Optional[int]:
    passed = [d for d in schedule if d <= age_days]
    return max(passed) if passed else None


def _load(path: Path) -> Dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"rounds": []}


def _llm_attempt(model: str, rec: Any, primitives: str) -> Dict[str, Any]:
    want = "an input x with domain(x) True and check(x) True" if rec.claim == "exists" else \
        "an input x with domain(x) True and check(x) False (a counterexample)"
    system = (
        "You are a strong research mathematician and programmer attacking an open problem from Humanity's Endless "
        "Exam. Answer with a JSON object only. Never claim success unless you are confident; a wrong answer is "
        "checked by machine and simply fails."
    )
    user = (
        f"Problem {rec.id} (claim type: {rec.claim}). Find {want}.\n\n```python\n{rec.source_text}\n```\n\n"
        f"The object x is given as JSON, e.g. {json.dumps(EXAMPLES[rec.area])}.\n\n"
        f"Primitive API reference:\n{primitives}\n\n"
        'Return {"found": true, "x": <JSON object>, "method": <one sentence>} or {"found": false, "reason": <one sentence>}.'
    )
    return llm.chat_json(model, system, user)


def run_challenges(repo_root: Path, only: Optional[List[str]] = None, dry_run: bool = False, max_problems: int = 50) -> Dict[str, Any]:
    cfg = load_config(repo_root)["challenger"]
    schedule = sorted(int(d) for d in cfg.get("schedule_days", [0]))
    models = [m for m in cfg.get("models", []) if m]
    challengers = [BASELINE] + (models if llm.available() else [])
    now = datetime.now(timezone.utc).replace(microsecond=0)
    snap = load_arena_snapshot(repo_root)
    doc = repo_root / "docs" / "agents.md"
    primitives = doc.read_text(encoding="utf-8")[:6000] if doc.exists() else ""

    summary: Dict[str, Any] = {"at": format_iso(now), "challengers": challengers, "rounds": [], "solved": []}
    done = 0
    for item in snap["problems"]:
        if done >= max_problems:
            break
        if item["status"] != "open" or item["historical"] or item.get("void") or item["format"] != "python":
            continue
        if only and item["id"] not in only:
            continue
        age = (now - parse_iso(item["opened_at"])).total_seconds() / 86400.0
        milestone = _milestone(age, schedule)
        if milestone is None:
            continue
        record_path = repo_root / "challenges" / f"{item['id']}.json"
        record = _load(record_path)
        tried = {(r.get("model"), r.get("milestone")) for r in record["rounds"]}
        due = [c for c in challengers if (c, milestone) not in tried]
        if not due:
            continue
        done += 1
        rec = load_record(repo_root / item["path"])
        assert rec.py is not None
        for challenger in due:
            entry: Dict[str, Any] = {"at": format_iso(datetime.now(timezone.utc).replace(microsecond=0)),
                                     "model": challenger, "milestone": milestone}
            x, method = None, ""
            try:
                if challenger == BASELINE:
                    hit = search_solution(rec.py, steps=int(cfg.get("baseline_steps", 20000)), seed=7 + milestone)
                    if hit:
                        x, method = hit["solution"], f"hee baseline local search (seed {7 + milestone})"
                else:
                    ans = _llm_attempt(challenger, rec, primitives)
                    if ans.get("found") and isinstance(ans.get("x"), dict):
                        x, method = ans["x"], str(ans.get("method", ""))[:500]
                if x is not None and evaluate_solution(rec.py, x)["is_valid_solution"]:
                    entry.update(result="solved", detail=method)
                else:
                    entry.update(result="survived", detail="claimed a solution that failed verification" if x else "")
                    x = None
            except Exception as exc:  # noqa: BLE001 - a broken round is recorded, never fatal
                entry.update(result="skipped", detail=str(exc)[:300])
                x = None
            record["rounds"].append(entry)
            summary["rounds"].append({"id": item["id"], **entry})
            if x is not None:
                key, suffix = ("witness", ".proof.json") if rec.claim == "exists" else ("counterexample", ".disproof.json")
                closing = rec.path.with_name(rec.id + suffix)
                if not dry_run and not rec.closing_files():
                    closing.write_text(json.dumps({
                        "solver": BOT, "agent": f"{challenger} (HEE challenger, day {milestone})",
                        key: x, "method": method or "HEE challenger round",
                    }, indent=2) + "\n", encoding="utf-8")
                summary["solved"].append({"id": item["id"], "by": challenger})
                break
        if not dry_run:
            record_path.parent.mkdir(parents=True, exist_ok=True)
            record_path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return summary
