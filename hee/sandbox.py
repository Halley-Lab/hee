"""Problem loader, static safety lint, solution / proof verification, and the baseline local-search solver.

Note: the AST lint below keeps problem files small, pure and deterministic and blocks the obvious
escape hatches, but it is *not* a security boundary. Untrusted pull requests are only ever executed
inside disposable CI runners.
"""

from __future__ import annotations

import ast
from contextlib import contextmanager
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import random
import re
import signal
import threading
import types
from typing import Any, Callable, Dict, Iterator, Optional, Tuple

from hee.primitives import DOMAINS, PREFIX_TO_DOMAIN, TYPE_TO_DOMAIN, DomainSpec, get_domain

ALLOWED_MODULES = (
    "__future__", "math", "fractions", "itertools", "functools", "collections", "typing", "hee.primitives",
)
# Modules that may be bound as names (`import math`); everything else must be `from X import name`.
ALLOWED_MODULE_VALUES = {"math", "itertools"}
BANNED_NAMES = {
    "open", "eval", "exec", "compile", "__import__", "input", "breakpoint", "help", "exit", "quit",
    "globals", "locals", "vars", "dir", "getattr", "setattr", "delattr", "type", "object", "super",
    "memoryview", "classmethod", "staticmethod", "property", "format",
}
BANNED_ATTRS = {"format", "format_map", "mro"}
BANNED_NODES = (ast.ClassDef, ast.AsyncFunctionDef, ast.With, ast.AsyncWith, ast.Global, ast.Nonlocal, ast.Await)
MAX_AST_NODES = 200
FLOAT_MARGIN = 1e-9
EVAL_TIMEOUT_S = 10.0
MIN_PRECHECK_INPUTS = 10
PRECHECK_SEED = 202612
ID_RE = re.compile(r"^HEE-([A-Z])-(\d{4})(-v[2-9]\d*)?$")


@dataclass
class Problem:
    problem_id: str
    statement: str
    proposer: str
    historical: bool
    path: Path
    source: str
    domain_spec: DomainSpec
    domain_fn: Callable[[Any], bool]
    check_fn: Callable[[Any], bool]
    margin_fn: Optional[Callable[[Any], Tuple[Any, Any, str]]]
    check_expr_str: str
    tree: ast.Module
    meta: Dict[str, Any] = field(default_factory=dict)

    @property
    def title(self) -> str:
        return self.statement.splitlines()[0].strip()

    @property
    def claim(self) -> str:
        """"forall": the claim is `check(x)` for every x in the domain (closed by a counterexample).
        "exists": the claim is that some x in the domain has `check(x)` (closed by a witness)."""
        return self.meta.get("claim", "forall")


# --------------------------------------------------------------------------------------------------
# Time limit
# --------------------------------------------------------------------------------------------------

@contextmanager
def time_limit(seconds: float) -> Iterator[None]:
    """Abort with TimeoutError after `seconds` (Unix main thread only; elsewhere a no-op)."""
    usable = hasattr(signal, "SIGALRM") and threading.current_thread() is threading.main_thread()
    if not usable:
        yield
        return

    def _raise(signum: int, frame: Any) -> None:
        raise TimeoutError(f"evaluation exceeded {seconds:g}s")

    previous = signal.signal(signal.SIGALRM, _raise)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


# --------------------------------------------------------------------------------------------------
# Static lint
# --------------------------------------------------------------------------------------------------

def _module_allowed(name: str) -> bool:
    return any(name == m or name.startswith(m + ".") for m in ALLOWED_MODULES)


