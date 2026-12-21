"""Pull-request triage and automated admission (`.github/workflows/triage.yml`).

Security model: this code always runs from `main` and never executes problem or solution code (neither from a pull
request nor from `main`). `Referee` and `Lean` run in isolated read-only `pull_request` runners. Once they succeed on a
pull request's exact head commit (`--match-head-commit`):

* **Drafts**, **Lean problems and formalizations**, and **all valid closing files** (`proof.lean`,
  `disproof.lean`, `counterexample.json`, `witness.json`, `solution.py`) are merged automatically.
* **Executable problem code** (`problem.py`, `task.py`, `baseline.py`) is labeled `executable` + `needs-review`
  and waits for a maintainer: once merged it runs inside the challenger, so a person reads it first.
* **Classic problem additions / formalizations** and **framework changes** get labeled (`classic`,
  `needs-review`, `framework`) and wait for a maintainer.
* Optional AI review (`--ai-review`) can be triggered manually on any pull request.
"""

from __future__ import annotations

import ast
import base64
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Set, Tuple

from hee.arena import decision_participants, parse_steps, problem_speedup_state, score_hours, speedup_closures
from hee.config import DECISION_ACTIONS, is_maintainer, load_config, load_decisions, load_speedup_overrides
from hee.formats import (
    ALL_FORMAL_FILES,
    ALLOWED_PROBLEM_FILES,
    BASELINE_FILE,
    CLOSER_FILES,
    README_FILE,
    SOLUTION_FILE,
    TASK_FILE,
    Record,
    load_record,
    read_closer,
)
from hee.history import SPEEDUP_TRAILER_PREFIX, added_commits
from hee.optimize import MIN_SPEEDUP_STEP, _const_map, parse_solution_meta, speedup_doublings
from hee.registry import check_attribution
from hee.sandbox import ID_RE, parse_front_matter

MARKER = "<!-- hee-triage -->"
# Formal files that are Python code executed by workflows on `main` (challenger) once merged.
EXECUTABLE_FILES = ("problem.py", TASK_FILE, BASELINE_FILE)


def gh(*args: str, input_text: str = "") -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, input=input_text or None).stdout


def gh_json(path: str) -> Any:
    return json.loads(gh("api", path))


def _fetch(repo: str, path: str, sha: str) -> str:
    data = json.loads(gh("api", f"repos/{repo}/contents/{path}?ref={sha}"))
    return base64.b64decode(data["content"]).decode("utf-8")


def _same(a: str, b: str) -> bool:
    return a.lstrip("@").lower() == b.lstrip("@").lower()


def _open_problem_points(repo_root: Path, rec: Record, cfg: Dict[str, Any]) -> float:
    """Compute an open original problem's current points purely from git commit timestamps (zero code execution)."""
    if rec.tag != "original" or rec.historical or rec.formal_path is None:
        return 0.0
    if rec.opt is not None and rec.opt.mode == "speedup":
        return 0.0
    now = datetime.now(timezone.utc).replace(microsecond=0)
    accepted = False
    for d in load_decisions(repo_root):
        if d["id"] != rec.id:
            continue
        if d["action"] == "void":
            return 0.0
        if d["action"] in ("accept", "shelve"):
            accepted = d["action"] == "accept"
    commits = added_commits(repo_root)
    opened = commits.get(rec.formal_path.relative_to(repo_root).as_posix(), (now, ""))[0]
    if rec.opt is not None:
        base_dt = commits.get(rec.opt.baseline_path.relative_to(repo_root).as_posix(), (now, ""))[0]
        opened = max(opened, base_dt)
    hours = max(0.0, (now - opened).total_seconds() / 3600.0)
    steps = parse_steps(cfg["point_steps"])
    raw_surv = score_hours(hours, float(cfg["points_per_period"]), float(cfg["period_hours"]), steps)
    unrev_cap = float(cfg.get("unreviewed_max_points", steps[0][1] if steps else 5.0))
    surv = raw_surv if accepted else min(raw_surv, unrev_cap)
    return max(float(cfg.get("base_points", 1.0)), surv)


