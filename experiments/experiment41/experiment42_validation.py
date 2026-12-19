import numpy as np
import csv
from pathlib import Path

from experiment41 import (
    initial_states,
    rk4,
    order_parameter,
    K0,
    NOISE,
)

OUT = Path("experiments/experiment41")

SEEDS = range(100, 148)
DT = 0.02
T_END = 8.0
SAMPLE_INTERVAL = 0.1

INTERVENTIONS = {
    "passive": (0.0, 1.5),
    "optimized": (-1.5, 1.5),
    "alternative": (-1.0, 3.0),
    "increased": (1.0, 1.5),
}

def simulate(theta, omega, amplitude, duration, dt):
    theta = theta.copy()
    steps = round(T_END / dt)
    stride = round(SAMPLE_INTERVAL / dt)

    observations = [order_parameter(theta)]

    for step in range(steps):
        t = step * dt

        coupling = (
            K0 + amplitude
            if 1.0 <= t < 1.0 + duration
            else K0
        )

        theta = rk4(theta, omega, coupling, dt)

        if (step + 1) % stride == 0:
            observations.append(order_parameter(theta))

    return np.asarray(observations)

def separation(a, b):
    return float(np.sum(((a - b) / NOISE) ** 2))

def evaluate(seed, dt):
    a, b, omega = initial_states(seed)
    values = {}

    for name, (amplitude, duration) in INTERVENTIONS.items():
        ra = simulate(a, omega, amplitude, duration, dt)
        rb = simulate(b, omega, amplitude, duration, dt)
        values[name] = separation(ra, rb)

    return values

def bootstrap_ci(values, seed=41042, repeats=5000):
    rng = np.random.default_rng(seed)
    values = np.asarray(values)

    indices = rng.integers(
        0,
        len(values),
        size=(repeats, len(values))
    )

    means = values[indices].mean(axis=1)

    return np.quantile(means, [0.025, 0.975])

def main():
    rows = []

    for seed in SEEDS:
        values = evaluate(seed, DT)

        row = {"seed": seed, **values}

        for name in INTERVENTIONS:
            if name != "passive":
                row[f"gain_{name}"] = (
                    values[name] - values["passive"]
                )

        rows.append(row)

    path = OUT / "experiment42_holdout.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    print("EXPERIMENT 42 — INDEPENDENT HOLDOUT VALIDATION")
    print("=" * 60)
    print("Holdout populations:", len(rows))
    print("Training seeds excluded:", set(SEEDS).isdisjoint(range(24)))

    for name in ["optimized", "alternative", "increased"]:
        gains = np.asarray([
            row[f"gain_{name}"] for row in rows
        ])

        low, high = bootstrap_ci(gains)

        print(
            f"{name:12s} "
            f"mean_gain={gains.mean():+.6f} "
            f"median_gain={np.median(gains):+.6f} "
            f"improved={np.sum(gains > 0)}/{len(gains)} "
            f"bootstrap95=[{low:+.6f}, {high:+.6f}]"
        )

    print("\nRK4 STEP-SIZE CHECK")

    for seed in [100, 101, 102, 103]:
        coarse = evaluate(seed, 0.02)
        fine = evaluate(seed, 0.01)

        difference = abs(
            coarse["optimized"] - fine["optimized"]
        )

        print(
            f"seed={seed} "
            f"absolute_D2_difference={difference:.3e}"
        )

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