def verify_problem_ast(source: str, filename: str = "<problem.py>") -> ast.Module:
    """Enforce the deterministic pure-math subset and a compact AST."""
    tree = ast.parse(source, filename=filename)
    node_count = sum(1 for _ in ast.walk(tree))
    if node_count > MAX_AST_NODES:
        raise ValueError(f"Problem AST has {node_count} nodes (max {MAX_AST_NODES}). Keep problems concise.")

    for node in ast.walk(tree):
        if isinstance(node, BANNED_NODES):
            raise ValueError(f"`{type(node).__name__}` is not allowed in problem files.")
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in ALLOWED_MODULE_VALUES:
                    raise ValueError(f"Disallowed import: {alias.name!r} (use `from <module> import <name>`).")
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level or not _module_allowed(mod):
                raise ValueError(f"Disallowed import from: {mod!r}.")
            if any(alias.name == "*" or alias.name.startswith("_") for alias in node.names):
                raise ValueError("Star imports and private names are not allowed.")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            raise ValueError(f"Disallowed builtin identifier: {node.id!r}.")
        elif isinstance(node, ast.Name) and node.id.startswith("__") and node.id != "__name__":
            raise ValueError(f"Dunder names are not allowed: {node.id!r}.")
        elif isinstance(node, ast.Attribute) and (node.attr.startswith("_") or node.attr in BANNED_ATTRS):
            raise ValueError(f"Attribute access is not allowed: {node.attr!r}.")

    allowed_top = (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign, ast.FunctionDef)
    for i, node in enumerate(tree.body):
        is_docstring = i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        if not (is_docstring or isinstance(node, allowed_top)):
            raise ValueError(f"Top-level `{type(node).__name__}` is not allowed; use constants and functions only.")

    top_funcs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for required in ("domain", "check"):
        if required not in top_funcs:
            raise ValueError(f"{filename} must define `{required}(x) -> bool`.")
    return tree


def _infer_domain(tree: ast.Module) -> Optional[str]:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "domain" and node.args.args:
            ann = node.args.args[0].annotation
            name = ann.id if isinstance(ann, ast.Name) else (str(ann.value) if isinstance(ann, ast.Constant) else "")
            if name in TYPE_TO_DOMAIN:
                return TYPE_TO_DOMAIN[name]
    return None


def _build_margin_extractor(
    tree: ast.Module, filename: str, env: Dict[str, Any]
) -> Tuple[Optional[Callable[[Any], Tuple[Any, Any, str]]], str]:
    """If `check` ends in a single comparison `return lhs <op> rhs`, build a function returning (lhs, rhs, op)."""
    op_map = {ast.LtE: "<=", ast.Lt: "<", ast.GtE: ">=", ast.Gt: ">", ast.Eq: "==", ast.NotEq: "!="}
    for node in tree.body:
        if not (isinstance(node, ast.FunctionDef) and node.name == "check" and len(node.args.args) == 1 and node.body):
            continue
        last = node.body[-1]
        if not (isinstance(last, ast.Return) and last.value is not None):
            return None, "check(x)"
        expr_str = ast.unparse(last.value)
        cmp = last.value
        if not (isinstance(cmp, ast.Compare) and len(cmp.ops) == 1):
            return None, expr_str
        op = op_map.get(type(cmp.ops[0]))
        if op not in ("<=", "<", ">=", ">"):
            return None, expr_str
        ret = ast.Return(value=ast.Tuple(elts=[cmp.left, cmp.comparators[0], ast.Constant(value=op)], ctx=ast.Load()))
        fn = ast.FunctionDef(name="_hee_margin", args=node.args, body=list(node.body[:-1]) + [ret], decorator_list=[])
        mod = ast.Module(body=[fn], type_ignores=[])
        ast.fix_missing_locations(mod)
        ns: Dict[str, Any] = dict(env)
        exec(compile(mod, filename, "exec"), ns)
        return ns["_hee_margin"], expr_str
    return None, "check(x)"


# --------------------------------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------------------------------