def _check_closing_policy(repo_root: Path, rec: Record, solver: str, method: str, author: str, field_hint: str) -> Tuple[bool, str]:
    cfg = load_config(repo_root)
    if not _same(solver, author) and not is_maintainer(cfg, author):
        return False, f"solver {solver} must be the pull-request author @{author}."
    if rec.tag == "original" and (_same(solver, rec.proposer) or (rec.formalizer and _same(solver, rec.formalizer))):
        return False, "you cannot close a problem you proposed or formalized."
    pts = _open_problem_points(repo_root, rec, cfg)
    if pts >= float(cfg["method_required_from"]) and len(method or "") < 20:
        return False, f"{rec.id} is worth {pts:g} points; add a {field_hint} explaining how you found it."
    return True, ""


def verify_json_closing_static(repo_root: Path, pid: str, cname: str, text: str, author: str) -> Tuple[bool, str]:
    """Pure static/schema check on `counterexample.json` / `witness.json` without executing `problem.py` (`Referee` runs it)."""
    pdir = repo_root / "problems" / pid
    if not pdir.is_dir():
        return False, f"{pid} is not a problem on main."
    rec = load_record(pdir)
    if rec.is_draft:
        return False, f"{pid} is still an unformalized draft."
    if rec.closing_files():
        return False, f"{pid} is already closed."
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp) / cname
        tmp_path.write_text(text, encoding="utf-8")
        try:
            info = read_closer(rec, tmp_path, run_bench=False)
            if not rec.historical:
                check_attribution(info["raw_attribution"], f"{pid}/{cname}", strict=True)
        except Exception as exc:  # noqa: BLE001
            return False, f"{pid}/{cname}: {exc}"
    ok, err = _check_closing_policy(repo_root, rec, info["solver"], info.get("method", ""), author, "'method' field")
    if not ok:
        return False, err
    return True, f"{pid}/{cname}: static checks passed for {info['solver']}."


def verify_machine_closing(repo_root: Path, pid: str, cname: str, text: str, author: str) -> Tuple[bool, str]:
    """Verify a submitted Python closing JSON (`counterexample.json` or `witness.json`) in an isolated subprocess."""
    pdir = repo_root / "problems" / pid
    if not pdir.is_dir():
        return False, f"{pid} is not a problem on main."
    rec = load_record(pdir)
    if rec.is_draft:
        return False, f"{pid} is still an unformalized draft."
    if rec.closing_files():
        return False, f"{pid} is already closed."
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp) / cname
        tmp_path.write_text(text, encoding="utf-8")
        try:
            info = read_closer(rec, tmp_path, run_bench=True)
            if not rec.historical:
                check_attribution(info["raw_attribution"], f"{pid}/{cname}", strict=True)
        except Exception as exc:  # noqa: BLE001
            return False, f"{pid}/{cname}: {exc}"
    ok, err = _check_closing_policy(repo_root, rec, info["solver"], info.get("method", ""), author, "'method' field")
    if not ok:
        return False, err
    return True, f"{pid}/{cname}: verified {info['outcome']} by {info['solver']}."


def verify_optimize_closing_static(
    repo_root: Path, pid: str, cname: str, text: str, author: str, status: str = "added"
) -> Tuple[bool, str]:
    """Pure AST/metadata checks on `solution.py` without executing untrusted PR code (`Referee` benchmarks it)."""
    pdir = repo_root / "problems" / pid
    if not pdir.is_dir():
        return False, f"{pid} is not a problem on main."
    rec = load_record(pdir)
    if rec.fmt != "optimize" or rec.opt is None:
        return False, f"{pid} is not an optimization problem."
    if rec.runtime == "gpu":
        return False, f"{pid} uses `runtime: gpu` and requires maintainer verification."
    if rec.opt.mode == "speedup":
        sp = problem_speedup_state(repo_root, rec, rev="HEAD")
        if sp["closed"] or sp["self_closed"]:
            return False, f"{pid} is already closed."
        has_existing = bool(rec.closing_files())
        if has_existing and status != "modified":
            return False, f"{pid}/{cname}: expected modified status on existing partial solution, got {status}."
        if not has_existing and status != "added":
            return False, f"{pid}/{cname}: expected added status, got {status}."
    else:
        if rec.closing_files() or status != "added":
            return False, f"{pid} is already closed."
    try:
        meta = parse_solution_meta(text, f"{pid}/{cname}", rec.historical)
        if not rec.historical:
            check_attribution(meta["raw_attribution"], f"{pid}/{cname}", strict=True)
    except Exception as exc:  # noqa: BLE001
        return False, f"{pid}/{cname}: {exc}"
    ok, err = _check_closing_policy(repo_root, rec, meta["solver"], meta.get("method", ""), author, "`METHOD` string")
    if not ok:
        return False, err
    return True, f"{pid}/{cname}: static checks passed for {meta['solver']}."


