"""CLI entry point for the PaperPilot daily paper-to-demo pipeline."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Any

from .build_demo import build_demo, slugify
from .explain import explain_paper
from .fetch import fetch_daily_papers
from .pick import mark_seen, pick_paper
from .publish import publish
from .write_posts import write_posts

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _print_explanation(paper: dict[str, Any], explanation: dict[str, Any]) -> None:
    """Print the chosen paper and its plain-language explanation."""
    print(f"\n=== Chosen Paper ===\nTitle: {paper['title']}\nURL:   {paper['url']}")
    if paper.get("reason"):
        print(f"Why:   {paper['reason']}")
    print("\n=== Explanation ===")
    for key in ("problem", "idea", "analogy", "why_it_matters", "limits"):
        print(f"{key.replace('_', ' ').title()}: {explanation.get(key, '')}")


def _print_review(
    paper: dict[str, Any],
    explanation: dict[str, Any],
    demo_dir: Path,
    posts: dict[str, str],
) -> None:
    """Print the final human review summary before publishing."""
    _print_explanation(paper, explanation)
    print(f"\n=== Demo Folder ===\n{demo_dir}")
    print(f"\n=== X Post ===\n{posts['x_post']}")
    print(f"\n=== LinkedIn Post ===\n{posts['linkedin_post']}\n")


def _build_with_fallback(
    papers: list[dict[str, Any]],
    chosen: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], Path]:
    """Explain and build the chosen paper, falling back to runner_up_id on failure."""
    explanation = explain_paper(chosen)
    try:
        demo_dir = build_demo(chosen, explanation, chosen.get("demo_idea", ""))
        return chosen, explanation, demo_dir
    except Exception as exc:
        runner_id = chosen.get("runner_up_id")
        runner = next((p for p in papers if p["id"] == runner_id), None)
        if not runner:
            raise
        logger.warning("Primary demo failed (%s); trying runner-up %s", exc, runner_id)
        runner_exp = explain_paper(runner)
        demo_dir = build_demo(runner, runner_exp, f"Interactive demo of {runner['title']}")
        return runner, runner_exp, demo_dir


def main(argv: list[str] | None = None) -> int:
    """Run the PaperPilot pipeline with --dry, --no-publish, or full mode."""
    parser = argparse.ArgumentParser(description="PaperPilot: AI paper to Gradio demo pipeline")
    parser.add_argument("--dry", action="store_true", help="Stop after picking and explaining a paper")
    parser.add_argument("--no-publish", action="store_true", help="Build demo and draft posts without publishing")
    args = parser.parse_args(argv)

    papers = fetch_daily_papers()
    chosen = pick_paper(papers)

    if args.dry:
        explanation = explain_paper(chosen)
        _print_explanation(chosen, explanation)
        return 0

    paper, explanation, demo_dir = _build_with_fallback(papers, chosen)
    posts = write_posts(
        explanation=explanation,
        demo_url="https://huggingface.co/spaces/USER/paperpilot-demo",
        repo_url="https://github.com/USER/paperpilot-demo",
        paper_url=paper["url"],
        title=paper["title"],
    )
    _print_review(paper, explanation, demo_dir, posts)

    if args.no_publish:
        return 0

    answer = input("Publish? (y/n): ").strip().lower()
    if answer != "y":
        logger.info("Publishing cancelled by user; paper not marked as seen.")
        return 0

    repo_url, space_url = publish(demo_dir, slugify(paper["title"]))
    final_posts = write_posts(
        explanation=explanation,
        demo_url=space_url,
        repo_url=repo_url,
        paper_url=paper["url"],
        title=paper["title"],
    )
    print(f"\nPublished Repo:  {repo_url}\nPublished Space: {space_url}")
    print(f"\n=== Final X Post ===\n{final_posts['x_post']}")
    print(f"\n=== Final LinkedIn Post ===\n{final_posts['linkedin_post']}\n")
    mark_seen(paper["id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
