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
OUT.mkdir(parents=True, exist_ok=True)

N_SEEDS = 24
DT = 0.02
T_END = 8.0
PULSE_START = 1.0

AMPLITUDES = [-1.5, -1.0, -0.5, 0.0, 0.5, 1.0]
DURATIONS = [0.5, 1.0, 1.5, 2.5, 3.0]

COST_PENALTY = 2.0
SAMPLE_INTERVAL = 0.1

def simulate(theta, omega, amplitude, duration):
    theta = theta.copy()

    steps = round(T_END / DT)
    stride = round(SAMPLE_INTERVAL / DT)

    observations = [order_parameter(theta)]

    for step in range(steps):
        t = step * DT

        active = (
            PULSE_START <= t <
            PULSE_START + duration
        )

        coupling = K0 + amplitude if active else K0

        theta = rk4(theta, omega, coupling, DT)

        if (step + 1) % stride == 0:
            observations.append(order_parameter(theta))

    return np.asarray(observations)

def separation(a, b):
    return float(np.sum(((a - b) / NOISE) ** 2))

def main():
    rows = []
    population_data = [
        initial_states(seed)
        for seed in range(N_SEEDS)
    ]

    baseline = []

    for a, b, omega in population_data:
        ra = simulate(a, omega, 0.0, 1.0)
        rb = simulate(b, omega, 0.0, 1.0)
        baseline.append(separation(ra, rb))

    baseline = np.asarray(baseline)

    for amplitude in AMPLITUDES:
        for duration in DURATIONS:
            values = []

            for a, b, omega in population_data:
                ra = simulate(a, omega, amplitude, duration)
                rb = simulate(b, omega, amplitude, duration)
                values.append(separation(ra, rb))

            values = np.asarray(values)
            gains = values - baseline

            cost = amplitude**2 * duration
            objective = float(
                np.mean(gains) - COST_PENALTY * cost
            )

            rows.append({
                "amplitude": amplitude,
                "duration": duration,
                "mean_D2": float(np.mean(values)),
                "median_gain": float(np.median(gains)),
                "mean_gain": float(np.mean(gains)),
                "improved_populations": int(np.sum(gains > 0)),
                "population_count": N_SEEDS,
                "intervention_cost": cost,
                "objective": objective,
            })

    path = OUT / "experiment42_results.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    ranked = sorted(
        rows,
        key=lambda x: x["objective"],
        reverse=True
    )

    print("\nEXPERIMENT 42 — INTERVENTION OPTIMIZATION")
    print("=" * 55)
    print("Populations:", N_SEEDS)
    print("Configurations:", len(rows))
    print("Median baseline D²:", round(np.median(baseline), 6))

    print("\nTOP 5 INTERVENTIONS")

    for row in ranked[:5]:
        print(
            f"A={row['amplitude']:+.2f} "
            f"duration={row['duration']:.2f} "
            f"mean_gain={row['mean_gain']:+.4f} "
            f"improved={row['improved_populations']}/{N_SEEDS} "
            f"objective={row['objective']:+.4f}"
        )

    print("\nBEST INTERVENTION")
    print(ranked[0])

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
