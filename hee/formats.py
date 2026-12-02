"""Every problem format behind one interface.

| format | problem file                    | closing files                                              |
| ------ | ------------------------------- | ---------------------------------------------------------- |
| python | problems/<domain>/<ID>.py       | forall-claim: <ID>.disproof.json (machine), <ID>.proof.md   |
|        |                                 | exists-claim: <ID>.proof.json (machine), <ID>.disproof.md   |
| lean   | problems/lean/<ID>.lean         | <ID>.proof.lean, <ID>.disproof.lean (machine, Lean CI)      |
| text   | problems/text/<ID>.md           | <ID>.proof.md, <ID>.disproof.md (maintainer-reviewed)       |

A problem is a statement that is either true or false. A `proof` file closes it as PROVED, a `disproof`
file closes it as DISPROVED.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from hee import lean
from hee.primitives import DOMAINS, PREFIX_TO_DOMAIN
from hee.sandbox import (
    HANDLE_RE,
    ID_RE,
    Problem,
    check_handle,
    load_problem,
    parse_front_matter,
    read_solution,
    validate_meta,
    validate_problem,
)

LEAN_DIR, TEXT_DIR = "lean", "text"
FORMAT_PREFIX = {"lean": "L", "text": "T"}
# suffix -> (outcome, checked by machine?)
CLOSERS: Dict[str, Tuple[str, bool]] = {
    ".disproof.json": ("disproved", True),
    ".solution.json": ("disproved", True),  # legacy v0.2 name
    ".proof.json": ("proved", True),
    ".proof.lean": ("proved", True),
    ".disproof.lean": ("disproved", True),
    ".proof.md": ("proved", False),
    ".disproof.md": ("disproved", False),
}


def closing_suffix(name: str) -> Optional[str]:
    for suffix in CLOSERS:
        if name.endswith(suffix):
            return suffix
    return None


def stem_of(name: str) -> str:
    suffix = closing_suffix(name)
    if suffix:
        return name[: -len(suffix)]
    return name.rsplit(".", 1)[0]


def is_problem_path(path: Path) -> bool:
    if path.name.startswith(("_", ".")) or closing_suffix(path.name):
        return False
    folder = path.parent.name
    if path.suffix == ".py":
        return folder in DOMAINS
    if path.suffix == ".lean":
        return folder == LEAN_DIR
    if path.suffix == ".md":
        return folder == TEXT_DIR
    return False


def problem_files(repo_root: Path) -> List[Path]:
    base = repo_root / "problems"
    if not base.exists():
        return []
    return sorted(p for p in base.rglob("*") if p.is_file() and is_problem_path(p))


@dataclass
class Record:
    id: str
    fmt: str  # python | lean | text
    path: Path
    area: str  # domain for python, "lean" / "text" otherwise
    statement: str
    proposer: str
    meta: Dict[str, Any]
    source_text: str
    py: Optional[Problem] = None
    field_name: str = ""

    @property
    def title(self) -> str:
        return self.statement.strip().splitlines()[0].strip() if self.statement.strip() else self.id

    @property
    def tag(self) -> str:
        return self.meta.get("tag", "original")

    @property
    def historical(self) -> bool:
        return bool(self.meta.get("historical"))

    @property
    def claim(self) -> str:
        return self.meta.get("claim", "statement")

    def allowed_closers(self) -> Dict[str, Tuple[str, bool]]:
        if self.fmt == "python":
            if self.claim == "exists":
                keys = (".proof.json", ".disproof.md")
            else:
                keys = (".disproof.json", ".solution.json", ".proof.md")
        elif self.fmt == "lean":
            keys = (".proof.lean", ".disproof.lean")
        else:
            keys = (".proof.md", ".disproof.md")
        return {k: CLOSERS[k] for k in keys}

    def closing_files(self) -> List[Path]:
        return [self.path.with_name(self.id + s) for s in CLOSERS if self.path.with_name(self.id + s).exists()]


def _bool(val: str) -> bool:
    return str(val).strip().lower() in ("true", "yes", "1")


def _meta_from_mapping(raw: Dict[str, str], where: str) -> Dict[str, Any]:
    meta = {
        "tag": raw.get("tag", "original") or "original",
        "agent": raw.get("agent", ""),
        "source": raw.get("source", ""),
        "source_id": raw.get("source_id", ""),
        "tier": raw.get("tier", ""),
        "claim": "statement",
        "formalizes": raw.get("formalizes", ""),
        "imported": _bool(raw.get("imported", "")),
        "historical": _bool(raw.get("historical", "")),
    }
    return validate_meta(meta, where)


def load_record(path: Path) -> Record:
    if path.suffix == ".py":
        prob = load_problem(path)
        return Record(
            id=prob.problem_id, fmt="python", path=path, area=prob.domain_spec.name, statement=prob.statement,
            proposer=prob.proposer, meta=dict(prob.meta), source_text=prob.source, py=prob,
        )
    src = path.read_text(encoding="utf-8")
    if path.suffix == ".lean":
        raw = lean.parse_header(src)
        statement = raw.get("statement", "")
    else:
        raw, statement = parse_front_matter(src)
    meta = _meta_from_mapping(raw, path.name)
    proposer = raw.get("proposer", "")
    check_handle(proposer, "proposer", path.name, meta["historical"])
    return Record(
        id=path.stem, fmt="lean" if path.suffix == ".lean" else "text", path=path,
        area=LEAN_DIR if path.suffix == ".lean" else TEXT_DIR, statement=statement.strip(), proposer=proposer,
        meta=meta, source_text=src, field_name=raw.get("field", ""),
    )


def check_id(rec: Record) -> None:
    m = ID_RE.match(rec.id)
    if not m:
        raise ValueError(f"{rec.id}: IDs must look like HEE-G-0042 or HEE-G-0042-v2.")
    if rec.fmt == "python":
        expected_dir = PREFIX_TO_DOMAIN.get(m.group(1))
        if expected_dir != rec.area:
            prefix = DOMAINS[rec.area].prefix
            raise ValueError(f"{rec.id}: prefix {m.group(1)!r} does not match domain {rec.area!r} (use HEE-{prefix}-NNNN).")
    elif m.group(1) != FORMAT_PREFIX[rec.fmt]:
        raise ValueError(f"{rec.id}: {rec.fmt} problems use the prefix HEE-{FORMAT_PREFIX[rec.fmt]}-NNNN.")
    if rec.path.parent.name != rec.area:
        raise ValueError(f"{rec.id}: file must live in problems/{rec.area}/.")


def validate_record(path: Path) -> Dict[str, Any]:
    """Static checks for one problem file (no Lean toolchain needed)."""
    if path.suffix == ".py":
        rep = validate_problem(path)
        rec = load_record(path)
        rep.update(format="python", tag=rec.tag)
        return rep
    rec = load_record(path)
    if not rec.historical:
        check_id(rec)
    if len(rec.statement) < 20 or "TODO" in rec.statement:
        what = "the `statement:` header line" if rec.fmt == "lean" else "the body"
        raise ValueError(f"{rec.id}: write the full problem statement in {what}.")
    if rec.fmt == "lean":
        lean.lint_problem(rec.source_text, rec.id, path.name)
    if rec.meta.get("formalizes"):
        raise ValueError(f"{rec.id}: FORMALIZES is only for Python or Lean versions of a text problem.")
    return {"problem_id": rec.id, "domain": rec.area, "proposer": rec.proposer, "format": rec.fmt, "tag": rec.tag}


def read_closer(rec: Record, path: Path, run_lean: bool = False) -> Dict[str, Any]:
    """Validate a closing file. Machine-checkable ones are verified here (Lean only if `run_lean`)."""
    suffix = closing_suffix(path.name)
    allowed = rec.allowed_closers()
    if suffix not in allowed:
        names = ", ".join(rec.id + s for s in allowed if s != ".solution.json")
        raise ValueError(f"{path.name}: {rec.id} can only be closed by {names}.")
    outcome, machine = allowed[suffix]
    info: Dict[str, Any] = {"outcome": outcome, "machine": machine, "path": path, "kind": suffix.lstrip(".")}
    if suffix.endswith(".json"):
        assert rec.py is not None
        res = read_solution(rec.py, path)
        info.update(solver=res["solver"], agent=res["agent"], method=res["method"], payload=res["solution"], eval=res["eval"])
        return info
    src = path.read_text(encoding="utf-8")
    if suffix.endswith(".lean"):
        raw = lean.parse_header(src)
        lean.lint_closing(src, rec.id, outcome, path.name)
        if run_lean:
            info["lean"] = lean.compile_check(rec.source_text, src, rec.id, outcome)
        body = src
    else:
        raw, body = parse_front_matter(src)
        if len(body.strip()) < 40:
            raise ValueError(f"{path.name}: the proof body is empty.")
    solver = raw.get("solver") or raw.get("prover", "")
    check_handle(solver, "solver", path.name, rec.historical)
    info.update(solver=solver, agent=raw.get("agent", ""), method=raw.get("method", ""), body=body.strip())
    return info


def fingerprint_record(rec: Record) -> str:
    """Structural fingerprint for duplicate detection (Python: AST; others: normalized statement code)."""
    if rec.py is not None:
        from hee.sandbox import fingerprint

        return "py:" + fingerprint(rec.py)
    if rec.fmt == "lean":
        _, body = lean.split_imports(lean.strip_comments_and_strings(rec.source_text))
        body = body.replace(lean.lean_ident(rec.id), "X")
        return "lean:" + re.sub(r"\s+", " ", body).strip()
    return "text:" + re.sub(r"[^a-z0-9]+", " ", rec.statement.lower()).strip()


def handle_ok(value: str) -> bool:
    return bool(HANDLE_RE.fullmatch(value or ""))


def dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)
