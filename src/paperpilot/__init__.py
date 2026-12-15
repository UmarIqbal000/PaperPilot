"""PaperPilot: automated daily AI paper to Gradio demo and social post pipeline."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SKILLS_DIR = ROOT_DIR / ".agent" / "skills"
DATA_DIR = ROOT_DIR / "data"
DEMOS_DIR = ROOT_DIR / "demos"
