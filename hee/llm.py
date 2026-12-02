"""Minimal OpenAI-compatible chat client (stdlib only). Set OPENAI_API_KEY (and optionally OPENAI_BASE_URL)."""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, Optional
import urllib.error
import urllib.request


class LLMUnavailable(RuntimeError):
    pass


def available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def chat_json(model: str, system: str, user: str, timeout_s: int = 600, retries: int = 2) -> Dict[str, Any]:
    """Ask for a JSON object and return it parsed."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise LLMUnavailable("OPENAI_API_KEY is not set.")
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = json.dumps({
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }).encode("utf-8")
    last: Optional[Exception] = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            f"{base}/chat/completions", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)
        except (urllib.error.URLError, KeyError, ValueError, TimeoutError) as exc:
            last = exc
            time.sleep(3 * (attempt + 1))
    raise LLMUnavailable(f"LLM call failed: {last}")
