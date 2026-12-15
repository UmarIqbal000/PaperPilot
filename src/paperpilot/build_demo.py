"""Builder agent: generates a Gradio demo and tests it in a retry loop."""

from __future__ import annotations

import datetime as dt
import json
import logging
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import DEMOS_DIR
from .llm import ask_json, load_skill

logger = logging.getLogger(__name__)


def slugify(title: str, max_len: int = 40) -> str:
    """Convert a paper title into a short, URL-safe lowercase slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:max_len].strip("-") or "paper-demo"


def _write_demo_files(demo_dir: Path, files: dict[str, Any]) -> None:
    """Write app.py, requirements.txt, and README.md into demo_dir."""
    demo_dir.mkdir(parents=True, exist_ok=True)
    app_code = str(files.get("app.py", "")).strip()
    if not app_code:
        raise ValueError("Missing or empty 'app.py' in builder output")
    reqs = str(files.get("requirements.txt", "")).strip() or "gradio\nnumpy\n"
    readme = str(files.get("README.md", "")).strip() or "# PaperPilot Demo\n\nIndependent toy re-implementation.\n"
    (demo_dir / "app.py").write_text(app_code + "\n", encoding="utf-8")
    (demo_dir / "requirements.txt").write_text(reqs + "\n", encoding="utf-8")
    (demo_dir / "README.md").write_text(readme + "\n", encoding="utf-8")


def _test_demo_import(demo_dir: Path) -> str | None:
    """Run `python -c 'import app'` in demo_dir; return error text or None."""
    try:
        proc = subprocess.run(
            [sys.executable, "-c", "import app"],
            cwd=str(demo_dir),
            capture_output=True,
            text=True,
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        return "Timed out after 60s while running `python -c \"import app\"` (ensure launch() is inside `if __name__ == '__main__':`)."
    if proc.returncode == 0:
        return None
    return (proc.stderr or proc.stdout or f"Exit code {proc.returncode}").strip()


def build_demo(
    paper: dict[str, Any],
    explanation: dict[str, Any],
    demo_idea: str,
) -> Path:
    """Build a Gradio demo for `paper` and verify it imports cleanly (up to 3 retries)."""
    slug = slugify(paper["title"])
    demo_dir = DEMOS_DIR / f"{dt.date.today().isoformat()}-{slug}"
    system = load_skill("demo-builder")

    base_prompt = json.dumps({
        "paper": {"title": paper["title"], "url": paper["url"]},
        "explanation": explanation,
        "demo_idea": demo_idea,
        "note": (
            "Put demo.launch() inside `if __name__ == '__main__':` so importing app.py does not block. "
            "Keep app.py under 80 lines and README.md concise so the JSON output is compact and valid."
        ),
    })

    files: dict[str, Any] = {}
    last_err = ""
    for attempt in range(4):
        try:
            prompt = base_prompt if attempt == 0 else json.dumps({
                "paper": {"title": paper["title"], "url": paper["url"]},
                "previous_files": files,
                "error": last_err,
            })
            files = ask_json(prompt, system=system)
            _write_demo_files(demo_dir, files)
            err = _test_demo_import(demo_dir)
        except Exception as exc:
            err = str(exc)

        if err is None:
            logger.info("Demo built and verified at %s", demo_dir)
            return demo_dir

        last_err = err
        logger.warning("Demo check failed (attempt %d/3): %s", attempt + 1, err)
        if attempt == 3:
            raise RuntimeError(f"Demo build failed after 3 retries: {err}")

    raise RuntimeError("Demo build failed unexpectedly.")
