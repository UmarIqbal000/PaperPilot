# In-Context Anomaly Detection Demo

A toy Gradio demo illustrating the core idea of **ICAD** from the paper *"Normal Is Relative: Time-Series Anomaly Detection as In-Context Comparison"* ([arxiv.org/abs/2612.20787](https://arxiv.org/abs/2612.20787)).

## What it shows

- A synthetic time series with a selectable anomaly type (spikes, level shift, trend change)
- A reference window slider pair to define what "normal" looks like
- Anomaly probability scores computed by comparing each local segment against the reference distribution

## How to run

```bash
pip install -r requirements.txt
python app.py
```

Then open the URL shown in the terminal.

## Note

This is an **independent toy re-implementation** of the idea in the paper. It is **not** by the paper's authors and does not use the actual ICAD transformer model. The detection logic here is a simplified statistical comparison to illustrate the concept of in-context anomaly detection.
