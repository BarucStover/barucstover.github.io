import csv
import numpy as np
from pathlib import Path

from experiment43 import rk4
from experiment46 import make_states

OUT = Path("experiments/experiment41")
OUT.mkdir(parents=True, exist_ok=True)

SEEDS = range(4000, 4032)

REGIMES = [
    (0.70, 0.50),
    (0.90, 0.60),
    (1.20, 0.70),
]

PAIRS = [
    ("two_cluster", "three_cluster"),
    ("two_cluster", "sparse_cluster"),
    ("three_cluster", "sparse_cluster"),
]

WINDOWS = [
    (2.5, 5.0),
    (5.0, 8.0),
    (8.0, 12.0),
    (12.0, 16.0),
    (16.0, 20.0),
]

DT = 0.02
SAMPLE_DT = 0.1
T_END = 20.0

K0 = 1.5
PULSE_START = 1.0
PULSE_END = 2.5
AMPLITUDE = -1.5
NOISE = 0.05

def order_parameter(theta):
    return abs(np.exp(1j * theta).mean())

def simulate(theta, omega, alpha, intervention):
    theta = theta.copy()

    steps = round(T_END / DT)
    stride = round(SAMPLE_DT / DT)

    observations = [order_parameter(theta)]

    for step in range(steps):
        t = step * DT

        active = (
            intervention
            and PULSE_START <= t < PULSE_END
        )

        coupling = K0 + AMPLITUDE if active else K0

        theta = rk4(
            theta, omega, coupling, alpha, DT
        )

        if (step + 1) % stride == 0:
            observations.append(order_parameter(theta))

    return np.asarray(observations)

def bootstrap_ci(values, rng, repetitions=4000):
    values = np.asarray(values)

    indices = rng.integers(
        0,
        len(values),
        size=(repetitions, len(values))
    )

    estimates = values[indices].mean(axis=1)

    return np.quantile(estimates, [0.025, 0.975])

def main():
    rng = np.random.default_rng(48048)
    rows = []

    for sigma, alpha in REGIMES:
        for seed in SEEDS:
            states, omega = make_states(seed)

            omega = omega * (sigma / 0.7)

            trajectories = {}

            for name, theta in states.items():
                for mode in ["passive", "reduced"]:
                    trajectories[(name, mode)] = simulate(
                        theta,
                        omega,
                        alpha,
                        mode == "reduced"
                    )

            for a, b in PAIRS:
                passive_diff = (
                    trajectories[(a, "passive")]
                    - trajectories[(b, "passive")]
                )

                reduced_diff = (
                    trajectories[(a, "reduced")]
                    - trajectories[(b, "reduced")]
                )

                gain_per_sample = (
                    reduced_diff**2 - passive_diff**2
                ) / NOISE**2

                for start, end in WINDOWS:
                    first = round(start / SAMPLE_DT)
                    last = round(end / SAMPLE_DT)

                    segment = gain_per_sample[first:last]

                    rows.append({
                        "seed": seed,
                        "sigma": sigma,
                        "alpha": alpha,
                        "pair": f"{a}_vs_{b}",
                        "window_start": start,
                        "window_end": end,
                        "mean_gain_per_observation": float(
                            segment.mean()
                        ),
                        "total_gain_D2": float(
                            segment.sum()
                        ),
                    })

    path = OUT / "experiment48_persistence.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    print("EXPERIMENT 48 — INFORMATION PERSISTENCE")
    print("=" * 75)
    print("Independent populations:", len(SEEDS))
    print("Observation endpoint:", T_END)
    print("Pulse interval:", PULSE_START, "to", PULSE_END)

    for sigma, alpha in REGIMES:
        print(f"\nσ={sigma:.2f}, α={alpha:.2f}")

        for start, end in WINDOWS:
            # Average across the three pairings within each seed.
            # Bootstrap independent seeds, not correlated pairs.
            gains = []

            for seed in SEEDS:
                subset = [
                    row["mean_gain_per_observation"]
                    for row in rows
                    if row["sigma"] == sigma
                    and row["alpha"] == alpha
                    and row["seed"] == seed
                    and row["window_start"] == start
                ]

                assert len(subset) == len(PAIRS)
                gains.append(np.mean(subset))

            gains = np.asarray(gains)
            low, high = bootstrap_ci(gains, rng)

            if low > 0:
                verdict = "POSITIVE"
            elif high < 0:
                verdict = "NEGATIVE"
            else:
                verdict = "UNCERTAIN"

            print(
                f"  t=[{start:4.1f},{end:4.1f}) "
                f"mean/sample={gains.mean():+9.3f} "
                f"wins={np.sum(gains > 0):2d}/{len(gains)} "
                f"CI=[{low:+8.3f},{high:+8.3f}] "
                f"{verdict}"
            )

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
