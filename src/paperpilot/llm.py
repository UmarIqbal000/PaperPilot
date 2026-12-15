"""Shared LLM client supporting NVIDIA NIM and Google Gemini with retries."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Any

from dotenv import load_dotenv

from . import SKILLS_DIR

load_dotenv()
logger = logging.getLogger(__name__)

DEFAULT_NVIDIA_URL = "https://integrate.api.nvidia.com/v1"
DEFAULT_NVIDIA_MODEL = "qwen/qwen4-35b-a3b"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


def load_skill(name: str) -> str:
    """Load a SKILL.md file from .agent/skills/<name>/SKILL.md at runtime."""
    path = SKILLS_DIR / name / "SKILL.md"
    if not path.exists():
        raise FileNotFoundError(f"Skill file not found: {path}")
    return path.read_text(encoding="utf-8")


def _detect_provider() -> str:
    """Determine which LLM provider to use from environment variables."""
    explicit = os.getenv("LLM_PROVIDER", "").strip().lower()
    if explicit in {"nvidia", "gemini"}:
        return explicit
    if os.getenv("NVIDIA_API_KEY"):
        return "nvidia"
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    raise RuntimeError("Set NVIDIA_API_KEY or GEMINI_API_KEY in your .env file.")


def _call_nvidia(prompt: str, system: str, json_mode: bool) -> str:
    """Call an NVIDIA NIM chat completions model via the OpenAI SDK."""
    from openai import OpenAI

    api_key = os.environ["NVIDIA_API_KEY"]
    base_url = os.getenv("NVIDIA_BASE_URL", DEFAULT_NVIDIA_URL)
    model = os.getenv("NVIDIA_MODEL", DEFAULT_NVIDIA_MODEL)
    client = OpenAI(base_url=base_url, api_key=api_key, timeout=60.0)

    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    if json_mode:
        prompt = f"{prompt}\n\nReturn ONLY a single valid JSON object (no markdown, no extra text)."
    messages.append({"role": "user", "content": prompt})

    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.4,
        "max_tokens": 4096,
    }
    if "qwen" in model.lower():
        kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
    resp = client.chat.completions.create(**kwargs)
    return (resp.choices[0].message.content or "").strip()


def _call_gemini(prompt: str, system: str, json_mode: bool) -> str:
    """Call Google Gemini via the google-genai SDK."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    cfg_kwargs: dict[str, Any] = {"system_instruction": system or None}
    if json_mode:
        cfg_kwargs["response_mime_type"] = "application/json"
    cfg = types.GenerateContentConfig(**cfg_kwargs)
    resp = client.models.generate_content(model=model, contents=prompt, config=cfg)
    return (resp.text or "").strip()


def _call_with_backoff(prompt: str, system: str, json_mode: bool) -> str:
    """Invoke the active LLM provider with exponential backoff (max 3 tries)."""
    provider = _detect_provider()
    caller = _call_nvidia if provider == "nvidia" else _call_gemini
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            return caller(prompt, system, json_mode)
        except Exception as exc:
            last_err = exc
            msg = str(exc).lower()
            retryable = any(k in msg for k in ("429", "rate", "quota", "timeout", "503"))
            if not retryable or attempt == 2:
                raise
            delay = 2 ** attempt
            logger.warning("LLM call failed (%s); retrying in %ss...", exc, delay)
            time.sleep(delay)
    raise RuntimeError(f"LLM call failed after retries: {last_err}")


def _extract_json(raw: str) -> dict[str, Any]:
    """Parse JSON from raw model output, stripping think tags and markdown fences."""
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", raw).strip()
    fence = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        data = json.loads(cleaned[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object, got {type(data).__name__}")
    return data


def ask(prompt: str, system: str = "") -> str:
    """Send a prompt to the configured LLM and return plain text."""
    return _call_with_backoff(prompt, system, json_mode=False)


def ask_json(prompt: str, system: str = "") -> dict[str, Any]:
    """Send a prompt expecting a JSON object; retry once if parsing fails."""
    raw = _call_with_backoff(prompt, system, json_mode=True)
    try:
        return _extract_json(raw)
    except Exception as exc:
        logger.warning("JSON parse failed (%s); retrying once...", exc)
        retry_prompt = (
            f"{prompt}\n\nIMPORTANT: Return ONLY a single valid JSON object. "
            f"Previous output was invalid JSON: {exc}"
        )
        raw_retry = _call_with_backoff(retry_prompt, system, json_mode=True)
        return _extract_json(raw_retry)
