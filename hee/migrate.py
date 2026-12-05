"""Migrate legacy single-string `agent` / `AGENT` headers to separate `harness` and `model` fields.

Usage:
  hee migrate-attribution              # dry-run summary
  hee migrate-attribution --report     # dry-run with unified diffs
  hee migrate-attribution --write      # apply edits in-place and run `hee check`
"""

from __future__ import annotations

from dataclasses import dataclass, field
import difflib
import json
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple

from hee.formats import ALLOWED_PROBLEM_FILES, README_FILE, problem_dirs
from hee.registry import canonical, check_attribution, read_attribution
from hee.sandbox import parse_front_matter

AMBIGUOUS = object()

# Explicit historical attribution mappings checked BEFORE alias canonicalization so
# ambiguous values like `chatgpt-dot/gpt-6.2-sol` are never silently rewritten.
EXPLICIT_MAP: Dict[str, object] = {
    "gemini": ("antigravity", "gemini-4-carbon-high"),
    "openai codex": ("codex", "gpt-6.2-astra"),
    "openai dot (ai-assisted)": ("dot", "undisclosed"),
    "chatgpt/openai-dot": ("dot", "undisclosed"),
    "claude code (opus 5.5) + openai codex (gpt-6.2-astra)": (
        "claude-code, codex",
        "claude-opus-5-5, gpt-6.2-astra",
    ),
    "devin / swe-2.1 max": ("devin", "swe-2.1-max"),
    "chatgpt-dot/gpt-6.2-sol": AMBIGUOUS,
}

AMBIGUOUS_REASONS: Dict[str, str] = {
    "chatgpt-dot/gpt-6.2-sol": (
        "confirm with author (@2018cx) whether harness is `dot` (model: `undisclosed`) "
        "or `chatgpt` (model: `gpt-6.2-sol`)"
    ),
}

_YAML_AGENT_RE = re.compile(r'^(?P<indent>[ \t]*)agent:[ \t]*(?P<val>.*)$', re.M)
_YAML_HARNESS_RE = re.compile(r'^[ \t]*harness:', re.M)
_PY_AGENT_RE = re.compile(
    r'^(?P<indent>[ \t]*)AGENT[ \t]*=[ \t]*(?P<q>["\'])(?P<val>(?:[^"\\]|\\.)*?)(?P=q)[ \t]*(?:#.*)?$',
    re.M,
)
_PY_HARNESS_RE = re.compile(r'^[ \t]*HARNESS[ \t]*=', re.M)
_JSON_AGENT_RE = re.compile(
    r'^(?P<indent>[ \t]*)"agent"[ \t]*:[ \t]*"(?P<val>(?:[^"\\]|\\.)*)"(?P<comma>,?)[ \t]*$',
    re.M,
)
_JSON_HARNESS_RE = re.compile(r'^[ \t]*"harness"[ \t]*:', re.M)


@dataclass
class MigrationReport:
    updated: List[Tuple[Path, str, str]] = field(default_factory=list)  # (path, before, after)
    skipped_already: List[Path] = field(default_factory=list)
    skipped_human: List[Path] = field(default_factory=list)
    skipped_historical: List[str] = field(default_factory=list)
    ambiguous: List[Tuple[Path, str, str]] = field(default_factory=list)  # (path, raw_val, reason)
    unmapped: List[Tuple[Path, str, str]] = field(default_factory=list)  # (path, raw_val, error)


def _strip_quotes(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1].strip()
    return s