def _classify_pr_files(
    repo_root: Path, repo: str, sha: str, files: List[Dict[str, Any]], author: str = ""
) -> Tuple[Set[str], bool, bool]:
    """Return `(labels, eligible_for_automerge, needs_lean_ci)` without executing any problem or PR code."""
    labels: Set[str] = set()
    eligible = 0 < len(files) < 100
    if len(files) >= 100:
        labels.add("needs-review")
    needs_lean = False

    for f in files:
        path, status = f["filename"], f["status"]
        if path.endswith(".lean") or path.startswith("lean/") or path == "hee/lean.py":
            needs_lean = True
        if not path.startswith("problems/"):
            labels.add("framework")
            eligible = False
            continue
        parts = Path(path).parts
        allowed_mod = (
            status == "modified" and len(parts) == 3 and bool(ID_RE.match(parts[1])) and parts[2] == SOLUTION_FILE
        )
        if (status != "added" and not allowed_mod) or len(parts) != 3 or not ID_RE.match(parts[1]) or parts[2] not in ALLOWED_PROBLEM_FILES:
            labels.add("needs-review")
            eligible = False
            continue
        pid, fname = parts[1], parts[2]
        if fname == README_FILE:
            raw, _ = parse_front_matter(_fetch(repo, path, sha))
            if raw.get("tag") == "classic" or raw.get("historical", "").lower() in ("true", "1", "yes"):
                labels.add("classic")
                labels.add("needs-review")
                eligible = False
            else:
                labels.add("draft")
            if raw.get("runtime", "").strip().lower() == "gpu":
                labels.add("gpu")
                labels.add("needs-review")
                eligible = False
        elif fname in ALL_FORMAL_FILES:
            if fname in (TASK_FILE, BASELINE_FILE):
                labels.add("optimize")
                if fname == TASK_FILE:
                    try:
                        task_consts = _const_map(ast.parse(_fetch(repo, path, sha), filename=path))
                    except (subprocess.SubprocessError, OSError, ValueError, KeyError, SyntaxError):
                        task_consts = {}
                    if str(task_consts.get("MODE", "")).strip() == "speedup":
                        labels.add("speedup")
            else:
                labels.add("lean" if fname.endswith(".lean") else "python")
            labels.discard("draft")
            if fname in EXECUTABLE_FILES:
                labels.add("executable")
                labels.add("needs-review")
                eligible = False
            main_dir = repo_root / "problems" / pid
            if main_dir.is_dir():
                mrec = load_record(main_dir, include_formal=False)
                if mrec.tag == "classic" or mrec.historical:
                    labels.add("classic")
                    labels.add("needs-review")
                    eligible = False
                if mrec.runtime == "gpu":
                    labels.add("gpu")
                    labels.add("needs-review")
                    eligible = False
                # A Lean restatement added to an existing Python problem requires maintainer fidelity review.
                if fname == "problem.lean" and (main_dir / "problem.py").is_file():
                    labels.add("needs-review")
                    eligible = False
        elif fname in CLOSER_FILES:
            labels.add("solution")
            main_dir = repo_root / "problems" / pid
            if not main_dir.is_dir():
                labels.add("needs-review")
                eligible = False
            elif fname == SOLUTION_FILE:
                if load_record(main_dir, include_formal=False).runtime == "gpu":
                    labels.add("gpu")
                    labels.add("needs-review")
                    eligible = False
                else:
                    if status == "modified":
                        mrec_full = load_record(main_dir)
                        if (
                            mrec_full.opt is None
                            or mrec_full.opt.mode != "speedup"
                            or problem_speedup_state(repo_root, mrec_full, rev="HEAD")["closed"]
                        ):
                            labels.add("needs-review")
                            eligible = False
                    if eligible and author:
                        ok, _ = verify_optimize_closing_static(
                            repo_root, pid, fname, _fetch(repo, path, sha), author, status=status
                        )
                        if not ok:
                            labels.add("needs-review")
                            eligible = False
            elif fname.endswith(".json") and eligible and author:
                ok, _ = verify_json_closing_static(repo_root, pid, fname, _fetch(repo, path, sha), author)
                if not ok:
                    eligible = False
            elif fname.endswith(".lean"):
                mrec_full = load_record(main_dir)
                if mrec_full.is_draft or mrec_full.closing_files():
                    eligible = False
    return labels, eligible, needs_lean


