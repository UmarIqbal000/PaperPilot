"""Explainer agent: turns a paper abstract into a plain-language summary."""

from __future__ import annotations

import json
import logging
from typing import Any

from .llm import ask_json, load_skill

logger = logging.getLogger(__name__)


def explain_paper(paper: dict[str, Any]) -> dict[str, Any]:
    """Generate a structured plain-language explanation for the given paper."""
    prompt = json.dumps({
        "title": paper["title"],
        "url": paper["url"],
        "abstract": paper["abstract"],
    })
    explanation = ask_json(prompt, system=load_skill("paper-explainer"))
    logger.info("Generated explanation for paper %s", paper["id"])
    return explanation