def resolve_legacy_value(raw_val: str, where: str) -> Tuple[str, Optional[Tuple[str, str]], str]:
    """Classify a legacy `agent` string -> `(status, (harness, model) | None, note)`.

    Status is one of: `"human"`, `"mapped"`, `"ambiguous"`, `"unmapped"`.
    """
    clean = raw_val.strip()
    low = clean.lower()
    if low == "human":
        return "human", None, ""

    if low in EXPLICIT_MAP:
        target = EXPLICIT_MAP[low]
        if target is AMBIGUOUS:
            return "ambiguous", None, AMBIGUOUS_REASONS.get(low, "ambiguous attribution; confirm with author")
        assert isinstance(target, tuple)
        return "mapped", target, ""

    # Fallback: already structured `<harness>/<model>` (possibly joined with `+`)
    if "/" not in clean:
        return "unmapped", None, "bare value not in explicit mapping table"

    attr = read_attribution({"agent": clean})
    if attr.human:
        return "human", None, ""
    if not attr.pairs or any(not h or not m for h, m in attr.pairs):
        return "unmapped", None, f"could not extract paired harness/model from {clean!r}"

    h_csv = ", ".join(h for h, _ in attr.pairs)
    m_csv = ", ".join(m for _, m in attr.pairs)
    try:
        check_attribution({"harness": h_csv, "model": m_csv}, where, strict=True, legacy_migration=True)
    except ValueError as exc:
        return "unmapped", None, str(exc)
    return "mapped", (h_csv, m_csv), ""


def _rewrite_yaml_block(text: str, path: Path) -> Tuple[str, Optional[str], Optional[str], str]:
    """Return `(status, new_text, raw_val, note)` for `README.md` YAML front matter."""
    if not text.startswith("---"):
        return "none", None, None, ""
    head, sep, rest = text[3:].partition("\n---")
    if not sep:
        return "none", None, None, ""
    if _YAML_HARNESS_RE.search(head) and not _YAML_AGENT_RE.search(head):
        return "already", None, None, ""
    m = _YAML_AGENT_RE.search(head)
    if not m:
        return "none", None, None, ""
    raw_val = _strip_quotes(m.group("val"))
    status, mapped, note = resolve_legacy_value(raw_val, str(path))
    if status != "mapped" or mapped is None:
        return status, None, raw_val, note
    h_val, m_val = mapped
    indent = m.group("indent")
    replacement = f'{indent}harness: "{h_val}"\n{indent}model: "{m_val}"'
    new_head = head[: m.start()] + replacement + head[m.end() :]
    return "mapped", "---" + new_head + "\n---" + rest, raw_val, ""


def _rewrite_lean_header(text: str, path: Path) -> Tuple[str, Optional[str], Optional[str], str]:
    m_blk = re.match(r"(\s*/-)(.*?)(-/.*)", text, re.S)
    if not m_blk:
        return "none", None, None, ""
    prefix, body, suffix = m_blk.group(1), m_blk.group(2), m_blk.group(3)
    if _YAML_HARNESS_RE.search(body) and not _YAML_AGENT_RE.search(body):
        return "already", None, None, ""
    m = _YAML_AGENT_RE.search(body)
    if not m:
        return "none", None, None, ""
    raw_val = _strip_quotes(m.group("val"))
    status, mapped, note = resolve_legacy_value(raw_val, str(path))
    if status != "mapped" or mapped is None:
        return status, None, raw_val, note
    h_val, m_val = mapped
    indent = m.group("indent")
    replacement = f'{indent}harness: "{h_val}"\n{indent}model: "{m_val}"'
    new_body = body[: m.start()] + replacement + body[m.end() :]
    return "mapped", prefix + new_body + suffix, raw_val, ""


def _rewrite_python(text: str, path: Path) -> Tuple[str, Optional[str], Optional[str], str]:
    if _PY_HARNESS_RE.search(text) and not _PY_AGENT_RE.search(text):
        return "already", None, None, ""
    m = _PY_AGENT_RE.search(text)
    if not m:
        return "none", None, None, ""
    raw_val = m.group("val").strip()
    status, mapped, note = resolve_legacy_value(raw_val, str(path))
    if status != "mapped" or mapped is None:
        return status, None, raw_val, note
    h_val, m_val = mapped
    indent = m.group("indent")
    replacement = f'{indent}HARNESS = "{h_val}"\n{indent}MODEL = "{m_val}"'
    new_text = text[: m.start()] + replacement + text[m.end() :]
    return "mapped", new_text, raw_val, ""


