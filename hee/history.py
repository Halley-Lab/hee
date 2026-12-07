"""Trusted timestamps: when each file under `problems/` first landed on the main line of history.

Scores must not depend on dates that contributors type into their own files, so HEE reads them from
git instead. For every path we take the committer time of the first first-parent commit that added it.
On GitHub that is the merge (or squash / rebase) time of the pull request, which contributors cannot set.
The command line and the website use the same times, so they always agree.
Files that are not committed yet (local work in progress) count as added "now".
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
from typing import Dict, Optional, Tuple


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


def head_revision(repo_root: Path) -> str:
    out = _git(repo_root, "rev-parse", "HEAD")
    return out.strip() if out else "unknown"


def first_parent_order(repo_root: Path, rev: str = "HEAD") -> Dict[str, int]:
    """Map first-parent commit SHAs from oldest (`0`) to newest (`N - 1`) for tie-breaking same-second commits."""
    out = _git(repo_root, "rev-list", "--first-parent", "--reverse", rev)
    if not out:
        return {}
    return {sha.strip(): idx for idx, sha in enumerate(out.splitlines()) if sha.strip()}