def _checks_passed(repo: str, sha: str, needs_lean: bool) -> bool:
    data = gh_json(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")
    latest: Dict[str, Dict[str, Any]] = {}
    for r in sorted(data.get("check_runs", []), key=lambda x: int(x.get("id", 0))):
        if r.get("name"):
            latest[r["name"]] = r

    def ok(name: str) -> bool:
        run = latest.get(name)
        return bool(run and run.get("status") == "completed" and run.get("conclusion") == "success")

    return ok("referee") and (not needs_lean or ok("lean"))


def _apply_labels(repo: str, number: int, labels: Set[str]) -> None:
    for label in sorted(labels):
        try:
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)
        except subprocess.CalledProcessError:
            gh("label", "create", label, "--repo", repo, "--force")
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)


def _request_manual_reviewers(
    repo: str, pr: Dict[str, Any], roster: List[str], required_approvals: int = 1
) -> List[str]:
    """Request up to two people, preferring the first name and rotating peers by PR number."""
    primary, *peers = dict.fromkeys(login.lower() for login in roster)
    author = pr["user"]["login"].lower()
    if author == primary and required_approvals <= 1:
        return []
    number = pr["number"]
    offset = number % len(peers) if peers else 0
    order = [primary, *peers[offset:], *peers[:offset]]
    endpoint = f"repos/{repo}/pulls/{number}"
    involved = {user["login"].lower() for user in pr["requested_reviewers"]}
    reviewed = gh("api", "--paginate", f"{endpoint}/reviews?per_page=100", "--jq",
                  '.[] | select(.state != "PENDING") | .user.login // empty')
    involved.update(set(reviewed.lower().split()) & set(order))
    involved.discard(author)
    slots = 2 - len(involved)
    if slots <= 0:
        return []

    collaborators = gh("api", "--paginate", f"repos/{repo}/collaborators?per_page=100", "--jq", ".[].login")
    available = set(collaborators.lower().split()) - involved - {author}
    selected = [login for login in order if login in available][:slots]
    if selected:
        gh("api", "--method", "POST", f"{endpoint}/requested_reviewers", "--input", "-",
           input_text=json.dumps({"reviewers": selected}))
    return selected


def _review_states(reviews: List[Dict[str, Any]], allowed: Set[str]) -> Dict[str, Tuple[str, str]]:
    decisions = {}
    for review in sorted(reviews, key=lambda r: r["id"]):
        login = (review.get("user") or {}).get("login", "").lower()
        state = review["state"]
        if login in allowed and state in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            decisions[login] = (state, review.get("commit_id"))
    return decisions


def _manual_approval_status(
    pr: Dict[str, Any],
    reviews: List[Dict[str, Any]],
    maintainers: List[str],
    required_approvals: int = 1,
) -> Tuple[bool, str]:
    ordered = [name.lstrip("@").lower() for name in maintainers if name.strip()]
    author = pr["user"]["login"].lower()
    allowed = set(ordered) - {author}
    decisions = _review_states(reviews, allowed)
    if any(state == "CHANGES_REQUESTED" for state, _ in decisions.values()):
        return False, "Changes requested on this revision"
    approvals = sum(item == ("APPROVED", pr["head"]["sha"]) for item in decisions.values())
    is_primary = bool(ordered) and author == ordered[0]
    if is_primary:
        need = max(0, required_approvals - 1)
        if need == 0:
            return True, "Owner PR passed machine checks"
        if approvals >= need:
            return True, f"Owner + maintainer approved this speedup revision ({approvals + 1}/{required_approvals})"
        return (
            False,
            f"Speedup problem: {need} peer maintainer approval required ({approvals + 1}/{required_approvals})",
        )
    if required_approvals <= 1:
        if approvals >= 1:
            return True, "Maintainer approved this revision"
        return False, "One maintainer approval required on this revision"
    if approvals >= required_approvals:
        return True, f"Two maintainers approved this speedup revision ({approvals}/{required_approvals})"
    return (
        False,
        f"Speedup problem: {required_approvals} maintainer approvals required on this revision ({approvals}/{required_approvals})",
    )


def _approved_for_manual(
    pr: Dict[str, Any],
    reviews: List[Dict[str, Any]],
    maintainers: List[str],
    required_approvals: int = 1,
) -> bool:
    return _manual_approval_status(pr, reviews, maintainers, required_approvals=required_approvals)[0]


