"""Pull-request triage for `.github/workflows/triage.yml` (runs on `pull_request_target`).

Security model: this code always runs from `main`. It never checks out or executes anything from the pull
request. Submitted files are fetched through the GitHub API and treated as data:

* machine-checkable closing files (Python counterexamples / witnesses) are JSON, verified against the
  problem file already on `main`; if valid, the pull request is merged automatically;
* everything else gets labels (`needs-review`, `needs-verification`, `lean-proof`, `framework`) and an AI
  pre-review comment, and waits for a maintainer.

`record_approvals` (run when a pull request is merged) credits approving reviewers and verifiers in
`maintainers/credits.json`.
"""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any, Dict, List, Tuple

from hee.arena import load_arena_snapshot
from hee.config import is_maintainer, load_config
from hee.formats import closing_suffix, is_problem_path, load_record, problem_files, read_closer, stem_of

MARKER = "<!-- hee-triage -->"


def gh(*args: str, input_text: str = "") -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, input=input_text or None).stdout


def gh_json(path: str) -> Any:
    return json.loads(gh("api", path))


def _fetch(repo: str, path: str, sha: str) -> str:
    data = json.loads(gh("api", f"repos/{repo}/contents/{path}?ref={sha}"))
    return base64.b64decode(data["content"]).decode("utf-8")


def _same(a: str, b: str) -> bool:
    return a.lstrip("@").lower() == b.lstrip("@").lower()


def verify_machine_closing(repo_root: Path, name: str, text: str, author: str) -> Tuple[bool, str]:
    """Check a submitted Python closing JSON against main. Returns (ok, message)."""
    stem = stem_of(name)
    target = next((p for p in problem_files(repo_root) if p.stem == stem), None)
    if target is None:
        return False, f"{stem} is not a problem on main."
    rec = load_record(target)
    if rec.closing_files():
        return False, f"{stem} is already closed."
    cfg = load_config(repo_root)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp) / name
        tmp_path.write_text(text, encoding="utf-8")
        try:
            info = read_closer(rec, tmp_path)
        except Exception as exc:  # noqa: BLE001
            return False, f"{name}: {exc}"
    if not _same(info["solver"], author) and not is_maintainer(cfg, author):
        return False, f"solver {info['solver']} must be the pull-request author @{author}."
    if rec.tag == "original" and _same(info["solver"], rec.proposer):
        return False, "you cannot close your own problem."
    snap = load_arena_snapshot(repo_root)
    item = next((p for p in snap["problems"] if p["id"] == stem), None)
    threshold = float(cfg["method_required_from"])
    if item and item.get("system") == "original" and item["points"] >= threshold and len(info.get("method", "")) < 20:
        return False, f"{stem} is worth {item['points']:g} points; add a 'method' field explaining how you found it."
    return True, f"{name}: verified {info['outcome']} of {stem} by {info['solver']}."


