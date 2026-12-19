import csv
import math
import numpy as np
from pathlib import Path

from experiment43 import rk4
from experiment46 import make_states

OUT = Path("experiments/experiment41")
OUT.mkdir(parents=True, exist_ok=True)

SEEDS = range(5000, 5004)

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

STEPS = [0.04, 0.02, 0.01, 0.005]

WINDOWS = [
    (2.5, 10.0),
    (10.0, 20.0),
    (20.0, 40.0),
    (40.0, 60.0),
]

T_END = 60.0
SAMPLE_DT = 0.1
NOISE = 0.05
K0 = 1.5

def simulate(theta, omega, alpha, reduced, dt):
    theta = theta.copy()

    samples = round(T_END / SAMPLE_DT)

    subdivisions = math.ceil(
        SAMPLE_DT / dt - 1e-12
    )

    h = SAMPLE_DT / subdivisions

    observations = np.empty(samples + 1)

    observations[0] = abs(
        np.exp(1j * theta).mean()
    )

    for sample in range(samples):
        t = sample * SAMPLE_DT

        # Pulse boundaries align exactly with sampling times.
        active = reduced and 1.0 <= t < 2.5

        coupling = 0.0 if active else K0

        for _ in range(subdivisions):
            theta = rk4(
                theta, omega, coupling, alpha, h
            )

        observations[sample + 1] = abs(
            np.exp(1j * theta).mean()
        )

    return observations

def evaluate(seed, sigma, alpha, dt):
    states, omega = make_states(seed)
    omega *= sigma / 0.7

    trajectories = {}

    for name, theta in states.items():
        for mode in ("passive", "reduced"):
            trajectories[(name, mode)] = simulate(
                theta, omega, alpha,
                mode == "reduced", dt
            )

    gains = {}

    for a, b in PAIRS:
        passive = (
            trajectories[(a, "passive")]
            - trajectories[(b, "passive")]
        )

        reduced = (
            trajectories[(a, "reduced")]
            - trajectories[(b, "reduced")]
        )

        information = (
            reduced**2 - passive**2
        ) / NOISE**2

        for start, end in WINDOWS:
            i = round(start / SAMPLE_DT)
            j = round(end / SAMPLE_DT)

            gains[(a, b, start, end)] = float(
                information[i:j].mean()
            )

    return trajectories, gains

def main():
    rows = []

    print("EXPERIMENT 49C — EVENT-ALIGNED CONVERGENCE")
    print("=" * 70)

    print("Exact pulse interval: [1.0, 2.5)")
    print("Observation interval:", SAMPLE_DT)
    print("Nominal RK4 steps:", STEPS)

    for sigma, alpha in REGIMES:
        print(f"\nσ={sigma:.2f} α={alpha:.2f}")

        for coarse_dt, fine_dt in zip(
            STEPS[:-1], STEPS[1:]
        ):
            trajectory_errors = []
            gain_errors = []
            sign_changes = 0
            comparisons = 0

            for seed in SEEDS:
                coarse_traj, coarse_gain = evaluate(
                    seed, sigma, alpha, coarse_dt
                )

                fine_traj, fine_gain = evaluate(
                    seed, sigma, alpha, fine_dt
                )

                for key in coarse_traj:
                    error = np.max(np.abs(
                        coarse_traj[key] - fine_traj[key]
                    ))

                    trajectory_errors.append(float(error))

                for key in coarse_gain:
                    error = abs(
                        coarse_gain[key] - fine_gain[key]
                    )

                    gain_errors.append(float(error))

                    comparisons += 1

                    if (
                        np.sign(coarse_gain[key])
                        != np.sign(fine_gain[key])
                    ):
                        sign_changes += 1

            row = {
                "sigma": sigma,
                "alpha": alpha,
                "coarse_dt": coarse_dt,
                "fine_dt": fine_dt,
                "max_trajectory_error": max(
                    trajectory_errors
                ),
                "max_gain_error": max(gain_errors),
                "sign_changes": sign_changes,
                "comparisons": comparisons,
            }

            rows.append(row)

            print(
                f"  {coarse_dt:.3f} → {fine_dt:.3f} "
                f"trajectory_error="
                f"{row['max_trajectory_error']:.3e} "
                f"gain_error="
                f"{row['max_gain_error']:.3e} "
                f"sign_changes="
                f"{sign_changes}/{comparisons}"
            )

    path = OUT / "experiment49c_convergence.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\nCONVERGENCE ASSESSMENT")

    for sigma, alpha in REGIMES:
        subset = [
            r for r in rows
            if r["sigma"] == sigma
            and r["alpha"] == alpha
        ]

        errors = [
            r["max_trajectory_error"]
            for r in subset
        ]

        if errors[-1] < errors[-2] < errors[-3]:
            verdict = "DECREASING ERROR"
        else:
            verdict = "NON-MONOTONIC ERROR"

        print(
            f"σ={sigma:.2f} α={alpha:.2f}: "
            f"{verdict}"
        )

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
