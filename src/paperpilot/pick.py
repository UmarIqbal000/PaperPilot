"""Picker agent: selects the best unseen paper for a small Gradio demo."""

from __future__ import annotations

import json
import logging
from typing import Any

from . import DATA_DIR
from .llm import ask_json, load_skill

logger = logging.getLogger(__name__)
SEEN_PATH = DATA_DIR / "seen.json"


def load_seen() -> list[str]:
    """Load the list of already-published paper IDs from data/seen.json."""
    if not SEEN_PATH.exists():
        return []
    return json.loads(SEEN_PATH.read_text(encoding="utf-8"))


def mark_seen(paper_id: str) -> None:
    """Append a paper ID to data/seen.json if not already recorded."""
    SEEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    seen = load_seen()
    if paper_id not in seen:
        seen.append(paper_id)
        SEEN_PATH.write_text(json.dumps(seen, indent=2) + "\n", encoding="utf-8")
        logger.info("Marked paper %s as seen", paper_id)


def pick_paper(papers: list[dict[str, Any]]) -> dict[str, Any]:
    """Choose the best unseen paper and return it with reason, demo_idea, and runner_up_id."""
    seen = set(load_seen())
    candidates = [p for p in papers if p["id"] not in seen]
    if not candidates:
        raise RuntimeError("No unseen papers available today.")

    compact = [
        {
            "id": p["id"],
            "title": p["title"],
            "abstract": p["abstract"],
            "upvotes": p["upvotes"],
            "github": p.get("github"),
        }
        for p in candidates
    ]
    prompt = f"Seen IDs (already excluded): {sorted(seen)}\n\nPapers:\n{json.dumps(compact)}"
    choice = ask_json(prompt, system=load_skill("paper-picker"))

    by_id = {p["id"]: p for p in candidates}
    chosen_id = choice.get("id")
    if chosen_id not in by_id:
        logger.warning("LLM returned unknown id %r; falling back to top candidate", chosen_id)
        chosen = dict(candidates[0])
    else:
        chosen = dict(by_id[chosen_id])

    chosen["reason"] = choice.get("reason", "")
    chosen["demo_idea"] = choice.get("demo_idea", "")
    chosen["runner_up_id"] = choice.get("runner_up_id")
    logger.info("Picked paper %s: %s", chosen["id"], chosen["title"])
    return chosen
