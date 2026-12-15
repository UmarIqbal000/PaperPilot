"""Publish a verified demo to GitHub (via gh CLI) and Hugging Face Spaces."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from pathlib import Path

from huggingface_hub import HfApi

logger = logging.getLogger(__name__)


def check_publish_prereqs() -> None:
    """Verify gh CLI authentication and HF_TOKEN before publishing."""
    if not shutil.which("gh"):
        raise RuntimeError("GitHub CLI ('gh') is not installed or not in PATH.")
    auth = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
    if auth.returncode != 0:
        raise RuntimeError("GitHub CLI is not authenticated. Run `gh auth login` first.")
    if not os.getenv("HF_TOKEN"):
        raise RuntimeError("HF_TOKEN is not set in .env or environment.")


def _ensure_git_repo(demo_dir: Path) -> None:
    """Initialize a git repo in demo_dir and commit all files if needed."""
    if not (demo_dir / ".git").exists():
        subprocess.run(["git", "init", "-b", "main"], cwd=str(demo_dir), check=True, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=str(demo_dir), check=True, capture_output=True)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=str(demo_dir), capture_output=True, text=True)
    if status.stdout.strip():
        subprocess.run(
            ["git", "commit", "-m", "Initial PaperPilot demo"],
            cwd=str(demo_dir),
            check=True,
            capture_output=True,
        )


def publish(demo_dir: Path, slug: str) -> tuple[str, str]:
    """Push demo_dir to a public GitHub repo and a Gradio Hugging Face Space."""
    check_publish_prereqs()
    repo_name = f"paperpilot-{slug}"

    _ensure_git_repo(demo_dir)
    proc = subprocess.run(
        ["gh", "repo", "create", repo_name, "--public", f"--source={demo_dir}", "--push"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh repo create failed: {proc.stderr or proc.stdout}")

    gh_user = os.getenv("GITHUB_USER", "").strip()
    if not gh_user:
        who = subprocess.run(["gh", "api", "user", "-q", ".login"], capture_output=True, text=True, check=True)
        gh_user = who.stdout.strip()
    repo_url = f"https://github.com/{gh_user}/{repo_name}"

    api = HfApi(token=os.environ["HF_TOKEN"])
    hf_user = api.whoami()["name"]
    space_id = f"{hf_user}/{repo_name}"
    api.create_repo(repo_id=space_id, repo_type="space", space_sdk="gradio", exist_ok=True)
    api.upload_folder(folder_path=str(demo_dir), repo_id=space_id, repo_type="space")
    space_url = f"https://huggingface.co/spaces/{space_id}"

    logger.info("Published GitHub repo: %s", repo_url)
    logger.info("Published HF Space: %s", space_url)
    return repo_url, space_url
