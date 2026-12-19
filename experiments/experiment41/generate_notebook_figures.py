import csv
import sys
from pathlib import Path
from html import escape

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "models" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROOT / "experiments" / "experiment41"))

from experiment43 import simulate
from experiment46 import make_states

COLORS = {
    "blue": "#397eb9",
    "cyan": "#26856f",
    "amber": "#d28a32",
    "red": "#c35a69",
    "grid": "#e4e8ed",
    "text": "#202832",
    "muted": "#536171",
    "background": "#ffffff",
}

def svg_chart(title, xlabel, ylabel, series, filename,
              xlim=None, ylim=None, pulse=False,
              zero=False, logy=False):

    W, H = 1000, 560
    L, R, T, B = 95, 35, 95, 85
    PW, PH = W-L-R, H-T-B

    xs = [float(x) for s in series for x in s["x"]]
    ys = [float(y) for s in series for y in s["y"]]

    xmin, xmax = xlim or (min(xs), max(xs))
    ymin, ymax = ylim or (min(ys), max(ys))

    if logy:
        assert ymin > 0
        fy = lambda y: np.log10(y)
        lo, hi = fy(ymin), fy(ymax)
    else:
        fy = lambda y: y
        lo, hi = ymin, ymax

    def px(x):
        return L + (x-xmin)/(xmax-xmin)*PW

    def py(y):
        return T+PH-(fy(y)-lo)/(hi-lo)*PH

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{escape(title)}">',
        '<rect width="100%" height="100%" '
        f'fill="{COLORS["background"]}"/>',
        f'<text x="{L}" y="45" fill="{COLORS["text"]}" '
        f'font-size="24" font-family="sans-serif">'
        f'{escape(title)}</text>',
    ]

    if pulse:
        x1, x2 = px(1.0), px(2.5)
        parts.append(
            f'<rect x="{x1:.2f}" y="{T}" '
            f'width="{x2-x1:.2f}" height="{PH}" '
            'fill="#e0b777" opacity=".16"/>'
        )
        parts.append(
            f'<text x="{x1+8:.2f}" y="{T+20}" '
            f'fill="{COLORS["amber"]}" font-size="13" '
            'font-family="sans-serif">Pulse [1, 2.5)</text>'
        )

    for i in range(6):
        x = xmin+(xmax-xmin)*i/5
        p = px(x)

        parts.append(
            f'<line x1="{p:.2f}" y1="{T}" '
            f'x2="{p:.2f}" y2="{T+PH}" '
            f'stroke="{COLORS["grid"]}" opacity=".5"/>'
        )
        parts.append(
            f'<text x="{p:.2f}" y="{T+PH+25}" '
            f'fill="{COLORS["muted"]}" font-size="13" '
            f'text-anchor="middle" font-family="sans-serif">'
            f'{x:.1f}</text>'
        )

    for i in range(6):
        v = lo+(hi-lo)*i/5
        y = T+PH-i/5*PH
        value = 10**v if logy else v

        parts.append(
            f'<line x1="{L}" y1="{y:.2f}" '
            f'x2="{L+PW}" y2="{y:.2f}" '
            f'stroke="{COLORS["grid"]}" opacity=".5"/>'
        )
        parts.append(
            f'<text x="{L-12}" y="{y+4:.2f}" '
            f'fill="{COLORS["muted"]}" font-size="13" '
            f'text-anchor="end" font-family="sans-serif">'
            f'{value:.2g}</text>'
        )

    if zero and ymin < 0 < ymax:
        y = py(0)
        parts.append(
            f'<line x1="{L}" y1="{y:.2f}" '
            f'x2="{L+PW}" y2="{y:.2f}" '
            f'stroke="#596575" stroke-dasharray="5 5" '
            'opacity=".6"/>'
        )

    for s in series:
        points = " ".join(
            f"{px(float(x)):.2f},{py(float(y)):.2f}"
            for x, y in zip(s["x"], s["y"])
        )
        parts.append(
            f'<polyline points="{points}" fill="none" '
            f'stroke="{s["color"]}" stroke-width="2.5" '
            'stroke-linejoin="round"/>'
        )

    parts.append(
        f'<text x="{L+PW/2}" y="{H-20}" '
        f'fill="{COLORS["text"]}" font-size="16" '
        'text-anchor="middle" font-family="sans-serif">'
        f'{escape(xlabel)}</text>'
    )

    parts.append(
        f'<text transform="translate(25 {T+PH/2}) rotate(-90)" '
        f'fill="{COLORS["text"]}" font-size="16" '
        'text-anchor="middle" font-family="sans-serif">'
        f'{escape(ylabel)}</text>'
    )

    for i, s in enumerate(series):
        row = i // 2
        col = i % 2
        x = L + col*350
        y = 67 + row*20
        parts.append(
            f'<line x1="{x}" y1="{y}" x2="{x+28}" y2="{y}" '
            f'stroke="{s["color"]}" stroke-width="3"/>'
        )
        parts.append(
            f'<text x="{x+37}" y="{y+4}" '
            f'fill="{COLORS["text"]}" font-size="13" '
            f'font-family="sans-serif">{escape(s["label"])}</text>'
        )

    parts.append(
        f'<rect x="{L}" y="{T}" width="{PW}" height="{PH}" '
        'fill="none" stroke="#89939e" stroke-width="1"/>'
    )

    parts.append("</svg>")

    path = OUT / filename
    path.write_text("\n".join(parts))
    print("Created:", path.relative_to(ROOT))