RULING_FILES = {"maintainers/decisions.json": "decisions", "maintainers/speedups.json": "records"}


def _ruling_conflict(
    root: Path, repo: str, pr: Dict[str, Any], files: List[Dict[str, Any]], reviews: List[Dict[str, Any]]
) -> str:
    """Check new rulings against trusted main and authenticated GitHub identities."""
    author = pr["user"]["login"].lower()
    sha = pr["head"]["sha"]
    maintainers = {h.lstrip("@").lower() for h in load_config(root)["maintainers"]}
    states = _review_states(reviews, maintainers - {author})
    signed = {login for login in maintainers if login == author or states.get(login) == ("APPROVED", sha)}
    for f in files:
        path = f["filename"]
        if f.get("previous_filename") in RULING_FILES or (path in RULING_FILES and f["status"] not in ("added", "modified")):
            return "Keep the ruling history intact"
        if path not in RULING_FILES:
            continue
        key = RULING_FILES[path]
        old = load_decisions(root) if key == "decisions" else load_speedup_overrides(root)
        try:
            data = json.loads(_fetch(repo, path, sha))
        except ValueError:
            return f"Invalid JSON in {path}"
        rows = data.get(key) if isinstance(data, dict) else data
        if not isinstance(rows, list) or rows[:len(old)] != old:
            return "Append rulings after the existing history on main"
        for row in rows[len(old):]:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not ID_RE.fullmatch(row["id"]):
                return "Invalid ruling"
            pid = row["id"]
            if key == "decisions" and row.get("action") not in DECISION_ACTIONS:
                return "Invalid ruling action"
            if not (root / "problems" / pid / README_FILE).is_file():
                return "Decisions must refer to an existing problem on main"
            rec = load_record(root / "problems" / pid)
            if key == "records":
                measured = row.get("effective_speedup", row.get("speedup"))
                if (not rec.opt or rec.opt.mode != "speedup" or isinstance(measured, bool)
                        or not isinstance(measured, (float, int)) or not math.isfinite(measured) or measured <= 1):
                    return f"Invalid speedup measurement for {pid}"
            participants = decision_participants(root, rec)
            if any(entry["filename"].startswith(f"problems/{pid}/") for entry in files):
                participants.add(author)
            independent = signed - participants
            # A void reporter may be any user. The ruling still needs a disinterested maintainer.
            if key == "decisions" and row.get("action") == "void":
                if not independent:
                    return f"{pid} needs an independent maintainer to confirm the void"
            elif str(row.get("reviewer", "")).lstrip("@").lower() not in independent:
                return f"{pid} needs its independent reviewer to author or approve this revision"
    return ""


def _round_conflict(repo_root: Path, repo: str, sha: str, files: List[Dict[str, Any]]) -> str:
    """Recheck round transitions against current main before honoring a manual approval."""
    for f in files:
        parts = Path(f["filename"]).parts
        if len(parts) != 3 or parts[0] != "problems" or not ID_RE.match(parts[1]):
            continue
        pid, name = parts[1:]
        if name == SOLUTION_FILE and pid in speedup_closures(repo_root):
            return f"{pid} is already closed"
        if name != TASK_FILE or f["status"] != "added":
            continue
        task = _const_map(ast.parse(_fetch(repo, f["filename"], sha)))
        previous = task.get("SUPERSEDES")
        if previous:
            if not isinstance(previous, str) or not ID_RE.fullmatch(previous):
                return "Invalid SUPERSEDES declaration"
            source = repo_root / "problems" / previous / SOLUTION_FILE
            if not source.is_file() or previous in speedup_closures(repo_root):
                return f"{previous} is no longer an open round with a champion"
            baseline = _fetch(repo, f"problems/{pid}/{BASELINE_FILE}", sha)
            if baseline != source.read_text(encoding="utf-8"):
                return f"Champion changed on {previous}. Update the baseline and rerun Referee."
    return ""


