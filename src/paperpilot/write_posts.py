"""Writer agent: drafts X and LinkedIn posts with X character-limit validation."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from .llm import ask_json, load_skill

logger = logging.getLogger(__name__)
URL_RE = re.compile(r"https?://\S+")


def x_weighted_length(text: str) -> int:
    """Compute X post length counting every URL as 23 characters."""
    urls = URL_RE.findall(text)
    stripped = URL_RE.sub("", text)
    return len(stripped) + 23 * len(urls)


def write_posts(
    explanation: dict[str, Any],
    demo_url: str,
    repo_url: str,
    paper_url: str,
    title: str = "",
) -> dict[str, str]:
    """Generate an X post (<=280 weighted chars) and a LinkedIn post."""
    system = load_skill("post-writer")
    prompt = json.dumps({
        "paper_title": title,
        "explanation": explanation,
        "demo_url": demo_url,
        "repo_url": repo_url,
        "paper_url": paper_url,
    })

    posts = ask_json(prompt, system=system)
    for attempt in range(3):
        x_post = str(posts.get("x_post", "")).strip()
        length = x_weighted_length(x_post)
        if length <= 280 and x_post:
            logger.info("Generated posts (X weighted length: %d/280)", length)
            return {
                "x_post": x_post,
                "linkedin_post": str(posts.get("linkedin_post", "")).strip(),
            }

        logger.warning("X post too long (%d/280); requesting shorter version (retry %d/3)", length, attempt + 1)
        shorten_prompt = json.dumps({
            "instruction": f"The x_post is {length} weighted characters (max 280, URLs count as 23). Shorten x_post and return both fields.",
            "previous": posts,
            "demo_url": demo_url,
            "paper_title": title,
        })
        posts = ask_json(shorten_prompt, system=system)

    raise RuntimeError(f"Failed to produce an X post <= 280 chars (got {x_weighted_length(str(posts.get('x_post', '')))}).")
