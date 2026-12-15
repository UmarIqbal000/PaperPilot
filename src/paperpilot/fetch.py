"""Fetch today's AI papers from Hugging Face Daily Papers."""

from __future__ import annotations

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)
HF_URL = "https://huggingface.co/api/daily_papers"


def fetch_daily_papers(limit: int = 30) -> list[dict[str, Any]]:
    """Fetch up to `limit` papers from Hugging Face Daily Papers."""
    try:
        resp = requests.get(HF_URL, timeout=30)
        resp.raise_for_status()
        raw_items = resp.json()
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch Hugging Face Daily Papers: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError(f"Invalid JSON from Hugging Face Daily Papers: {exc}") from exc

    papers: list[dict[str, Any]] = []
    for item in raw_items[:limit]:
        p = item.get("paper") or {}
        paper_id = p.get("id")
        title = p.get("title")
        if not paper_id or not title:
            continue
        papers.append({
            "id": paper_id,
            "title": title,
            "abstract": p.get("summary", ""),
            "upvotes": p.get("upvotes", 0),
            "github": p.get("githubRepo"),
            "url": f"https://arxiv.org/abs/{paper_id}",
        })
    logger.info("Fetched %d papers from Hugging Face Daily Papers", len(papers))
    return papers
