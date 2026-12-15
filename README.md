# PaperPilot

An automated 4-agent Python pipeline that turns a new AI paper from Hugging Face Daily Papers into a working Gradio demo, a GitHub repository, a Hugging Face Space, and ready-to-post X and LinkedIn drafts — with a mandatory human review gate before publishing.

## How It Works

```text
HF Daily Papers ──▶ Picker Agent ──▶ Explainer Agent ──▶ Builder Agent (test & retry x3)
                                                               │
                                                               ▼
Human Review Gate (y/n) ◀── Post Writer Agent (X + LinkedIn) ◀─┘
       │
       ▼ (on y)
GitHub Repo (gh) + Hugging Face Space + Update data/seen.json
```

1. **Fetch (`fetch.py`)**: Pulls today's papers from `https://huggingface.co/api/daily_papers`.
2. **Pick (`pick.py`)**: Uses `.agent/skills/paper-picker/SKILL.md` to score unseen papers for CPU demo-ability, visual payoff, and safety.
3. **Explain (`explain.py`)**: Uses `.agent/skills/paper-explainer/SKILL.md` to produce a plain-language summary (problem, core idea, analogy, why it matters, honest limits).
4. **Build & Test (`build_demo.py`)**: Uses `.agent/skills/demo-builder/SKILL.md` to generate `app.py`, `requirements.txt`, and `README.md` in `demos/<YYYY-MM-DD>-<slug>/`, then runs `python -c "import app"` (60s timeout) with up to 3 self-healing retries.
5. **Write Posts (`write_posts.py`)**: Uses `.agent/skills/post-writer/SKILL.md` to draft an X post (<= 280 weighted chars) and a LinkedIn post.
6. **Review Gate & Publish (`main.py`, `publish.py`)**: Prints everything for human review and only pushes to GitHub + Hugging Face Spaces after you type `y`.

## Setup

1. **Create and activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Configure `.env`** (copy from `.env.example`):
   - Set `NVIDIA_API_KEY` (for NVIDIA NIM) or `GEMINI_API_KEY` (for Google Gemini).
   - For publishing (`Stage 5`), set `HF_TOKEN` and authenticate GitHub CLI (`gh auth login`).

## Usage

- **Dry run** (fetch, pick, and explain only):
  ```powershell
  python -m src.paperpilot.main --dry
  ```
- **Build & draft without publishing**:
  ```powershell
  python -m src.paperpilot.main --no-publish
  ```
- **Full interactive run** (prompts `Publish? (y/n)`):
  ```powershell
  python -m src.paperpilot.main
  ```

## Attribution & Honesty Rules

- Every generated demo is labeled as an **independent toy re-implementation**, links to the original arXiv paper, and never implies authorship.
- Nothing is published or posted without explicit human approval at the review gate.
