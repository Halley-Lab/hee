"""Canonical registry and attribution parser/validator for HEE harnesses and LLM models.

Two valid submission forms:
  1. Pure human: `agent: human` (no `harness` / `model`).
  2. AI-assisted: `harness` + `model` comma-separated, up to 3 paired entries
     (e.g. `harness: codex` and `model: gpt-5.5`).

`model` supports three semantics:
  - Concrete model slug (e.g. `gpt-6.2-astra`) -> credited on both harness and model boards.
  - `none` -> non-LLM harness only (`llm: false` in `registry.json`, e.g. `hee-baseline`).
  - `undisclosed` -> model-opaque harness only (`model_opaque: true`, e.g. `dot`).
    Credited on the harness board only, never on the AI models board.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Mapping, Optional, Tuple

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,47}$")
RESERVED_MODELS = ("none", "undisclosed")
NON_TIER_EFFORTS = frozenset({"", "unavailable", "default", "none", "auto"})
EFFORT_SUFFIX_RE = re.compile(r"-(?:minimal|low|medium|high|xhigh|extended)$")
IDENTITY_FIELDS = ("harness", "model", "agent")
RUN_FIELDS = ("reasoning_effort", "primary_model", "run_parameters")
ATTRIBUTION_FIELDS = (*IDENTITY_FIELDS, *RUN_FIELDS, "runs")
ATTRIBUTION_SCHEMA = 1


_QUALIFIER_RE = re.compile(
    r"\s*\((?:ai[- ]assisted|human[- ](?:assisted|guided)|assisted|hee challenger[^)]*)\)\s*$",
    re.IGNORECASE,
)
_PAREN_MODEL_RE = re.compile(r"^([^(]+?)\s*\(([^()]+)\)$")
_HUMAN_TOKENS = {"human", "pure human", "hand computation"}
_BAD_VALUES = {"", "?", "tbd", "n/a", "none", "null", "unknown", "model or human"}
_BAD_AFFILIATIONS = {"?", "tbd", "todo", "n/a", "none", "null", "unknown", "your university or lab"}

FORMS_HINT = (
    "use either 'agent: human' (if no AI was used) or report each AI harness/model pair in 'runs' or separate fields "
    "(e.g. harness: \"codex\", model: \"gpt-5.5\"; or HARNESS = \"codex\", MODEL = \"gpt-5.5\")"
)


def clean_affiliation(val: Any, where: str) -> str:
    """Validate optional contributor `affiliation` (`""` when omitted)."""
    if val is None or val == "":
        return ""
    if not isinstance(val, str):
        raise ValueError(f"{where}: 'affiliation' must be a string (or omit it).")
    if "\n" in val or "\r" in val:
        raise ValueError(f"{where}: 'affiliation' must be a single line of at most 120 characters.")
    clean = " ".join(val.split())
    if not clean:
        return ""
    if len(clean) > 120:
        raise ValueError(f"{where}: 'affiliation' must be a single line of at most 120 characters.")
    low = clean.lower()
    if low in _BAD_AFFILIATIONS or "todo" in low or (clean.startswith("<") and clean.endswith(">")):
        raise ValueError(
            f"{where}: invalid placeholder affiliation {clean!r}; enter your institution or omit 'affiliation'."
        )
    return clean


def attribution_fields(source: Mapping[str, Any], *, python: bool = False) -> Dict[str, Any]:
    fields = {}
    for key in ATTRIBUTION_FIELDS:
        value = source.get(key.upper() if python else key)
        if value not in ("", None):
            fields[key] = value
    return fields


def json_header_value(key: str, value: str, comment: str) -> Optional[str]:
    """Keep comment markers inside inline JSON strings in Markdown and Lean headers."""
    raw = value.lstrip()
    if key not in ("runs", "run_parameters") or not raw.startswith(("[", "{")):
        return None
    try:
        _, end = json.JSONDecoder().raw_decode(raw)
    except ValueError:
        return raw  # Attribution validation reports malformed JSON with its field name.
    return raw[:end] if raw[end:].lstrip().startswith(comment) else raw.strip()


def model_key(name: str) -> str:
    """Case- and separator-insensitive key so `'OpenAI Dot'` and `'openai-dot'` normalize identically."""
    return re.sub(r"[\s._-]+", "", (name or "").strip().lower())


@lru_cache(maxsize=1)
def load_registry() -> Dict[str, Any]:
    path = Path(__file__).with_name("registry.json")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _lookup_tables() -> Tuple[Dict[str, str], Dict[str, str], frozenset]:
    reg = load_registry()
    h_map: Dict[str, str] = {}
    for slug, info in reg.get("harnesses", {}).items():
        for raw in (slug, info.get("label", ""), *info.get("aliases", ())):
            k = model_key(raw)
            if k:
                h_map[k] = slug
    m_map: Dict[str, str] = {}
    for slug, info in reg.get("models", {}).items():
        for raw in (slug, info.get("label", ""), *info.get("aliases", ())):
            k = model_key(raw)
            if k:
                m_map[k] = slug
    fams = frozenset(model_key(f) for f in reg.get("families", ()) if model_key(f))
    return h_map, m_map, fams


def canonical(kind: str, raw: str) -> Tuple[str, bool]:
    """Normalize a harness or model name via `registry.json` -> `(slug_or_clean, known)`."""
    h_map, m_map, _ = _lookup_tables()
    clean = _QUALIFIER_RE.sub("", (raw or "").strip()).strip()
    if not clean:
        return "", False
    table = h_map if kind == "harness" else m_map
    k = model_key(clean)
    if k in table:
        return table[k], True
    return clean, False


def harness_info(slug: str) -> Dict[str, Any]:
    return dict(load_registry().get("harnesses", {}).get(slug, {}))


def model_info(slug: str) -> Dict[str, Any]:
    return dict(load_registry().get("models", {}).get(slug, {}))


def is_non_llm_harness(slug: str) -> bool:
    return harness_info(slug).get("llm") is False


def is_model_opaque_harness(slug: str) -> bool:
    return harness_info(slug).get("model_opaque") is True


def documented_model(slug: str) -> str:
    return str(harness_info(slug).get("documented_model", "") or "")


def is_family_name(raw: str) -> bool:
    _, _, fams = _lookup_tables()
    k = model_key(raw)
    return bool(k and k in fams)


def is_scored_model(model: str) -> bool:
    m = (model or "").strip().lower()
    return bool(m) and m not in RESERVED_MODELS and m not in _HUMAN_TOKENS


def format_model_tier(model: str, effort: Optional[str]) -> str:
    """Format a `(model, reasoning_effort)` slot for run details (`model (effort)` when a tier is set)."""
    e = (effort or "").strip().lower()
    if not model or not is_scored_model(model) or e in NON_TIER_EFFORTS:
        return model
    return f"{model} ({e})"


@dataclass(frozen=True)
class Attribution:
    human: bool
    harnesses: Tuple[str, ...] = ()
    models: Tuple[str, ...] = ()
    legacy: str = ""
    reasoning_efforts: Tuple[Optional[str], ...] = ()
    primary_model: str = ""
    run_parameters: Tuple[Dict[str, Any], ...] = ()

    def run_disclosure(self) -> Dict[str, Any]:
        slots = []
        for index, (harness, model) in enumerate(self.pairs):
            effort = self.reasoning_efforts[index] if self.reasoning_efforts else None
            if effort:
                status = "unavailable" if effort == "unavailable" else "reported"
            elif is_model_opaque_harness(harness) or is_non_llm_harness(harness):
                status = "exempt"
            else:
                status = "not_reported"
            slot = {"harness": harness, "model": model, "reasoning_effort": effort, "effort_status": status}
            if self.run_parameters and self.run_parameters[index]:
                slot["run_parameters"] = self.run_parameters[index]
            slots.append(slot)
        return {"human": self.human, "runs": slots, "primary_model": self.primary_model or None}

    @property
    def pairs(self) -> Tuple[Tuple[str, str], ...]:
        return tuple(zip(self.harnesses, self.models))

    @property
    def scored_pairs(self) -> List[Tuple[str, str]]:
        """Keep canonical IDs for credit. Effort is a property of the run."""
        return [] if self.human else list(self.pairs)

    @property
    def display_pairs(self) -> List[Tuple[str, str]]:
        if self.human:
            return []
        out: List[Tuple[str, str]] = []
        for idx, (h, m) in enumerate(self.pairs):
            eff = self.reasoning_efforts[idx] if idx < len(self.reasoning_efforts) else None
            out.append((h, format_model_tier(m, eff)))
        return out

    @property
    def is_ai(self) -> bool:
        if self.human:
            return False
        if self.pairs:
            return True
        return False

    @property
    def scored_models(self) -> List[str]:
        return list(dict.fromkeys(m for _, m in self.pairs if is_scored_model(m)))

    @property
    def scored_harnesses(self) -> List[str]:
        return list(dict.fromkeys(h for h, _ in self.pairs if h))

    def display(self) -> str:
        if self.human:
            return "human"
        if self.display_pairs:
            parts = []
            for h, m in self.display_pairs:
                if h and m:
                    parts.append(f"{h}/{m}")
                elif h:
                    parts.append(h)
                elif m:
                    parts.append(m)
            return " + ".join(parts)
        return self.legacy

    def badges(self) -> List[str]:
        if self.human:
            return ["human"]
        if not self.display_pairs:
            return []
        out: List[str] = []
        for h, m in self.display_pairs:
            if h and m and h.lower() != m.lower():
                out.append(f"{h}/{m}")
            else:
                out.append(m or h)
        return out


def _get_ci(fields: Mapping[str, Any], name: str) -> Any:
    for k in (name, name.upper(), name.lower()):
        if k in fields and fields[k] is not None:
            return fields[k]
    return ""


def _parse_legacy_agent(agent: str) -> Attribution:
    """Parse a legacy single-string `agent` value into an `Attribution`."""
    raw = (agent or "").strip()
    if not raw:
        return Attribution(human=False, legacy="")
    low = raw.lower()
    if low in _HUMAN_TOKENS or low == "none" or low.startswith("computer search"):
        return Attribution(human=(low in _HUMAN_TOKENS), legacy=raw)

    if "(hee challenger" in low:
        before = raw.split("(", 1)[0].strip()
        h_slug, h_known = canonical("harness", before)
        if h_known and is_non_llm_harness(h_slug):
            return Attribution(human=False, harnesses=(h_slug,), models=("none",), legacy=raw)
        m_slug, _ = canonical("model", before)
        return Attribution(human=False, harnesses=("hee-challenger",), models=(m_slug or before,), legacy=raw)

    harnesses: List[str] = []
    models: List[str] = []
    for part in raw.split("+"):
        tok = _QUALIFIER_RE.sub("", part.strip()).strip()
        if not tok:
            continue
        tlow = tok.lower()
        if tlow in _HUMAN_TOKENS or tlow == "none" or tlow.startswith("computer search"):
            continue
        if "/" in tok:
            h_raw, m_raw = [s.strip() for s in tok.split("/", 1)]
        else:
            pm = _PAREN_MODEL_RE.match(tok)
            if pm:
                h_raw, m_raw = pm.group(1).strip(), pm.group(2).strip()
            else:
                h_raw, m_raw = "", tok

        # Bare known harness (e.g. "OpenAI Dot (AI-assisted)", "OpenAI Codex", "hee-baseline")
        if not h_raw:
            h_cand, h_known = canonical("harness", m_raw)
            if h_known:
                if is_non_llm_harness(h_cand):
                    harnesses.append(h_cand)
                    models.append("none")
                    continue
                if is_model_opaque_harness(h_cand):
                    harnesses.append(h_cand)
                    models.append("undisclosed")
                    continue
                harnesses.append(h_cand)
                models.append("")
                continue
            m_cand, _ = canonical("model", m_raw)
            harnesses.append("")
            models.append(m_cand)
            continue

        h_slug, _ = canonical("harness", h_raw)
        # If the model position actually names an opaque harness (e.g. "chatgpt/openai-dot")
        mh_cand, mh_known = canonical("harness", m_raw)
        if mh_known and is_model_opaque_harness(mh_cand):
            harnesses.append(mh_cand)
            models.append("undisclosed")
            continue
        if mh_known and is_non_llm_harness(mh_cand):
            harnesses.append(mh_cand)
            models.append("none")
            continue

        m_low = m_raw.lower()
        if m_low in RESERVED_MODELS:
            m_slug = m_low
        else:
            m_slug, _ = canonical("model", m_raw)
        harnesses.append(h_slug)
        models.append(m_slug)

    return Attribution(human=False, harnesses=tuple(harnesses), models=tuple(models), legacy=raw)


def _split_csv(raw: str) -> List[str]:
    return [p.strip() for p in raw.split(",")]


def _expand_runs(fields: Mapping[str, Any], where: str) -> Mapping[str, Any]:
    raw = _get_ci(fields, "runs")
    if raw == "":
        return fields
    if any(_get_ci(fields, k) != "" for k in (*IDENTITY_FIELDS, "reasoning_effort", "run_parameters")):
        raise ValueError(f"{where}: put harness, model, reasoning_effort and run_parameters inside runs.")
    try:
        runs = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError as exc:
        raise ValueError(f"{where}: runs must be a JSON array: {exc}") from exc
    if not isinstance(runs, list) or not 1 <= len(runs) <= 3:
        raise ValueError(f"{where}: runs must contain one to three harness/model entries.")
    allowed = {"harness", "model", "reasoning_effort", "run_parameters"}
    for r in runs:
        if not isinstance(r, dict) or set(r) - allowed:
            raise ValueError(f"{where}: invalid run fields. Put additional settings in run_parameters.")
        for k in ("harness", "model"):
            if not isinstance(r.get(k), str) or not r[k].strip() or "," in r[k]:
                raise ValueError(f"{where}: each run needs one {k}.")
        if "reasoning_effort" in r and (not isinstance(r["reasoning_effort"], str) or
                                      not r["reasoning_effort"].strip() or "," in r["reasoning_effort"]):
            raise ValueError(f"{where}: each run's reasoning_effort must be a single setting.")
        if "run_parameters" in r and not isinstance(r["run_parameters"], dict):
            raise ValueError(f"{where}: each run's run_parameters must be an object.")
    expanded = {k: ", ".join(r[k] for r in runs) for k in ("harness", "model")}
    expanded["primary_model"] = _get_ci(fields, "primary_model")
    expanded["reasoning_effort"] = ",".join(r.get("reasoning_effort", "") for r in runs)
    if any("run_parameters" in r for r in runs):
        expanded["run_parameters"] = [r.get("run_parameters", {}) for r in runs]
    return expanded


def _with_run_settings(attr: Attribution, fields: Mapping[str, Any], where: str, required: bool) -> Attribution:
    effort = _check_line_field(_get_ci(fields, "reasoning_effort"), "reasoning_effort", where)
    primary = _check_line_field(_get_ci(fields, "primary_model"), "primary_model", where)
    params = _get_ci(fields, "run_parameters")
    n = len(attr.pairs)
    if not n:
        if effort or primary or params != "":
            raise ValueError(f"{where}: run settings require an AI attribution.")
        return attr

    efforts = _split_csv(effort.lower()) if effort else []
    if efforts and len(efforts) != n:
        raise ValueError(f"{where}: reasoning_effort needs one value per harness/model pair, in the same order.")
    for i, (harness, model) in enumerate(attr.pairs):
        if not efforts or not efforts[i]:
            if required and not is_model_opaque_harness(harness) and not is_non_llm_harness(harness):
                raise ValueError(f"{where}: reasoning_effort is required for {harness}/{model}. "
                                 "Report the selected setting or 'unavailable' if the tool does not expose it.")
        elif not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", efforts[i]) or efforts[i] in {"unknown", "todo", "tbd"}:
            raise ValueError(f"{where}: invalid reasoning_effort {efforts[i]!r}. Use the actual setting or 'unavailable'.")

    if primary:
        primary, _ = canonical("model", primary)
        if primary not in [m for _, m in attr.pairs if is_scored_model(m)]:
            raise ValueError(f"{where}: primary_model must name a disclosed model in this contribution.")

    configs = []
    if params != "":
        try:
            data = json.loads(params) if isinstance(params, str) else params
            configs = [data] if isinstance(data, dict) else data
            if not isinstance(configs, list) or len(configs) != n or not all(isinstance(c, dict) for c in configs):
                raise ValueError("expected one object per harness/model pair")
            # Python literals must round-trip as JSON without losing types or non-finite numbers.
            if json.loads(json.dumps(configs, allow_nan=False)) != configs:
                raise ValueError("expected JSON-compatible keys and values")
            if any(any(k in c for k in (*IDENTITY_FIELDS, *RUN_FIELDS)) for c in configs):
                raise ValueError("put attribution and reasoning_effort in their dedicated fields")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{where}: invalid run_parameters: {exc}") from exc
    return replace(attr, reasoning_efforts=tuple(e or None for e in efforts), primary_model=primary, run_parameters=tuple(configs))


def read_attribution(fields: Mapping[str, Any]) -> Attribution:
    """Read attribution from a dict/header containing `harness`+`model` or legacy `agent`."""
    fields = _expand_runs(fields, "attribution")
    raw_h = _get_ci(fields, "harness")
    raw_m = _get_ci(fields, "model")
    raw_a = _get_ci(fields, "agent")
    h_str = raw_h.strip() if isinstance(raw_h, str) else ""
    m_str = raw_m.strip() if isinstance(raw_m, str) else ""
    a_str = raw_a.strip() if isinstance(raw_a, str) else ""

    if h_str or m_str:
        if a_str:
            raise ValueError(f"cannot mix 'agent' with 'harness'/'model'; {FORMS_HINT}.")
        h_parts = [p for p in _split_csv(h_str) if p] if h_str else []
        m_parts = [p for p in _split_csv(m_str) if p] if m_str else []
        n = max(len(h_parts), len(m_parts))
        hs: List[str] = []
        ms: List[str] = []
        for i in range(n):
            hi = h_parts[i] if i < len(h_parts) else ""
            mi = m_parts[i] if i < len(m_parts) else ""
            h_slug, _ = canonical("harness", hi) if hi else ("", False)
            if mi.lower() in RESERVED_MODELS:
                m_slug = mi.lower()
            else:
                m_slug, _ = canonical("model", mi) if mi else ("", False)
            hs.append(h_slug)
            ms.append(m_slug)
        attr = Attribution(human=False, harnesses=tuple(hs), models=tuple(ms))
        return _with_run_settings(attr, fields, "attribution", required=False)

    return _with_run_settings(_parse_legacy_agent(a_str), fields, "attribution", required=False)


def _check_line_field(val: Any, name: str, where: str) -> str:
    if val == "" or val is None:
        return ""
    if not isinstance(val, str):
        raise ValueError(f"{where}: '{name}' must be a string; {FORMS_HINT}.")
    clean = val.strip()
    if "\n" in clean or "\r" in clean or len(clean) > 120:
        raise ValueError(f"{where}: '{name}' must be a single line of at most 120 characters.")
    return clean


def check_attribution(
    fields: Mapping[str, Any],
    where: str,
    historical: bool = False,
    strict: bool = False,
    legacy_migration: bool = False,
) -> Tuple[Attribution, List[str]]:
    """Validate attribution fields (`agent: human` OR `harness` + `model`). Returns `(Attribution, warnings)`."""
    if historical:
        try:
            return read_attribution(fields), []
        except ValueError:
            raw_a = str(_get_ci(fields, "agent") or "").strip()
            return Attribution(human=False, legacy=raw_a), []

    fields = _expand_runs(fields, where)
    h_str = _check_line_field(_get_ci(fields, "harness"), "harness", where)
    m_str = _check_line_field(_get_ci(fields, "model"), "model", where)
    a_str = _check_line_field(_get_ci(fields, "agent"), "agent", where)

    warnings: List[str] = []

    if (h_str or m_str) and a_str:
        raise ValueError(f"{where}: cannot set both 'agent' and 'harness'/'model'; {FORMS_HINT}.")

    # Form A: pure human (`agent: human`)
    if a_str and not h_str and not m_str:
        low = a_str.lower()
        if low == "human":
            return _with_run_settings(Attribution(human=True, legacy="human"), fields, where, False), warnings
        if "(hee challenger" in low:
            return _with_run_settings(_parse_legacy_agent(a_str), fields, where, strict), warnings
        if low in _BAD_VALUES or "todo" in low:
            raise ValueError(f"{where}: invalid attribution {a_str!r}; {FORMS_HINT}.")
        parts = [p.strip() for p in a_str.split("+") if p.strip()]
        if not parts or len(parts) > 3:
            raise ValueError(f"{where}: attribution may list at most 3 entries; {FORMS_HINT}.")
        if strict:
            raise ValueError(
                f"{where}: legacy 'agent' string {a_str!r} is not accepted for new submissions; {FORMS_HINT}."
            )
        return _parse_legacy_agent(a_str), warnings

    # Form B: separate `harness` and `model`
    if h_str or m_str:
        if not h_str or not m_str:
            raise ValueError(f"{where}: both 'harness' and 'model' are required together; {FORMS_HINT}.")
        for fname, val in (("harness", h_str), ("model", m_str)):
            if "/" in val or "+" in val:
                raise ValueError(
                    f"{where}: '{fname}' must not contain '/' or '+' (use comma-separated slugs); {FORMS_HINT}."
                )
        h_raws = _split_csv(h_str)
        m_raws = _split_csv(m_str)
        if any(not p for p in h_raws) or any(not p for p in m_raws):
            raise ValueError(f"{where}: empty item in comma-separated 'harness'/'model'; {FORMS_HINT}.")
        if len(h_raws) > 3 or len(m_raws) > 3:
            raise ValueError(f"{where}: at most 3 comma-separated entries are allowed in 'harness' and 'model'.")
        if len(h_raws) != len(m_raws):
            raise ValueError(
                f"{where}: 'harness' ({len(h_raws)}) and 'model' ({len(m_raws)}) must have the same number of "
                f"comma-separated entries (paired by position); {FORMS_HINT}."
            )

        hs: List[str] = []
        ms: List[str] = []
        for h_raw, m_raw in zip(h_raws, m_raws):
            h_low = h_raw.lower()
            if h_low in _BAD_VALUES or "todo" in h_low:
                raise ValueError(f"{where}: invalid harness {h_raw!r}; {FORMS_HINT}.")
            h_slug, h_known = canonical("harness", h_raw)
            if not SLUG_RE.fullmatch(h_slug):
                raise ValueError(
                    f"{where}: harness {h_raw!r} must be a lowercase slug matching `^[a-z0-9][a-z0-9._-]{{1,47}}$`; {FORMS_HINT}."
                )
            if strict and not h_known:
                warnings.append(f"{where}: unknown harness `{h_slug}` — consider adding it to `hee/registry.json`.")

            # Check reserved `none` / `undisclosed` BEFORE `_BAD_VALUES` and `families`
            m_low = m_raw.lower()
            if m_low == "none":
                if not is_non_llm_harness(h_slug):
                    raise ValueError(
                        f"{where}: model 'none' is only valid for non-LLM harnesses (`llm: false` in hee/registry.json, "
                        f"such as 'hee-baseline'), not {h_slug!r}; {FORMS_HINT}."
                    )
                hs.append(h_slug)
                ms.append("none")
                continue

            if m_low == "undisclosed":
                if not is_model_opaque_harness(h_slug):
                    raise ValueError(
                        f"{where}: model 'undisclosed' is only valid for model-opaque harnesses (`model_opaque: true` in "
                        f"hee/registry.json, such as 'dot'); {h_slug!r} exposes its concrete model, so name it; {FORMS_HINT}."
                    )
                hs.append(h_slug)
                ms.append("undisclosed")
                continue

            if m_low in _BAD_VALUES or "todo" in m_low:
                raise ValueError(f"{where}: invalid model {m_raw!r}; {FORMS_HINT}.")
            m_slug, m_known = canonical("model", m_raw)
            if is_family_name(m_raw) or is_family_name(m_slug) or len(model_key(m_slug)) < 2:
                raise ValueError(
                    f"{where}: model {m_raw!r} is a family or harness name; specify the concrete model slug; {FORMS_HINT}."
                )
            if not SLUG_RE.fullmatch(m_slug):
                raise ValueError(
                    f"{where}: model {m_raw!r} must be a lowercase slug matching `^[a-z0-9][a-z0-9._-]{{1,47}}$`; {FORMS_HINT}."
                )
            if strict and not legacy_migration and EFFORT_SUFFIX_RE.search(m_slug):
                raise ValueError(
                    f"{where}: model {m_raw!r} embeds a reasoning-effort suffix; "
                    "put the base model in 'model' and the setting in 'reasoning_effort'."
                )
            if strict and not m_known:
                if not any(ch.isdigit() or ch == "-" for ch in m_slug):
                    raise ValueError(
                        f"{where}: unknown model {m_slug!r} must include a version/variant (digit or hyphen) to avoid "
                        f"bare family names; {FORMS_HINT}."
                    )
                warnings.append(f"{where}: unknown model `{m_slug}` — consider adding it to `hee/registry.json`.")

            hs.append(h_slug)
            ms.append(m_slug)

        attr = Attribution(human=False, harnesses=tuple(hs), models=tuple(ms))
        if strict and len(set(attr.pairs)) != len(attr.pairs):
            raise ValueError(f"{where}: list each harness/model pair once. Include repeated attempts in run_parameters.")
        return _with_run_settings(attr, fields, where, required=strict and not legacy_migration), warnings

    # Neither form present
    raise ValueError(f"{where}: missing attribution; {FORMS_HINT}.")


def registry_summary_for_site() -> Dict[str, Any]:
    """Minimal registry metadata embedded into `site.py` for display labels and opaque-model notes."""
    reg = load_registry()
    out_h: Dict[str, Dict[str, Any]] = {}
    for slug, info in reg.get("harnesses", {}).items():
        row: Dict[str, Any] = {}
        if info.get("label"):
            row["label"] = info["label"]
        if info.get("model_opaque"):
            row["model_opaque"] = True
        if info.get("documented_model"):
            row["documented_model"] = info["documented_model"]
        if info.get("llm") is False:
            row["llm"] = False
        if row:
            out_h[slug] = row
    return {"harnesses": out_h}
