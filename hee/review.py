"""Pull-request referee: `hee review --base origin/main [--author HANDLE]`.

Static and machine checks for every change under `problems/` (and the maintainer-only folders). The result
also says what kind of human attention the pull request still needs:

* `auto`: only machine-checked closing files (Python counterexamples / witnesses). Safe to merge as soon as
  the checks pass.
* `lean`: Lean proofs. Merge once the Lean CI job has compiled them.
* `review`: new problems. A maintainer (or reviewer) approves them after the AI review.
* `verify`: proofs that no machine can check (`.proof.md` / `.disproof.md`). Two verifiers, or a maintainer.
"""

from __future__ import annotations

from pathlib import Path
import subprocess
from typing import Any, Dict, List, Set, Tuple

from hee.arena import load_arena_snapshot, open_original_counts
from hee.config import is_maintainer, load_config
from hee.formats import closing_suffix, fingerprint_record, is_problem_path, load_record, problem_files, read_closer, stem_of, validate_record
from hee.sandbox import search_solution

NOUN = {"proved": "proof", "disproved": "disproof"}

BASELINE_SEEDS = (7, 11, 23)
PROTECTED = ("maintainers/", "challenges/", "hee.json")
BOTS = {"github-actions[bot]", "hee-challenger"}


def _git_lines(repo_root: Path, *args: str) -> List[str]:
    out = subprocess.check_output(["git", *args], cwd=str(repo_root), text=True)
    return [ln for ln in out.splitlines() if ln.strip()]


def _same(a: str, b: str) -> bool:
    return a.lstrip("@").lower() == b.lstrip("@").lower()


def review_changes(
    repo_root: Path, base: str, baseline_steps: int = 5000, author: str = ""
) -> Tuple[List[str], List[str]]:
    verdict = review_pull_request(repo_root, base, baseline_steps, author)
    return verdict["errors"], verdict["notes"]


def review_pull_request(repo_root: Path, base: str, baseline_steps: int = 5000, author: str = "") -> Dict[str, Any]:
    cfg = load_config(repo_root)
    privileged = bool(author) and (is_maintainer(cfg, author) or author in BOTS)
    changes = [ln.split("\t", 1) for ln in _git_lines(repo_root, "diff", "--name-status", "--no-renames", f"{base}...HEAD")]

    base_files: Set[str] = set(_git_lines(repo_root, "ls-tree", "-r", "--name-only", base, "--", "problems"))
    base_problems = {stem_of(p.rsplit("/", 1)[-1]): p for p in base_files if is_problem_path(Path(p))}
    base_closed = {stem_of(p.rsplit("/", 1)[-1]) for p in base_files if closing_suffix(p)}

    errors: List[str] = []
    notes: List[str] = []
    needs: Set[str] = set()
    touched_problems = False

    for status, path in changes:
        if path.startswith(PROTECTED) and not privileged:
            errors.append(f"{path}: maintainer-only file (decisions, review credits, challenger records, config).")
        elif path.startswith(".github/") or path.startswith("hee/") or path.startswith("lean/"):
            needs.add("review")
            notes.append(f"{path}: framework change, needs a maintainer's review.")
        if path.startswith("problems/"):
            touched_problems = True

    if not touched_problems:
        notes.append("No changes under problems/.")
        return {"errors": errors, "notes": notes, "needs": sorted(needs), "auto": False}

    records = {}
    for p in problem_files(repo_root):
        try:
            records[p.stem] = load_record(p)
        except Exception:  # noqa: BLE001 - reported below for the files this PR adds
            pass
    snap = None
    closing_in_pr: Dict[str, str] = {}

    for status, path in changes:
        if not path.startswith("problems/"):
            continue
        name = path.rsplit("/", 1)[-1]
        stem = stem_of(name)
        if status != "A":
            if privileged:
                notes.append(f"{path}: maintainer change (status {status}).")
                needs.add("review")
            elif path in base_files:
                errors.append(f"{path}: merged files are immutable (status {status}). Propose `{stem}-v2` instead.")
            else:
                errors.append(f"{path}: unexpected change status {status}.")
            continue
        full = repo_root / path
        try:
            if name == ".gitkeep":
                continue
            if closing_suffix(name):
                _review_closer(repo_root, base, path, stem, base_problems, base_closed, closing_in_pr, author, privileged, cfg, notes, needs)
                if snap is None and full.name.endswith(".json"):
                    snap = load_arena_snapshot(repo_root)
                if full.name.endswith(".json") and snap is not None:
                    item = next((p for p in snap["problems"] if p["id"] == stem), None)
                    threshold = float(cfg["method_required_from"])
                    if item and item.get("system") == "original" and item["points"] >= threshold and len(item.get("method", "")) < 20:
                        raise ValueError(
                            f"{stem} is worth {item['points']:g} points: explain how you found the solution in a "
                            f"'method' field (at least a sentence; link code if you can)."
                        )
            elif is_problem_path(Path(path)):
                _review_problem(repo_root, full, stem, records, base_problems, author, privileged, cfg, baseline_steps, notes, needs)
            else:
                raise ValueError("unexpected file. Under problems/ add a problem (<ID>.py / .lean / .md) or one closing file.")
        except Exception as exc:  # noqa: BLE001 - every failure becomes a review error
            errors.append(f"{path}: {exc}")

    auto = not errors and needs <= {"auto"} and "auto" in needs
    return {"errors": errors, "notes": notes, "needs": sorted(needs), "auto": auto}