def load_problem(py_path: Path) -> Problem:
    if not py_path.exists():
        raise FileNotFoundError(f"Problem file not found: {py_path}")
    source = py_path.read_text(encoding="utf-8")
    tree = verify_problem_ast(source, str(py_path))

    statement = (ast.get_docstring(tree) or "").strip()
    if not statement:
        raise ValueError(f"{py_path.name} must begin with a module docstring stating the problem.")

    domain_name = _infer_domain(tree)
    if domain_name is None:
        raise ValueError(f"{py_path.name}: annotate `domain(x: <Type>)` with one of {sorted(TYPE_TO_DOMAIN)}.")
    domain_spec = get_domain(domain_name)

    # Run the imports alone first so no module object (e.g. `from typing import sys`) is ever reachable
    # by contributor code, then run the rest of the file.
    imports = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    rest = [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom))]
    env: Dict[str, Any] = {"__name__": "hee_problem"}
    exec(compile(ast.Module(body=imports, type_ignores=[]), str(py_path), "exec"), env)
    for key, val in env.items():
        if isinstance(val, types.ModuleType) and val.__name__ not in ALLOWED_MODULE_VALUES:
            raise ValueError(f"{py_path.name}: name {key!r} binds module {val.__name__!r}; import functions instead.")
    with time_limit(EVAL_TIMEOUT_S):
        exec(compile(ast.Module(body=rest, type_ignores=[]), str(py_path), "exec"), env)

    historical = env.get("HISTORICAL", False) is True
    proposer = env.get("PROPOSER")
    if not isinstance(proposer, str) or not proposer.strip():
        raise ValueError(f"{py_path.name} must set `PROPOSER = '@github-handle'`.")
    if not historical and not re.fullmatch(r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", proposer):
        raise ValueError(f"{py_path.name}: PROPOSER must be a GitHub handle like '@octocat', got {proposer!r}.")
    meta = read_python_meta(env, py_path.name, historical)

    margin_fn, expr_str = _build_margin_extractor(tree, str(py_path), env)
    return Problem(
        problem_id=py_path.stem,
        statement=statement,
        proposer=proposer,
        historical=historical,
        path=py_path,
        source=source,
        domain_spec=domain_spec,
        domain_fn=env["domain"],
        check_fn=env["check"],
        margin_fn=margin_fn,
        check_expr_str=expr_str,
        tree=tree,
        meta=meta,
    )


TAGS = ("original", "classic")
TIERS = ("C", "B", "A", "Grand")
CLAIMS = ("forall", "exists")


def validate_meta(meta: Dict[str, Any], where: str) -> Dict[str, Any]:
    """Shared checks for problem metadata, whatever the file format."""
    tag = meta.get("tag", "original")
    if tag not in TAGS:
        raise ValueError(f"{where}: tag must be one of {TAGS}, got {tag!r}.")
    meta["tag"] = tag
    if tag == "classic" and not meta.get("historical"):
        for key in ("source", "source_id", "tier"):
            if not str(meta.get(key, "")).strip():
                raise ValueError(f"{where}: classic problems must set {key.upper()} (source, source_id, tier).")
        if meta["tier"] not in TIERS:
            raise ValueError(f"{where}: tier must be one of {TIERS}, got {meta['tier']!r}.")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*:[A-Za-z0-9._/-]+", str(meta["source_id"])):
            raise ValueError(f"{where}: source_id must look like 'erdos:123' or 'oeis:A000045'.")
    if tag == "original" and meta.get("imported"):
        raise ValueError(f"{where}: only classic problems can be IMPORTED.")
    formalizes = meta.get("formalizes")
    if formalizes and not ID_RE.match(str(formalizes)):
        raise ValueError(f"{where}: FORMALIZES must be a problem ID like HEE-T-0003.")
    return meta


def read_python_meta(env: Dict[str, Any], where: str, historical: bool) -> Dict[str, Any]:
    def text(key: str) -> str:
        val = env.get(key, "")
        if not isinstance(val, str):
            raise ValueError(f"{where}: {key} must be a string.")
        return val.strip()

    claim = text("CLAIM") or "forall"
    if claim not in CLAIMS:
        raise ValueError(f"{where}: CLAIM must be 'forall' or 'exists', got {claim!r}.")
    meta = {
        "tag": text("TAG") or "original",
        "agent": text("AGENT"),
        "source": text("SOURCE"),
        "source_id": text("SOURCE_ID"),
        "tier": text("TIER"),
        "claim": claim,
        "formalizes": text("FORMALIZES"),
        "imported": env.get("IMPORTED", False) is True,
        "historical": historical,
    }
    return validate_meta(meta, where)


def check_problem_id(problem: Problem) -> None:
    """IDs look like HEE-G-0042 (or HEE-G-0042-v2); the letter must match the domain and its folder."""
    m = ID_RE.match(problem.problem_id)
    if not m:
        raise ValueError(f"{problem.problem_id}: IDs must look like HEE-G-0042 or HEE-G-0042-v2.")
    expected = PREFIX_TO_DOMAIN.get(m.group(1))
    if expected != problem.domain_spec.name:
        raise ValueError(
            f"{problem.problem_id}: prefix {m.group(1)!r} does not match domain {problem.domain_spec.name!r} "
            f"(use HEE-{problem.domain_spec.prefix}-NNNN)."
        )
    if problem.path.parent.name != problem.domain_spec.name:
        raise ValueError(f"{problem.problem_id}: file must live in problems/{problem.domain_spec.name}/.")


class _Normalize(ast.NodeTransformer):
    def __init__(self, arg: str) -> None:
        self.arg = arg

    def visit_Name(self, node: ast.Name) -> ast.AST:
        return ast.copy_location(ast.Name(id="x" if node.id == self.arg else node.id, ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        return ast.copy_location(ast.arg(arg="x" if node.arg == self.arg else node.arg, annotation=None), node)


def fingerprint(problem: Problem) -> str:
    """Structural fingerprint of `domain` + `check` (ignores docstrings, metadata and argument names)."""
    parts = []
    for node in problem.tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in ("domain", "check"):
            arg = node.args.args[0].arg if node.args.args else "x"
            clone = ast.parse(ast.unparse(node)).body[0]
            clone = _Normalize(arg).visit(clone)
            clone.returns = None
            parts.append(ast.dump(clone, annotate_fields=False))
    return "\n".join(sorted(parts))


# --------------------------------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------------------------------

def evaluate_solution(problem: Problem, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Does `x` close the problem?

    * `CLAIM = "forall"` (default): x closes it as a counterexample if `domain(x)` and not `check(x)`.
    * `CLAIM = "exists"`: x closes it as a witness if `domain(x)` and `check(x)`.
    """
    exists = problem.claim == "exists"
    obj = problem.domain_spec.from_json(payload)
    with time_limit(EVAL_TIMEOUT_S):
        in_domain = bool(problem.domain_fn(obj))
        if not in_domain:
            return {
                "in_domain": False,
                "holds": False if exists else True,
                "is_valid_solution": False,
                "closes_as": None,
                "complexity": obj.complexity(),
                "detail": "Input does not satisfy domain(x).",
            }
        holds = bool(problem.check_fn(obj))
        lhs = rhs = op = None
        gap = 0.0
        if problem.margin_fn is not None:
            lhs, rhs, op = problem.margin_fn(obj)
            if isinstance(lhs, (int, float)) and isinstance(rhs, (int, float)):
                gap = float(lhs - rhs) if op in ("<=", "<") else float(rhs - lhs)
                # Floating-point invariants need a clear margin before a comparison counts as flipped.
                if isinstance(lhs, float) or isinstance(rhs, float):
                    if not exists and not holds and gap <= FLOAT_MARGIN:
                        holds = True
                    if exists and holds and gap > -FLOAT_MARGIN:
                        holds = False
                lhs, rhs = float(lhs), float(rhs)
    closes = holds if exists else not holds
    return {
        "in_domain": True,
        "holds": holds,
        "is_valid_solution": closes,
        "closes_as": ("proof" if exists else "disproof") if closes else None,
        "complexity": obj.complexity(),
        "lhs": lhs,
        "rhs": rhs,
        "op": op,
        "violation_gap": gap,
    }


def validate_problem(py_path: Path) -> Dict[str, Any]:
    """Lint the file, check its ID, and make sure the claim is not settled by >= 10 small pre-check inputs.

    For a "forall" claim `check` must hold on every pre-check input; for an "exists" claim no pre-check
    input may already be a witness.
    """
    prob = load_problem(py_path)
    if not prob.historical:
        check_problem_id(prob)
    if "TODO" in prob.statement:
        raise ValueError(f"{prob.problem_id}: replace the TODO docstring with your problem statement.")
    tested = 0
    for family, obj in prob.domain_spec.house_gate(PRECHECK_SEED):
        with time_limit(EVAL_TIMEOUT_S):
            inside = prob.domain_fn(obj)
        if inside:
            tested += 1
            if evaluate_solution(prob, obj.to_json())["is_valid_solution"]:
                what = "a witness" if prob.claim == "exists" else "a counterexample"
                raise ValueError(
                    f"{prob.problem_id} is already settled by {what} among the small pre-check inputs "
                    f"({family}): {json.dumps(obj.to_json())}"
                )
    if tested < MIN_PRECHECK_INPUTS:
        raise ValueError(
            f"{prob.problem_id}: domain(x) matched only {tested} pre-check inputs (need >= {MIN_PRECHECK_INPUTS})."
        )
    return {"problem_id": prob.problem_id, "domain": prob.domain_spec.name, "proposer": prob.proposer, "precheck": tested}


# --------------------------------------------------------------------------------------------------
# Closing files: <ID>.disproof.json (counterexample) and <ID>.proof.json (witness)
# --------------------------------------------------------------------------------------------------

HANDLE_RE = re.compile(r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
PAYLOAD_KEYS = ("counterexample", "witness", "solution")  # "solution": legacy v0.2 files


def extract_solution_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    """Accept a full closing JSON file, or just the bare `x` object."""
    for key in PAYLOAD_KEYS:
        if isinstance(data.get(key), dict):
            return data[key]
    if "solver" in data:
        raise ValueError("The JSON file must hold the object under 'counterexample' (or 'witness' for exists-claims).")
    return data


def parse_front_matter(text: str) -> Tuple[Dict[str, str], str]:
    """Split a Markdown/Lean-comment style `---` front-matter block (`key: value` lines) from the body."""
    meta: Dict[str, str] = {}
    body = text
    if text.startswith("---"):
        head, sep, rest = text[3:].partition("\n---")
        if sep:
            body = rest[rest.find("\n") + 1:] if "\n" in rest else ""
            for line in head.strip().splitlines():
                key, colon, val = line.partition(":")
                if colon:
                    meta[key.strip().lower()] = val.strip().strip("\"'")
    return meta, body


def check_handle(value: str, field_name: str, where: str, historical: bool = False) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where} must set '{field_name}'.")
    if not historical and not HANDLE_RE.fullmatch(value):
        raise ValueError(f"{where}: '{field_name}' must be a GitHub handle like '@octocat', got {value!r}.")
    return value


def read_solution(problem: Problem, solution_path: Path) -> Dict[str, Any]:
    """Verify `<ID>.disproof.json` (forall-claims) or `<ID>.proof.json` (exists-claims) by machine."""
    data = json.loads(solution_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{solution_path.name} must be a JSON object.")
    solver = check_handle(data.get("solver", ""), "solver", solution_path.name, problem.historical)
    name = solution_path.name
    expected = ".proof.json" if problem.claim == "exists" else (".disproof.json", ".solution.json")
    if not name.endswith(expected):
        kind = "a witness in <ID>.proof.json" if problem.claim == "exists" else "a counterexample in <ID>.disproof.json"
        raise ValueError(f"{name}: {problem.problem_id} is a {problem.claim}-claim, so it is closed by {kind}.")
    payload = extract_solution_payload(data)
    result = evaluate_solution(problem, payload)
    if not result["is_valid_solution"]:
        what = "a witness for" if problem.claim == "exists" else "a counterexample to"
        raise ValueError(f"{name} is NOT {what} {problem.problem_id}.")
    return {
        "solver": solver,
        "agent": str(data.get("agent", "")),
        "method": str(data.get("method", "")),
        "solution": payload,
        "eval": result,
    }


# --------------------------------------------------------------------------------------------------
# Baseline solver
# --------------------------------------------------------------------------------------------------

def search_solution(problem: Problem, steps: int = 3000, seed: int = 7) -> Optional[Dict[str, Any]]:
    """Simulated-annealing local search over mutations of the pre-check inputs.

    Looks for a counterexample (forall-claims) or a witness (exists-claims).
    """
    rng = random.Random(seed)
    sign = -1.0 if problem.claim == "exists" else 1.0
    with time_limit(EVAL_TIMEOUT_S):
        pool = [obj for _, obj in problem.domain_spec.house_gate(seed) if problem.domain_fn(obj)]
    if not pool:
        return None

    def score(obj: Any) -> Tuple[Dict[str, Any], float]:
        res = evaluate_solution(problem, obj.to_json())
        return res, sign * float(res.get("violation_gap", -1.0))

    cur = rng.choice(pool)
    res, cur_score = score(cur)
    if res["is_valid_solution"]:
        return {"solution": cur.to_json(), "eval": res, "step": 0}

    for step in range(1, steps + 1):
        if step % 250 == 0:
            cur = rng.choice(pool)
            _, cur_score = score(cur)
        cand = problem.domain_spec.mutate(cur, rng)
        with time_limit(EVAL_TIMEOUT_S):
            inside = problem.domain_fn(cand)
        if not inside:
            continue
        res, cand_score = score(cand)
        if res["is_valid_solution"]:
            return {"solution": cand.to_json(), "eval": res, "step": step}
        temp = max(0.02, 1.0 - step / float(steps))
        if cand_score >= cur_score or rng.random() < math.exp(max(-50.0, (cand_score - cur_score) / temp)):
            cur, cur_score = cand, cand_score
    return None
