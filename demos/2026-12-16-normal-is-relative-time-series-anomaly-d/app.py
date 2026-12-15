import gradio as gr
import numpy as np

def detect_anomalies(series, ref_start, ref_end):
    """Toy in-context anomaly detection via distributional comparison."""
    series = np.array(series, dtype=float)
    n = len(series)
    ref_start = max(0, min(int(ref_start), n - 1))
    ref_end = max(ref_start + 1, min(int(ref_end), n))
    ref = series[ref_start:ref_end]
    ref_mean, ref_std = np.mean(ref), max(np.std(ref), 1e-6)
    window = max(5, len(ref) // 3)
    scores = np.zeros(n)
    for i in range(n):
        s, e = max(0, i - window // 2), min(n, i + window // 2)
        seg = series[s:e]
        z = abs(np.mean(seg) - ref_mean) / ref_std
        scores[i] = 1.0 / (1.0 + np.exp(-(z - 2.0)))
    return scores

def make_example(anomaly_type):
    np.random.seed(42)
    t = np.arange(200)
    base = np.sin(2 * np.pi * t / 50) * 2 + np.random.randn(200) * 0.3
    if anomaly_type == "Spikes":
        base[80:85] += 8
        base[150] += 10
    elif anomaly_type == "Level shift":
        base[100:] += 5
    elif anomaly_type == "Trend change":
        base[120:] += np.linspace(0, 6, 80)
    return base.tolist()

def demo(series, ref_start, ref_end, anomaly_type):
    if series is None:
        return None, None
    series = make_example(anomaly_type)
    scores = detect_anomalies(series, ref_start, ref_end)
    return series, scores

with gr.Blocks() as app:
    gr.Markdown("## In-Context Anomaly Detection Demo\n*Toy re-implementation of ICAD (Normal Is Relative). Select a normal reference window; anomalies are scored relative to it.*")
    with gr.Row():
        with gr.Column():
            anomaly_type = gr.Dropdown(["Spikes", "Level shift", "Trend change", "Clean"], value="Spikes", label="Anomaly Type")
            ref_start = gr.Slider(0, 199, value=0, step=1, label="Reference Start")
            ref_end = gr.Slider(0, 199, value=40, step=1, label="Reference End")
            run_btn = gr.Button("Detect Anomalies", variant="primary")
        with gr.Column():
            ts_plot = gr.Plot(label="Time Series")
            score_plot = gr.Plot(label="Anomaly Scores")
    run_btn.click(fn=demo, inputs=[gr.State(None), ref_start, ref_end, anomaly_type], outputs=[ts_plot, score_plot])
    gr.Markdown("**Note:** Independent toy re-implementation of *Normal Is Relative: Time-Series Anomaly Detection as In-Context Comparison* (https://arxiv.org/abs/2612.20787). Not by the paper's authors.")

if __name__ == '__main__':
    demo(make_example("Spikes"), 0, 40, "Spikes")
    app.launch()