def _review_problem(repo_root, full, stem, records, base_problems, author, privileged, cfg, steps, notes, needs) -> None:
    rel = full.relative_to(repo_root).as_posix()
    rep = validate_record(full)
    rec = load_record(full)
    needs.add("review")
    if stem in base_problems:
        raise ValueError(f"ID {stem} is already used by {base_problems[stem]}.")
    fp = fingerprint_record(rec)
    for other_id, other in records.items():
        if other_id == stem:
            continue
        if fingerprint_record(other) == fp:
            raise ValueError(f"duplicates {other_id}.")
        if rec.tag == "classic" and other.tag == "classic" and other.fmt == rec.fmt \
                and other.meta.get("source_id") == rec.meta.get("source_id"):
            raise ValueError(f"{rec.meta['source_id']} is already collected as {other_id} in {rec.fmt}.")
    if (rec.historical or rec.meta.get("imported")) and not privileged:
        raise ValueError("only maintainers add archive (HISTORICAL) or bulk-imported (IMPORTED) problems.")
    if author and not privileged and not _same(rec.proposer, author):
        raise ValueError(f"proposer {rec.proposer} does not match the pull-request author @{author.lstrip('@')}.")
    target = rec.meta.get("formalizes")
    if target:
        other = records.get(target)
        if not other or other.fmt != "text" or other.tag != "original" or target not in base_problems:
            raise ValueError(f"FORMALIZES {target}: must name an open original text problem on main.")
        notes.append(f"{rel}: formalizes {target}; a maintainer must confirm both statements say the same thing.")
    if rec.tag == "original" and not rec.historical:
        snap = load_arena_snapshot(repo_root)
        count = open_original_counts(snap).get(rec.proposer.lower(), 0)
        limit = int(cfg["max_open_per_proposer"])
        if count > limit:
            raise ValueError(f"{rec.proposer} would have {count} open original problems (limit {limit}).")
    if rec.py is not None and not rec.historical:
        for seed in BASELINE_SEEDS:
            hit = search_solution(rec.py, steps=steps, seed=seed)
            if hit is not None:
                raise ValueError(
                    f"the baseline solver settles it at step {hit['step']} (seed {seed}): {hit['solution']}. "
                    "Problems must survive `hee run`."
                )
        notes.append(f"{rel}: {rec.tag} problem passes static checks (pre-check {rep['precheck']}, survived the baseline x{len(BASELINE_SEEDS)}).")
    else:
        notes.append(f"{rel}: {rec.tag} {rec.fmt} problem passes static checks.")
    notes.append(f"{rel}: needs a maintainer's approval after the AI review.")


def _review_closer(repo_root, base, path, stem, base_problems, base_closed, closing_in_pr, author, privileged, cfg, notes, needs) -> None:
    if stem not in base_problems:
        raise ValueError(f"{stem} is not an open problem on {base}; get the problem merged first.")
    if stem in base_closed:
        raise ValueError(f"{stem} is already closed on {base}.")
    if stem in closing_in_pr:
        raise ValueError(f"{stem} is closed twice in this pull request ({closing_in_pr[stem]}).")
    closing_in_pr[stem] = path
    # Verify against the problem file exactly as it is on main.
    rec = load_record(repo_root / base_problems[stem])
    info = read_closer(rec, repo_root / path)
    if author and not privileged and not _same(info["solver"], author):
        raise ValueError(f"solver {info['solver']} does not match the pull-request author @{author.lstrip('@')}.")
    if rec.tag == "original" and _same(info["solver"], rec.proposer):
        raise ValueError("you cannot close your own problem.")
    if info["kind"].endswith("json"):
        needs.add("auto")
        notes.append(f"{path}: machine-verified {NOUN[info['outcome']]} by {info['solver']}.")
    elif info["kind"].endswith("lean"):
        needs.add("lean")
        notes.append(f"{path}: Lean file passes the static lint; the Lean CI job compiles it against Mathlib.")
    else:
        needs.add("verify")
        notes.append(f"{path}: {NOUN[info['outcome']]} by {info['solver']} needs two verifiers (or a maintainer).")
