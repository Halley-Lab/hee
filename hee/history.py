"""Trusted timestamps: when each file under `problems/` first landed on the main line of history.

Scores must not depend on dates that contributors type into their own files, so HEE reads them from
git instead. For every path we take the committer time of the first first-parent commit that added it.
On GitHub that is the merge (or squash / rebase) time of the pull request, which contributors cannot set.
Files that are not committed yet (local work in progress) count as added "now".
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Dict, Optional, Tuple
import urllib.request


def parse_iso(ts: str) -> datetime:
    """Parse `YYYY-MM-DD` or ISO-8601 (with `Z` or an offset) into an aware UTC datetime."""
    ts = ts.strip()
    if len(ts) == 10 and ts[4] == "-" and ts[7] == "-":
        ts += "T00:00:00+00:00"
    elif ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git(repo_root: Path, *args: str) -> Optional[str]:
    try:
        return subprocess.check_output(
            ["git", *args], cwd=str(repo_root), text=True, stderr=subprocess.DEVNULL
        )
    except (OSError, subprocess.CalledProcessError):
        return None


def added_commits(repo_root: Path, rev: str = "HEAD", subdir: str = "problems") -> Dict[str, Tuple[datetime, str]]:
    """Map repo-relative paths (POSIX) to (time, commit) of their first addition on the first-parent history."""
    if _git(repo_root, "rev-parse", "--is-shallow-repository") == "true\n":
        print(
            "hee: warning: shallow git clone; problem timestamps are inaccurate (use `fetch-depth: 0`).",
            file=sys.stderr,
        )
    out = _git(
        repo_root,
        "log", rev, "--first-parent", "-m", "--no-renames", "--diff-filter=A",
        "--name-only", "--format=%x1e%cI %H", "--", subdir,
    )
    if not out:
        return {}

    result: Dict[str, Tuple[datetime, str]] = {}
    for record in out.split("\x1e"):
        lines = [ln.strip() for ln in record.strip().splitlines() if ln.strip()]
        if not lines:
            continue
        stamp, _, sha = lines[0].partition(" ")
        when = parse_iso(stamp)
        for path in lines[1:]:
            # `git log` lists newest first, so the last write wins and keeps the earliest time.
            result[path] = (when, sha)
    return result


def added_times(repo_root: Path, rev: str = "HEAD", subdir: str = "problems") -> Dict[str, datetime]:
    return {path: when for path, (when, _) in added_commits(repo_root, rev, subdir).items()}


def pr_created_times(repo_root: Path, commits: Dict[str, str]) -> Dict[str, datetime]:
    """Creation time of the pull request that merged each commit (path -> time).

    Only active when `HEE_PR_TIMES=1`, `GITHUB_TOKEN` and `GITHUB_REPOSITORY` are set (the website build).
    Results are cached in `.hee-cache/pr-times.json`. Any failure falls back silently to merge times.
    """
    token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if os.environ.get("HEE_PR_TIMES") != "1" or not token or not repo:
        return {}
    cache_path = repo_root / ".hee-cache" / "pr-times.json"
    try:
        cache: Dict[str, Optional[str]] = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    result: Dict[str, datetime] = {}
    for path, sha in commits.items():
        if sha not in cache:
            cache[sha] = _fetch_pr_created(repo, sha, token)
        if cache[sha]:
            result[path] = parse_iso(str(cache[sha]))
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=0, sort_keys=True), encoding="utf-8")
    except OSError:
        pass
    return result


def _fetch_pr_created(repo: str, sha: str, token: str) -> Optional[str]:
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/commits/{sha}/pulls",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            pulls = json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - network problems must never break scoring
        return None
    merged = [p for p in pulls if p.get("merged_at")] or pulls
    return min((p["created_at"] for p in merged), default=None)


def head_revision(repo_root: Path) -> str:
    out = _git(repo_root, "rev-parse", "HEAD")
    return out.strip() if out else "unknown"