def triage(repo_root: Path, repo: str, number: int) -> Dict[str, Any]:
    pr = gh_json(f"repos/{repo}/pulls/{number}")
    author, sha = pr["user"]["login"], pr["head"]["sha"]
    files = gh_json(f"repos/{repo}/pulls/{number}/files?per_page=100")
    names = [f["filename"] for f in files]
    cfg = load_config(repo_root)

    labels: List[str] = []
    machine: List[Dict[str, Any]] = []
    to_review: List[Tuple[str, str]] = []
    for f in files:
        path, status = f["filename"], f["status"]
        name = path.rsplit("/", 1)[-1]
        if not path.startswith("problems/"):
            labels.append("framework")
            continue
        suffix = closing_suffix(name)
        if status != "added":
            labels.append("needs-review")
        elif suffix in (".disproof.json", ".proof.json"):
            machine.append(f)
        elif suffix in (".proof.lean", ".disproof.lean"):
            labels.append("lean-proof")
        elif suffix in (".proof.md", ".disproof.md"):
            labels.append("needs-verification")
            to_review.append((path, name))
        elif is_problem_path(Path(path)):
            labels.append("needs-review")
            to_review.append((path, name))

    result: Dict[str, Any] = {"pr": number, "author": author, "files": names, "merged": False, "messages": []}
    if machine and len(machine) == len(files):
        oks = []
        for f in machine:
            name = f["filename"].rsplit("/", 1)[-1]
            ok, msg = verify_machine_closing(repo_root, name, _fetch(repo, f["filename"], sha), author)
            oks.append(ok)
            result["messages"].append(msg)
        if all(oks):
            gh("pr", "merge", str(number), "--repo", repo, "--squash", "--delete-branch=false")
            result["merged"] = True
            body = MARKER + "\n✅ Machine-verified and merged automatically.\n\n" + "\n".join(f"- {m}" for m in result["messages"])
            gh("pr", "comment", str(number), "--repo", repo, "--body", body)
            return result
        labels.append("needs-changes")

    if to_review:
        from hee.llm_review import render, review_text

        model = cfg["llm_review"].get("model") or "gpt-5.5"
        reviews = []
        for path, name in to_review:
            try:
                reviews.append(review_text(repo_root, name, _fetch(repo, path, sha), model))
            except Exception as exc:  # noqa: BLE001
                reviews.append({"file": name, "error": str(exc)[:300]})
        result["messages"].append(render(reviews, model))
    elif machine:
        result["messages"] = ["❌ Machine verification failed:"] + [f"- {m}" for m in result["messages"]]

    labels = sorted(set(labels))
    for label in labels:
        try:
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)
        except subprocess.CalledProcessError:
            gh("label", "create", label, "--repo", repo, "--force")
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)
    if result["messages"]:
        needs = {
            "needs-review": "a maintainer approves new problems",
            "needs-verification": "two verifiers (or a maintainer) check the proof",
            "lean-proof": "merged once the Lean job compiles it",
            "framework": "a maintainer reviews framework changes",
        }
        waiting = "; ".join(needs[label] for label in labels if label in needs)
        body = MARKER + "\n" + "\n".join(result["messages"]) + (f"\n\n**Next:** {waiting}." if waiting else "")
        gh("pr", "comment", str(number), "--repo", repo, "--body", body[:60000])
    result["labels"] = labels
    return result


def record_approvals(repo_root: Path, repo: str, number: int) -> List[Dict[str, Any]]:
    """Credit approving reviewers / verifiers of a merged pull request in maintainers/credits.json."""
    cfg = load_config(repo_root)
    reviews = gh_json(f"repos/{repo}/pulls/{number}/reviews?per_page=100")
    files = [f["filename"] for f in gh_json(f"repos/{repo}/pulls/{number}/files?per_page=100")]
    ids = sorted({stem_of(f.rsplit("/", 1)[-1]) for f in files if f.startswith("problems/")})
    if not ids:
        return []
    role = "verifier" if any(f.endswith((".proof.md", ".disproof.md")) for f in files) else "reviewer"
    pool = {h.lower() for h in cfg.get("reviewers", []) + cfg.get("verifiers", [])}
    approvers = sorted({r["user"]["login"] for r in reviews if r.get("state") == "APPROVED"
                        and "@" + r["user"]["login"].lower() in pool})
    if not approvers:
        return []
    path = repo_root / "maintainers" / "credits.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"approvals": []}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = [{"handle": "@" + a, "role": role, "pr": number, "ids": ids, "at": now} for a in approvers]
    data["approvals"].extend(rows)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return rows


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m hee.triage")
    parser.add_argument("action", choices=["triage", "credit"])
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    args = parser.parse_args()
    root = Path.cwd()
    if args.action == "triage":
        print(json.dumps(triage(root, args.repo, args.pr), indent=2, ensure_ascii=False))
    else:
        print(json.dumps(record_approvals(root, args.repo, args.pr), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