def _rewrite_json(text: str, path: Path) -> Tuple[str, Optional[str], Optional[str], str]:
    if _JSON_HARNESS_RE.search(text) and not _JSON_AGENT_RE.search(text):
        return "already", None, None, ""
    m = _JSON_AGENT_RE.search(text)
    if not m:
        return "none", None, None, ""
    raw_val = json.loads(f'"{m.group("val")}"').strip()
    status, mapped, note = resolve_legacy_value(raw_val, str(path))
    if status != "mapped" or mapped is None:
        return status, None, raw_val, note
    h_val, m_val = mapped
    indent = m.group("indent")
    comma = m.group("comma")
    replacement = f'{indent}"harness": {json.dumps(h_val)},\n{indent}"model": {json.dumps(m_val)}{comma}'
    new_text = text[: m.start()] + replacement + text[m.end() :]
    return "mapped", new_text, raw_val, ""


def migrate_file(path: Path) -> Tuple[str, Optional[str], Optional[str], str]:
    text = path.read_text(encoding="utf-8")
    if path.name == README_FILE:
        return _rewrite_yaml_block(text, path)
    if path.suffix == ".lean":
        return _rewrite_lean_header(text, path)
    if path.suffix == ".py":
        return _rewrite_python(text, path)
    if path.suffix == ".json":
        return _rewrite_json(text, path)
    return "none", None, None, ""


def migrate_repo(repo_root: Path, write: bool = False) -> MigrationReport:
    report = MigrationReport()
    for pdir in problem_dirs(repo_root):
        readme = pdir / README_FILE
        if readme.is_file():
            raw, _ = parse_front_matter(readme.read_text(encoding="utf-8"))
            if str(raw.get("historical", "")).strip().lower() in ("true", "yes", "1"):
                report.skipped_historical.append(pdir.name)
                continue
        for fname in sorted(ALLOWED_PROBLEM_FILES):
            fpath = pdir / fname
            if not fpath.is_file():
                continue
            before = fpath.read_text(encoding="utf-8")
            status, after, raw_val, note = migrate_file(fpath)
            if status == "mapped" and after is not None and after != before:
                if write:
                    fpath.write_text(after, encoding="utf-8")
                report.updated.append((fpath, before, after))
            elif status == "already":
                report.skipped_already.append(fpath)
            elif status == "human":
                report.skipped_human.append(fpath)
            elif status == "ambiguous":
                report.ambiguous.append((fpath, raw_val or "", note))
            elif status == "unmapped":
                report.unmapped.append((fpath, raw_val or "", note))
    return report


def format_report(report: MigrationReport, repo_root: Path, show_diff: bool = False) -> str:
    lines: List[str] = [
        f"Updated          : {len(report.updated)} file(s)",
        f"Already migrated : {len(report.skipped_already)} file(s)",
        f"Human (kept)     : {len(report.skipped_human)} file(s)",
        f"Historical (skip): {len(report.skipped_historical)} problem(s) "
        + (f"({', '.join(report.skipped_historical)})" if report.skipped_historical else ""),
        f"Ambiguous        : {len(report.ambiguous)} file(s)",
        f"Unmapped         : {len(report.unmapped)} file(s)",
    ]
    if report.ambiguous:
        lines.append("\nAMBIGUOUS (left untouched — confirm with author):")
        for path, raw_val, reason in report.ambiguous:
            rel = path.relative_to(repo_root).as_posix()
            lines.append(f"  - {rel}: {raw_val!r} -> {reason}")
    if report.unmapped:
        lines.append("\nUNMAPPED (left untouched):")
        for path, raw_val, reason in report.unmapped:
            rel = path.relative_to(repo_root).as_posix()
            lines.append(f"  - {rel}: {raw_val!r} -> {reason}")
    if show_diff and report.updated:
        lines.append("")
        for path, before, after in report.updated:
            rel = path.relative_to(repo_root).as_posix()
            diff = difflib.unified_diff(
                before.splitlines(keepends=True),
                after.splitlines(keepends=True),
                fromfile=f"a/{rel}",
                tofile=f"b/{rel}",
            )
            lines.append("".join(diff).rstrip("\n"))
    return "\n".join(lines)
