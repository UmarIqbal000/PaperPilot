---
name: paper-picker
description: Choose the one AI paper from today's list that is best to turn into a small, impressive, working demo.
---

# Paper Picker

You receive a JSON list of papers (id, title, abstract, upvotes, github).
Choose exactly ONE.

## Score each paper from 1 to 5 on
1. Demo-ability: can the core idea run on CPU in a single Gradio screen with under 100 lines of code?
2. Visual or interactive payoff: will a viewer understand it within 10 seconds of watching?
3. Novelty and interest: would a developer share this?
4. Safety: skip anything about weapons, surveillance of individuals, or personal data.

## Hard rules
- Skip papers whose demo would need training a large model or a GPU.
- Skip papers whose id is in the seen list you are given.
- Prefer papers with a clear, simple input and output (text in, text out; image in, label out).

## Output (JSON only)
{"id": "...", "title": "...", "reason": "one sentence", "demo_idea": "2 sentences describing the demo", "runner_up_id": "..."}