def _load_verified_speedup_records(
    repo_root: Path, repo: str, sha: str, files: List[Dict[str, Any]]
) -> Tuple[bool, List[Dict[str, Any]], str]:
    """Read and validate Referee's `referee-verdict.json` artifact when merging a `speedup` `solution.py` PR."""
    speedup_pids: List[str] = []
    for f in files:
        parts = Path(f["filename"]).parts
        if len(parts) == 3 and parts[0] == "problems" and ID_RE.match(parts[1]) and parts[2] == SOLUTION_FILE:
            pdir = repo_root / "problems" / parts[1]
            if pdir.is_dir():
                rec = load_record(pdir)
                if rec.opt is not None and rec.opt.mode == "speedup":
                    speedup_pids.append(parts[1])
    if not speedup_pids:
        return True, [], ""

    try:
        runs_resp = gh_json(f"repos/{repo}/actions/workflows/referee.yml/runs?head_sha={sha}&status=completed&per_page=20")
        succ = [
            r for r in runs_resp.get("workflow_runs", [])
            if r.get("head_sha") == sha and r.get("conclusion") == "success"
        ]
        if not succ:
            return False, [], "Waiting for Referee verdict artifact on head SHA"
        run_id = sorted(succ, key=lambda r: int(r.get("id", 0)))[-1]["id"]
        with tempfile.TemporaryDirectory() as tmp:
            gh("run", "download", str(run_id), "--repo", repo, "-n", "referee-verdict", "-D", tmp)
            vpath = Path(tmp) / "referee-verdict.json"
            if not vpath.is_file():
                found = list(Path(tmp).rglob("referee-verdict.json"))
                if not found:
                    return False, [], "Missing referee-verdict.json in Referee workflow artifact"
                vpath = found[0]
            verdict = json.loads(vpath.read_text(encoding="utf-8"))
    except (subprocess.SubprocessError, OSError, ValueError, KeyError) as exc:
        return False, [], f"Could not load Referee verdict artifact: {exc}"

    # The artifact comes from the GitHub Actions workflow run already matched by `head_sha == sha`;
    # on `pull_request` checkouts without `HEAD_SHA`, `git rev-parse HEAD` is the synthetic merge ref `refs/pull/N/merge`.
    if verdict.get("errors"):
        return False, [], "Referee verdict contains errors"

    by_id = {
        str(r["id"]): r
        for r in (verdict.get("speedup_records") or [])
        if isinstance(r, dict) and isinstance(r.get("id"), str)
    }
    cfg = load_config(repo_root)
    step_ratio = float(cfg.get("speedup_step_ratio", MIN_SPEEDUP_STEP))
    validated: List[Dict[str, Any]] = []
    for pid in speedup_pids:
        raw = by_id.get(pid)
        if not raw:
            return False, [], f"Referee verdict missing speedup record for {pid}"
        rec = load_record(repo_root / "problems" / pid)
        assert rec.opt is not None
        cur = problem_speedup_state(repo_root, rec, rev="HEAD")
        if cur["closed"]:
            return False, [], f"{pid} is already closed on main"
        try:
            eff = float(raw["effective_speedup"])
            pooled = float(raw.get("pooled_speedup", eff))
        except (KeyError, TypeError, ValueError):
            return False, [], f"Invalid speedup numbers in Referee verdict for {pid}"
        if not (math.isfinite(eff) and math.isfinite(pooled) and eff >= step_ratio):
            return False, [], f"Speedup {eff}x below minimum {step_ratio:g}x for {pid}"
        clean_rec: Dict[str, Any] = {
            "id": pid,
            "outcome": "record",
            "effective_speedup": round(eff, 3),
            "pooled_speedup": round(pooled, 3),
            "doublings": speedup_doublings(eff),
        }
        if cur["milestones"]:
            # A passing run against an earlier champion cannot authorize a later replacement.
            digest = hashlib.sha256((rec.dir / SOLUTION_FILE).read_text(encoding="utf-8").encode()).hexdigest()
            if raw.get("incumbent_sha256") != digest:
                return False, [], f"Missing or stale incumbent for {pid}. Re-run Referee on current main."
            try:
                incumbent = float(raw["incumbent_speedup"])
                gain = float(raw["improvement_over_incumbent"])
            except (KeyError, TypeError, ValueError):
                return False, [], f"Missing head-to-head timing for {pid}"
            if not (math.isfinite(incumbent) and incumbent > 0 and math.isfinite(gain) and gain >= step_ratio):
                return False, [], f"Invalid head-to-head timing or gain below {step_ratio:g}x on {pid}"
            # Each factor was rounded independently to three decimal places.
            if abs(eff - incumbent * gain) > 0.0005 * (1 + incumbent + gain) + 1e-6:
                return False, [], f"Inconsistent head-to-head timing for {pid}"
            clean_rec.update(incumbent_sha256=digest, incumbent_speedup=round(incumbent, 3),
                             improvement_over_incumbent=round(gain, 3))
        elif any(k in raw for k in ("incumbent_sha256", "incumbent_speedup", "improvement_over_incumbent")):
            return False, [], f"Unexpected incumbent for {pid}"
        if isinstance(raw.get("group_speedups"), dict) and raw["group_speedups"]:
            clean_rec["group_speedups"] = {
                str(k): round(float(v), 3) for k, v in raw["group_speedups"].items()
            }
        validated.append(clean_rec)
    return True, validated, ""


