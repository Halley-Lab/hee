"""Unified folder layout (`problems/<name>/`) behind one interface.

Every problem lives in its own folder `problems/<name>/`, named after the problem:

```
problems/collatz-conjecture/
├── README.md                                          natural-language statement + YAML metadata (always present)
├── problem.lean | problem.py | (task.py + baseline.py) formal statement (starts scoring once merged)
└── proof.lean | disproof.lean | counterexample.json | witness.json | solution.py   closing file (at most one)
```

* Without a formal file, the entry is an unscored **draft**.
* With `problem.lean` (mathematics), it can be closed by `proof.lean` (`proved`) or `disproof.lean` (`disproved`),
  both verified by Lean 4 + Mathlib.
* With `problem.py` (programs and finite constructions), it can be closed by `counterexample.json` (`disproved`,
  for default `CLAIM = "forall"`) or `witness.json` (`proved`, for `CLAIM = "exists"`), verified by Python.
  A Python problem may also carry `problem.lean`, a Lean restatement of the same claim; then `proof.lean` or
  `disproof.lean` closes it too, so a true `forall` claim can be proved.
* With `task.py` + `baseline.py` (algorithmic speedup, numerical/combinatorial optimization, or lightweight ML SOTA),
  it is closed by `solution.py` (`solved`) once verified in an isolated subprocess against `TARGET`.
* Written prose proofs are not accepted.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from hee import lean
from hee.optimize import (
    BASELINE_FILE,
    RUNTIMES,
    SOLUTION_FILE,
    TASK_FILE,
    OptimizeSpec,
    fingerprint_optimize,
    load_optimize_spec,
    read_optimize_closer,
    validate_optimize_problem,
)
from hee.registry import IDENTITY_FIELDS, Attribution, attribution_fields, check_attribution, clean_affiliation, read_attribution
from hee.sandbox import (
    HANDLE_RE,
    ID_RE,
    Problem,
    check_agent,
    check_handle,
    check_problem_id,
    load_problem,
    parse_front_matter,
    read_solution,
    validate_meta,
    validate_problem,
)

README_FILE = "README.md"
FORMAL_FILES = ("problem.lean", "problem.py", TASK_FILE)
AUX_FORMAL_FILES = (BASELINE_FILE,)
ALL_FORMAL_FILES = (*FORMAL_FILES, *AUX_FORMAL_FILES)
# filename -> outcome
CLOSER_FILES: Dict[str, str] = {
    "proof.lean": "proved",
    "disproof.lean": "disproved",
    "counterexample.json": "disproved",
    "witness.json": "proved",
    SOLUTION_FILE: "solved",
}
ALLOWED_PROBLEM_FILES = {README_FILE, *ALL_FORMAL_FILES, *CLOSER_FILES}


def is_closing_file(name: str) -> bool:
    return name in CLOSER_FILES


def is_formal_file(name: str) -> bool:
    return name in ALL_FORMAL_FILES


def folder_id_of_rel(rel_path: str) -> Optional[str]:
    """`problems/collatz-conjecture/problem.lean` -> `collatz-conjecture`."""
    parts = Path(rel_path).parts
    if len(parts) == 3 and parts[0] == "problems" and ID_RE.match(parts[1]):
        return parts[1]
    return None


def problem_dirs(repo_root: Path) -> List[Path]:
    base = repo_root / "problems"
    if not base.is_dir():
        return []
    return sorted(d for d in base.iterdir() if d.is_dir() and ID_RE.match(d.name))


@dataclass
class Record:
    id: str
    dir: Path
    readme_path: Path
    formal_path: Optional[Path]
    fmt: str  # draft | lean | python | optimize
    area: str  # "draft", "lean", Python domain ("programs", ...), or optimize mode ("speedup" | "minimize" | "maximize")
    field_name: str
    statement: str
    proposer: str
    proposer_agent: str
    formalizer: str  # "" while draft
    formalizer_agent: str
    meta: Dict[str, Any]
    readme_text: str
    formal_text: str
    py: Optional[Problem] = None
    opt: Optional[OptimizeSpec] = None
    baseline_text: str = ""
    lean_text: str = ""  # problem.lean: the statement itself, or a Lean restatement of a Python problem
    proposer_attr: Optional[Attribution] = None
    formalizer_attr: Optional[Attribution] = None
    proposer_affiliation: str = ""
    formalizer_affiliation: str = ""
    proposer_raw_fields: Dict[str, Any] = field(default_factory=dict)
    formalizer_raw_fields: Dict[str, Any] = field(default_factory=dict)

    @property
    def proposer_harnesses(self) -> Tuple[str, ...]:
        return self.proposer_attr.harnesses if self.proposer_attr else ()

    @property
    def proposer_models(self) -> Tuple[str, ...]:
        return self.proposer_attr.models if self.proposer_attr else ()

    @property
    def formalizer_harnesses(self) -> Tuple[str, ...]:
        return self.formalizer_attr.harnesses if self.formalizer_attr else ()

    @property
    def formalizer_models(self) -> Tuple[str, ...]:
        return self.formalizer_attr.models if self.formalizer_attr else ()

    @property
    def has_lean(self) -> bool:
        return bool(self.lean_text)

    @property
    def path(self) -> Path:
        """Primary display file: the formal file when formalized, otherwise `README.md`."""
        return self.formal_path or self.readme_path

    @property
    def source_text(self) -> str:
        return self.formal_text if self.formal_path else self.readme_text

    @property
    def title(self) -> str:
        for line in self.statement.splitlines():
            clean = line.lstrip("#").strip()
            if clean:
                return clean
        return self.id

    @property
    def tag(self) -> str:
        return self.meta.get("tag", "original")

    @property
    def historical(self) -> bool:
        return bool(self.meta.get("historical"))

    @property
    def claim(self) -> str:
        return self.meta.get("claim", "statement")

    @property
    def runtime(self) -> str:
        return str(self.meta.get("runtime", "cpu"))

    @property
    def is_draft(self) -> bool:
        return self.formal_path is None

    def allowed_closers(self) -> Dict[str, str]:
        if self.fmt == "optimize":
            return {SOLUTION_FILE: "solved"}
        out: Dict[str, str] = {}
        if self.fmt == "python":
            out = {"witness.json": "proved"} if self.claim == "exists" else {"counterexample.json": "disproved"}
        if self.has_lean:
            out.update({"proof.lean": "proved", "disproof.lean": "disproved"})
        return out

    def closing_files(self) -> List[Path]:
        return [self.dir / name for name in CLOSER_FILES if (self.dir / name).is_file()]


def _bool(val: str) -> bool:
    return str(val).strip().lower() in ("true", "yes", "1")


def _formalizer_fields(source: Dict[str, Any], proposer_fields: Dict[str, Any], same_person: bool) -> Dict[str, Any]:
    fields = attribution_fields(source)
    if same_person and not any(k in fields for k in (*IDENTITY_FIELDS, "runs")):
        # Only the identity may be inherited. A new formalization is a separate run.
        if "runs" in proposer_fields:
            attr = read_attribution(proposer_fields)
            fields.update(harness=", ".join(attr.harnesses), model=", ".join(attr.models))
        else:
            fields.update({k: proposer_fields[k] for k in IDENTITY_FIELDS if k in proposer_fields})
    return fields


def _resolve_attr(fields: Dict[str, Any], historical: bool) -> Attribution:
    if historical:
        try:
            return read_attribution(fields)
        except ValueError:
            return Attribution(human=False, legacy=fields.get("agent", ""))
    return read_attribution(fields)


def load_record(problem_dir: Path, include_formal: bool = True) -> Record:
    """Load `problems/<name>/` (accepts either the folder or a file inside it).

    Pass `include_formal=False` when evaluating a snapshot at an earlier timestamp before the formal file
    had landed on `main`.
    """
    pdir = problem_dir if problem_dir.is_dir() else problem_dir.parent
    pid = pdir.name
    readme = pdir / README_FILE
    if not readme.is_file():
        raise FileNotFoundError(f"{pid}: missing {README_FILE} in {pdir}.")
    readme_text = readme.read_text(encoding="utf-8")
    raw, body = parse_front_matter(readme_text)
    statement = body.strip()

    historical = _bool(raw.get("historical", ""))
    runtime = (raw.get("runtime", "") or "cpu").strip().lower()
    if runtime not in RUNTIMES:
        raise ValueError(f"{pid}/{README_FILE}: runtime must be one of {RUNTIMES}, got {runtime!r}.")
    meta = validate_meta(
        {
            "tag": raw.get("tag", "original") or "original",
            "source": raw.get("source", ""),
            "source_id": raw.get("source_id", ""),
            "level": raw.get("level", ""),
            "imported": _bool(raw.get("imported", "")),
            "historical": historical,
            "claim": "statement",
        },
        f"{pid}/{README_FILE}",
    )
    meta["runtime"] = runtime
    proposer = check_handle(raw.get("proposer", ""), "proposer", f"{pid}/{README_FILE}", historical)
    proposer_aff = clean_affiliation(raw.get("affiliation", ""), f"{pid}/{README_FILE}")
    p_raw = attribution_fields(raw)
    if not p_raw and meta["tag"] == "classic" and not historical:
        p_raw = {"agent": "human"}
    p_attr = _resolve_attr(p_raw, historical)
    proposer_agent = p_attr.legacy or p_attr.display()
    field_name = raw.get("field", "")

    if include_formal:
        has_task = (pdir / TASK_FILE).is_file()
        has_base = (pdir / BASELINE_FILE).is_file()
        if has_task != has_base:
            raise ValueError(f"{pid}: optimization problems require both `{TASK_FILE}` and `{BASELINE_FILE}`.")
        if has_task and ((pdir / "problem.py").is_file() or (pdir / "problem.lean").is_file()):
            raise ValueError(f"{pid}: cannot combine `{TASK_FILE}` with `problem.py` or `problem.lean`.")

    present_formals = [pdir / f for f in FORMAL_FILES if (pdir / f).is_file()] if include_formal else []

    if not present_formals:
        return Record(
            id=pid, dir=pdir, readme_path=readme, formal_path=None, fmt="draft", area="draft",
            field_name=field_name, statement=statement, proposer=proposer, proposer_agent=proposer_agent,
            formalizer="", formalizer_agent="", meta=meta, readme_text=readme_text, formal_text="",
            proposer_attr=p_attr, formalizer_attr=None, proposer_affiliation=proposer_aff,
            proposer_raw_fields=p_raw, formalizer_raw_fields={},
        )

    # `problem.py` is the primary statement when combined with `problem.lean` (its Lean restatement).
    fpath = present_formals[-1]
    ftext = fpath.read_text(encoding="utf-8")
    if fpath.name == TASK_FILE:
        spec = load_optimize_spec(pdir, pid, default_formalizer=proposer, runtime=runtime, historical=historical)
        f_raw = _formalizer_fields(spec.attribution_fields, p_raw, spec.formalizer.lower() == proposer.lower())
        f_attr = _resolve_attr(f_raw, historical) if f_raw else Attribution(human=False)
        fagent = f_attr.legacy or f_attr.display()
        meta = dict(meta, claim=spec.mode, target=spec.target, runtime=spec.runtime)
        btext = spec.baseline_path.read_text(encoding="utf-8")
        return Record(
            id=pid, dir=pdir, readme_path=readme, formal_path=fpath, fmt="optimize", area=spec.mode,
            field_name=field_name, statement=statement, proposer=proposer, proposer_agent=proposer_agent,
            formalizer=spec.formalizer, formalizer_agent=fagent, meta=meta, readme_text=readme_text,
            formal_text=ftext, opt=spec, baseline_text=btext,
            proposer_attr=p_attr, formalizer_attr=f_attr,
            proposer_affiliation=proposer_aff, formalizer_affiliation=spec.affiliation,
            proposer_raw_fields=p_raw, formalizer_raw_fields=f_raw,
        )

    lean_path = pdir / "problem.lean"
    lean_text = lean_path.read_text(encoding="utf-8") if include_formal and lean_path.is_file() else ""
    if fpath.name == "problem.lean":
        fmeta = lean.parse_header(ftext)
        formalizer = fmeta.get("formalizer") or fmeta.get("proposer") or proposer
        check_handle(formalizer, "formalizer", f"{pid}/problem.lean", historical)
        formalizer_aff = clean_affiliation(fmeta.get("affiliation", ""), f"{pid}/problem.lean")
        f_raw = _formalizer_fields(fmeta, p_raw, formalizer.lower() == proposer.lower())
        f_attr = _resolve_attr(f_raw, historical) if f_raw else Attribution(human=False)
        fagent = f_attr.legacy or f_attr.display()
        return Record(
            id=pid, dir=pdir, readme_path=readme, formal_path=fpath, fmt="lean", area="lean",
            field_name=field_name, statement=statement, proposer=proposer, proposer_agent=proposer_agent,
            formalizer=formalizer, formalizer_agent=fagent, meta=meta, readme_text=readme_text, formal_text=ftext,
            lean_text=lean_text,
            proposer_attr=p_attr, formalizer_attr=f_attr,
            proposer_affiliation=proposer_aff, formalizer_affiliation=formalizer_aff,
            proposer_raw_fields=p_raw, formalizer_raw_fields=f_raw,
        )

    prob = load_problem(
        fpath, problem_id=pid, statement_override=statement, default_formalizer=proposer, historical_override=historical
    )
    if lean_text:
        clean_affiliation(lean.parse_header(lean_text).get("affiliation", ""), f"{pid}/problem.lean")
    meta = dict(meta, claim=prob.claim)
    f_raw = _formalizer_fields(prob.meta, p_raw, prob.formalizer.lower() == proposer.lower())
    f_attr = _resolve_attr(f_raw, historical) if f_raw else Attribution(human=False)
    fagent = f_attr.legacy or f_attr.display()
    return Record(
        id=pid, dir=pdir, readme_path=readme, formal_path=fpath, fmt="python", area=prob.domain_spec.name,
        field_name=field_name, statement=statement, proposer=proposer, proposer_agent=proposer_agent,
        formalizer=prob.formalizer, formalizer_agent=fagent, meta=meta, readme_text=readme_text,
        formal_text=ftext, py=prob, lean_text=lean_text,
        proposer_attr=p_attr, formalizer_attr=f_attr,
        proposer_affiliation=proposer_aff, formalizer_affiliation=str(prob.meta.get("affiliation", "")),
        proposer_raw_fields=p_raw, formalizer_raw_fields=f_raw,
    )


def validate_record(
    problem_dir: Path,
    allow_fast_baseline: bool = False,
    allow_missing_science: bool = False,
    run_bench: bool = True,
    strict_speedup: bool = False,
) -> Dict[str, Any]:
    """Static + baseline checks for one problem folder (no Lean toolchain needed)."""
    rec = load_record(problem_dir)
    if not rec.historical:
        check_problem_id(rec.id)
        check_attribution(rec.proposer_raw_fields, f"{rec.id}/{README_FILE}", rec.historical)
        if not rec.is_draft and rec.formal_path is not None:
            check_attribution(rec.formalizer_raw_fields, f"{rec.id}/{rec.formal_path.name}", rec.historical)
    if len(rec.statement) < 20 or "TODO" in rec.statement or "TODO" in rec.readme_text:
        raise ValueError(f"{rec.id}: write the full problem statement in {README_FILE} (and remove TODOs).")
    if rec.fmt == "optimize":
        assert rec.opt is not None
        rep = validate_optimize_problem(
            rec.dir, problem_id=rec.id, default_formalizer=rec.proposer, runtime=rec.opt.runtime,
            historical=rec.historical, allow_fast_baseline=allow_fast_baseline,
            allow_missing_science=allow_missing_science, run_bench=run_bench,
            strict_speedup=strict_speedup,
        )
        rep.update(proposer=rec.proposer, tag=rec.tag)
        return rep
    if rec.fmt == "lean":
        if "TODO" in rec.formal_text:
            raise ValueError(f"{rec.id}: remove TODOs from problem.lean.")
        lean.lint_problem(rec.formal_text, rec.id, f"{rec.id}/problem.lean")
        return {
            "problem_id": rec.id, "format": "lean", "domain": "lean",
            "proposer": rec.proposer, "formalizer": rec.formalizer, "tag": rec.tag,
        }
    if rec.fmt == "python":
        assert rec.formal_path is not None
        rep = validate_problem(
            rec.formal_path, problem_id=rec.id, statement_override=rec.statement,
            default_formalizer=rec.proposer, historical_override=rec.historical,
        )
        rep.update(format="python", proposer=rec.proposer, tag=rec.tag)
        if rec.has_lean:
            lean.lint_problem(rec.lean_text, rec.id, f"{rec.id}/problem.lean")
            rep["lean_restatement"] = True
        return rep
    return {"problem_id": rec.id, "format": "draft", "domain": "draft", "proposer": rec.proposer, "tag": rec.tag}


def read_closer(
    rec: Record,
    path: Path,
    run_lean: bool = False,
    run_bench: bool = True,
    *,
    allow_partial: bool = True,
    incumbent_source: Optional[str] = None,
    min_partial_speedup: float = 1.5,
    min_record_improvement: float = 1.25,
) -> Dict[str, Any]:
    """Validate a closing file (`proof.lean`, `disproof.lean`, `counterexample.json`, `witness.json`, `solution.py`)."""
    if rec.is_draft:
        raise ValueError(
            f"{rec.id} is an unformalized draft; formalize it with problem.lean, problem.py, or task.py + baseline.py first."
        )
    allowed = rec.allowed_closers()
    if path.name not in allowed:
        names = ", ".join(sorted(allowed))
        raise ValueError(f"{path.name}: {rec.id} ({rec.fmt}) can only be closed by {names}.")
    if path.name == SOLUTION_FILE:
        assert rec.opt is not None
        return read_optimize_closer(
            rec.opt,
            path,
            run_bench=run_bench,
            allow_partial=allow_partial,
            incumbent_source=incumbent_source,
            min_partial_speedup=min_partial_speedup,
            min_record_improvement=min_record_improvement,
        )
    outcome = allowed[path.name]
    info: Dict[str, Any] = {"outcome": outcome, "machine": True, "path": path, "kind": path.name}
    if path.suffix == ".json":
        assert rec.py is not None
        res = read_solution(rec.py, path, run_eval=run_bench)
        info.update(
            solver=res["solver"],
            affiliation=res["affiliation"],
            agent=res["agent"],
            harness=res["harness"],
            model=res["model"],
            harnesses=res["harnesses"],
            models=res["models"],
            attribution=res["attribution"],
            raw_attribution=res["raw_attribution"],
            method=res["method"],
            payload=res["solution"],
            eval=res["eval"],
        )
        return info
    src = path.read_text(encoding="utf-8")
    raw = lean.parse_header(src)
    lean.lint_closing(src, rec.id, outcome, f"{rec.id}/{path.name}")
    if run_lean:
        info["lean"] = lean.compile_check(rec.lean_text, src, rec.id, outcome)
    solver = raw.get("solver") or raw.get("prover", "")
    check_handle(solver, "solver", f"{rec.id}/{path.name}", rec.historical)
    affiliation = clean_affiliation(raw.get("affiliation", ""), f"{rec.id}/{path.name}")
    raw_attr = attribution_fields(raw)
    attr, _ = check_attribution(raw_attr, f"{rec.id}/{path.name}", rec.historical)
    info.update(
        solver=solver,
        affiliation=affiliation,
        agent=attr.legacy or attr.display(),
        harness=raw_attr.get("harness", ""),
        model=raw_attr.get("model", ""),
        harnesses=list(attr.harnesses),
        models=list(attr.models),
        attribution=attr,
        raw_attribution=raw_attr,
        method=raw.get("method", ""),
        body=src.strip(),
    )
    return info


def fingerprint_record(rec: Record) -> str:
    """Structural fingerprint of the formal statement (or normalized prose while still a draft)."""
    if rec.opt is not None:
        return "opt:" + fingerprint_optimize(rec.opt)
    if rec.py is not None:
        from hee.sandbox import fingerprint

        return "py:" + fingerprint(rec.py)
    if rec.fmt == "lean":
        _, body = lean.split_imports(lean.strip_comments_and_strings(rec.formal_text))
        body = body.replace(lean.lean_ident(rec.id), "X")
        return "lean:" + re.sub(r"\s+", " ", body).strip()
    return "draft:" + re.sub(r"[^a-z0-9]+", " ", rec.statement.lower()).strip()


def handle_ok(value: str) -> bool:
    return bool(HANDLE_RE.fullmatch(value or ""))


def dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)