# FIGURE 1 — Exact trajectories from existing model
states, omega = make_states(4000)
sigma, alpha = 0.70, 0.50

omega = omega*(sigma/0.7)
t = np.arange(81)*0.1

response = []

for name, mode, amplitude, color, label in [
    ("two_cluster", "passive", 0.0, COLORS["blue"],
     "Two-cluster · passive"),
    ("three_cluster", "passive", 0.0, COLORS["cyan"],
     "Three-cluster · passive"),
    ("two_cluster", "reduced", -1.5, COLORS["amber"],
     "Two-cluster · reduced"),
    ("three_cluster", "reduced", -1.5, COLORS["red"],
     "Three-cluster · reduced"),
]:
    values = simulate(
        states[name], omega, alpha, amplitude, 1.5
    )
    assert len(values) == len(t)

    response.append({
        "x": t,
        "y": values,
        "color": color,
        "label": label,
    })

svg_chart(
    "Figure 1 · Synchronization response",
    "Simulation time",
    "Order parameter R(t)",
    response,
    "experiment41_intervention_response.svg",
    xlim=(0, 8),
    ylim=(0, 1),
    pulse=True,
)


# FIGURE 2 — Temporal decomposition from Experiment 47
path = ROOT / "experiments/experiment41/experiment47_windows.csv"

with path.open(newline="") as f:
    data = list(csv.DictReader(f))

windows = ["before", "during", "after"]
midpoints = [0.5, 1.75, 5.25]

temporal = []

for sigma, alpha, color in [
    (0.70, 0.50, COLORS["cyan"]),
    (0.90, 0.60, COLORS["amber"]),
    (1.20, 0.70, COLORS["red"]),
]:
    values = []

    for window in windows:
        subset = [
            float(r["gain_D2"])
            for r in data
            if float(r["sigma"]) == sigma
            and float(r["alpha"]) == alpha
            and r["window"] == window
        ]

        assert len(subset) == 64*3
        values.append(float(np.mean(subset)))

    temporal.append({
        "x": midpoints,
        "y": values,
        "color": color,
        "label": f"σ={sigma:.2f}, α={alpha:.2f}",
    })

all_values = [y for s in temporal for y in s["y"]]

svg_chart(
    "Figure 2 · Information gain by observation window",
    "Observation-window midpoint",
    "Mean gain in D²",
    temporal,
    "experiment47_temporal_gain.svg",
    xlim=(0, 8),
    ylim=(min(-40, min(all_values)*1.15),
          max(all_values)*1.15),
    pulse=True,
    zero=True,
)


# FIGURE 3 — Convergence using Experiment 49C
path = ROOT / "experiments/experiment41/experiment49c_convergence.csv"

with path.open(newline="") as f:
    convergence = list(csv.DictReader(f))

curves = []

for sigma, alpha, color in [
    (0.70, 0.50, COLORS["cyan"]),
    (0.90, 0.60, COLORS["amber"]),
    (1.20, 0.70, COLORS["red"]),
]:
    subset = sorted(
        (
            r for r in convergence
            if float(r["sigma"]) == sigma
            and float(r["alpha"]) == alpha
        ),
        key=lambda r: float(r["coarse_dt"])
    )

    curves.append({
        "x": [float(r["coarse_dt"]) for r in subset],
        "y": [float(r["max_trajectory_error"]) for r in subset],
        "color": color,
        "label": f"σ={sigma:.2f}, α={alpha:.2f}",
    })

svg_chart(
    "Figure 3 · Event-aligned RK4 convergence",
    "Coarser integration timestep",
    "Maximum trajectory difference",
    curves,
    "experiment49c_convergence.svg",
    xlim=(0, 0.045),
    ylim=(1e-10, 1e-3),
    logy=True,
)


# INSERT FIGURES INTO NOTEBOOK
page = ROOT / "models/parameter-inference.html"
html = page.read_text()

anchor = "<h3>Reproducibility</h3>"
section_start = html.index(
    "Experiments 41–49C — Pulse Interventions and Information Persistence"
)
position = html.find(anchor, section_start)

assert position >= 0

figure_block = """
<h3>Experimental figures</h3>

<figure>
  <img src="figures/experiment41_intervention_response.svg"
       alt="Synchronization trajectories under passive and reduced coupling."
       loading="lazy" style="width:100%;height:auto;">
  <figcaption>
    Figure 1. Example population responses at σ=0.70 and α=0.50,
    seed 4000. Shading identifies the coupling intervention.
  </figcaption>
</figure>

<figure>
  <img src="figures/experiment47_temporal_gain.svg"
       alt="Mean information gain before, during, and after the pulse."
       loading="lazy" style="width:100%;height:auto;">
  <figcaption>
    Figure 2. Mean gain in trajectory separation across the
    observation windows of Experiment 47. Each plotted value
    averages 64 populations and three initial-state pairings.
    Window midpoints locate the categories; the connecting
    lines do not imply continuously sampled gain.
  </figcaption>
</figure>

<figure>
  <img src="figures/experiment49c_convergence.svg"
       alt="Maximum RK4 trajectory disagreement across step refinements."
       loading="lazy" style="width:100%;height:auto;">
  <figcaption>
    Figure 3. Numerical consistency improves under integration-step
    refinement with exact event alignment. Differences compare
    successive step sizes rather than exact analytical solutions.
  </figcaption>
</figure>

"""

if "experiment41_intervention_response.svg" not in html:
    html = html[:position] + figure_block + html[position:]
    page.write_text(html)
    print("Notebook updated with three figures.")
else:
    print("Figures already referenced; notebook unchanged.")

print("Completed.")