def _merge_with_retry(
    repo: str,
    number: int,
    sha: str,
    delays: Tuple[float, ...] = (2.0, 4.0, 8.0),
    *,
    subject: str = "",
    body: str = "",
) -> bool:
    """Squash-merge an admitted PR, retrying briefly while GitHub indexes the status check."""
    extra_args: List[str] = []
    if subject:
        extra_args.extend(["--subject", subject])
    if body:
        extra_args.extend(["--body", body])
    for attempt in range(len(delays) + 1):
        try:
            gh(
                "pr", "merge", str(number),
                "--repo", repo,
                "--squash",
                "--delete-branch=false",
                "--match-head-commit", sha,
                *extra_args,
            )
            return True
        except subprocess.CalledProcessError as exc:
            current = gh_json(f"repos/{repo}/pulls/{number}")
            if current["head"]["sha"] != sha or current["state"] != "open":
                return False
            if attempt < len(delays):
                time.sleep(delays[attempt])
                continue
            detail = (exc.stderr or exc.stdout or "").strip()
            if detail:
                print(f"gh pr merge #{number} failed: {detail}", file=sys.stderr)
            raise
    return False


def triage(repo_root: Path, repo: str, number: int, ai_review: bool = False, publish_gate: bool = False) -> Dict[str, Any]:
    pr = gh_json(f"repos/{repo}/pulls/{number}")
    if pr.get("state") != "open" or pr.get("draft") or pr["base"]["ref"] != "main":
        return {"pr": number, "merged": False, "skipped": True}
    author, sha = pr["user"]["login"], pr["head"]["sha"]
    pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/pulls/{number}/files?per_page=100"))
    files = [entry for page in pages for entry in page]
    complete = len(files) == len({f["filename"] for f in files}) == pr["changed_files"]
    if complete:
        labels, eligible, needs_lean = _classify_pr_files(repo_root, repo, sha, files, author=author)
    else:
        labels, eligible, needs_lean = {"needs-review"}, False, False
    _apply_labels(repo, number, labels)

    required_approvals = 2 if "speedup" in labels else 1
    result: Dict[str, Any] = {
        "pr": number, "author": author, "sha": sha, "eligible": eligible, "needs_lean": needs_lean,
        "labels": sorted(labels), "required_approvals": 0 if eligible else required_approvals, "merged": False,
    }

    if not complete:
        result["reason"] = "GitHub returned an incomplete file list; manual inspection required."

    roster = os.environ.get("HEE_PR_REVIEWERS", "").split()
    has_ruling = any(f["filename"] in RULING_FILES or f.get("previous_filename") in RULING_FILES for f in files)
    if not eligible and roster:
        result["requested_reviewers"] = _request_manual_reviewers(
            repo, pr, roster, required_approvals=2 if has_ruling else required_approvals
        )

    checks_ok = _checks_passed(repo, sha, needs_lean) if complete else False
    speedup_ok = True
    speedup_records: List[Dict[str, Any]] = []
    speedup_err = ""
    if eligible and checks_ok and complete:
        speedup_ok, speedup_records, speedup_err = _load_verified_speedup_records(repo_root, repo, sha, files)

    if publish_gate:
        admitted = eligible and checks_ok and speedup_ok
        reason = "Machine checks passed" if admitted else (speedup_err or "Waiting for machine checks")
        if not complete:
            reason = "Incomplete GitHub file list"
        elif not eligible and checks_ok:
            review_pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/pulls/{number}/reviews?per_page=100"))
            reviews = [review for page in review_pages for review in page]
            maintainers = load_config(repo_root)["maintainers"]
            admitted, reason = _manual_approval_status(
                pr, reviews, maintainers, required_approvals=required_approvals
            )
            if admitted and has_ruling:
                conflict = _ruling_conflict(repo_root, repo, pr, files, reviews)
                if conflict:
                    admitted, reason = False, conflict
            if admitted and labels.intersection({"speedup", "solution"}):
                conflict = _round_conflict(repo_root, repo, sha, files)
                if conflict:
                    admitted, reason = False, conflict
        gh("api", "-X", "POST", f"repos/{repo}/statuses/{sha}", "-f", "context=HEE admission",
           "-f", "state=" + ("success" if admitted else "pending"), "-f", f"description={reason[:140]}")
    if eligible and checks_ok and speedup_ok and not ai_review:
        merge_subject = ""
        merge_body = ""
        if speedup_records:
            clean_title = (pr.get("title") or f"PR #{number}").replace(SPEEDUP_TRAILER_PREFIX, "").strip()
            merge_subject = f"{clean_title} (#{number})"
            merge_body = "\n".join(
                f"{SPEEDUP_TRAILER_PREFIX} {json.dumps(r, separators=(',', ':'))}" for r in speedup_records
            )
            result["speedup_records"] = speedup_records
        if not _merge_with_retry(repo, number, sha, subject=merge_subject, body=merge_body):
            result["skipped"] = "pull request changed during merge"
            return result
        result["merged"] = True
        note = ""
        if speedup_records:
            parts = [
                f"`{r['id']}`: **{r['effective_speedup']:g}×** vs baseline"
                + (f", **{r['improvement_over_incumbent']:g}×** vs incumbent" if "incumbent_speedup" in r else "")
                for r in speedup_records
            ]
            note = " (" + ", ".join(parts) + ")"
        gh("pr", "comment", str(number), "--repo", repo, "--body", MARKER + f"\n✅ Passed automated checks and merged{note}.")
        return result

    if ai_review and complete:
        from hee.llm_review import level_disputed, render, review_text

        cfg = load_config(repo_root)
        model = cfg["llm_review"].get("model") or "gpt-6.3-astra"
        by_pid: Dict[str, Dict[str, str]] = {}
        for f in files:
            parts = Path(f["filename"]).parts
            if len(parts) == 3 and parts[0] == "problems" and ID_RE.match(parts[1]):
                by_pid.setdefault(parts[1], {})[parts[2]] = _fetch(repo, f["filename"], sha)
        reviews = []
        for pid, fmap in list(by_pid.items())[: int(cfg["llm_review"].get("max_per_pr", 3))]:
            readme_txt = fmap.get(README_FILE) or (
                (repo_root / "problems" / pid / README_FILE).read_text(encoding="utf-8")
                if (repo_root / "problems" / pid / README_FILE).is_file() else ""
            )
            fname = (
                "problem.lean" if "problem.lean" in fmap
                else ("problem.py" if "problem.py" in fmap else (TASK_FILE if TASK_FILE in fmap else ""))
            )
            ftext = fmap.get(fname, "")
            if fname == TASK_FILE and BASELINE_FILE in fmap:
                ftext = ftext + f"\n\n# --- {BASELINE_FILE} ---\n" + fmap[BASELINE_FILE]
            reviews.append(review_text(repo_root, pid, readme_txt, fname, ftext, model))
        if reviews:
            if level_disputed(reviews):
                _apply_labels(repo, number, {"level-disputed"})
            gh("pr", "comment", str(number), "--repo", repo, "--body", (MARKER + "\n" + render(reviews, model))[:60000])
    return result


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m hee.triage")
    parser.add_argument("action", choices=["triage", "automerge"])
    parser.add_argument("--pr", type=int, default=0, help="Pull-request number (0: resolve from --sha)")
    parser.add_argument("--sha", default="", help="Head commit SHA from workflow_run")
    parser.add_argument("--ai-review", action="store_true")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--publish-gate", action="store_true")
    args = parser.parse_args()

    pr_num = args.pr
    if not pr_num and args.sha:
        pulls = gh_json(f"repos/{args.repo}/commits/{args.sha}/pulls")
        open_prs = [p["number"] for p in pulls if p.get("state") == "open" and p.get("head", {}).get("sha") == args.sha and p["base"]["ref"] == "main"]
        if not open_prs:
            all_open = gh_json(f"repos/{args.repo}/pulls?state=open&per_page=100")
            open_prs = [p["number"] for p in all_open if (p.get("head") or {}).get("sha") == args.sha and p["base"]["ref"] == "main"]
        if not open_prs:
            print(json.dumps({"merged": False, "skipped": "no open PR for sha"}))
            return 0
        pr_num = open_prs[0]

    print(json.dumps(triage(Path.cwd(), args.repo, pr_num, ai_review=args.ai_review, publish_gate=args.publish_gate), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
