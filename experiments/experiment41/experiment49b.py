import csv
import numpy as np
from pathlib import Path

from experiment46 import make_states
from experiment49 import simulate, REGIMES, PAIRS, NOISE, SAMPLE_DT

OUT = Path("experiments/experiment41")
SEEDS = [5000, 5001, 5002, 5003]
STEPS = [0.04, 0.02, 0.01]

WINDOWS = [
    (2.5, 10.0),
    (10.0, 20.0),
    (20.0, 40.0),
    (40.0, 60.0),
]

def calculate(seed, sigma, alpha, dt):
    states, omega = make_states(seed)
    omega = omega * (sigma / 0.7)

    trajectories = {}

    for name, theta in states.items():
        for mode in ("passive", "reduced"):
            trajectories[(name, mode)] = simulate(
                theta, omega, alpha,
                mode == "reduced",
                dt=dt
            )

    result = {}

    for a, b in PAIRS:
        passive = (
            trajectories[(a, "passive")]
            - trajectories[(b, "passive")]
        )

        reduced = (
            trajectories[(a, "reduced")]
            - trajectories[(b, "reduced")]
        )

        gain = (
            reduced**2 - passive**2
        ) / NOISE**2

        for start, end in WINDOWS:
            i = round(start / SAMPLE_DT)
            j = round(end / SAMPLE_DT)

            result[(a, b, start, end)] = float(
                gain[i:j].mean()
            )

    return result, trajectories

def main():
    rows = []

    print("EXPERIMENT 49B — CONVERGENCE AUDIT")
    print("=" * 72)

    for sigma, alpha in REGIMES:
        trajectory_errors = []
        gain_errors = []
        sign_changes = 0
        comparisons = 0

        for seed in SEEDS:
            calculations = {
                dt: calculate(seed, sigma, alpha, dt)
                for dt in STEPS
            }

            for coarse_dt, fine_dt in zip(
                STEPS[:-1], STEPS[1:]
            ):
                coarse_gain, coarse_traj = calculations[coarse_dt]
                fine_gain, fine_traj = calculations[fine_dt]

                for key in coarse_traj:
                    error = float(np.max(np.abs(
                        coarse_traj[key] - fine_traj[key]
                    )))

                    trajectory_errors.append(error)

                    rows.append({
                        "sigma": sigma,
                        "alpha": alpha,
                        "seed": seed,
                        "comparison": (
                            f"{coarse_dt}_vs_{fine_dt}"
                        ),
                        "metric": "trajectory_max_abs_error",
                        "case": str(key),
                        "value": error,
                    })

                for key in coarse_gain:
                    error = abs(
                        coarse_gain[key] - fine_gain[key]
                    )

                    gain_errors.append(error)
                    comparisons += 1

                    if (
                        np.sign(coarse_gain[key])
                        != np.sign(fine_gain[key])
                    ):
                        sign_changes += 1

                    rows.append({
                        "sigma": sigma,
                        "alpha": alpha,
                        "seed": seed,
                        "comparison": (
                            f"{coarse_dt}_vs_{fine_dt}"
                        ),
                        "metric": "gain_abs_error",
                        "case": str(key),
                        "value": error,
                    })

        print(f"\nσ={sigma:.2f}, α={alpha:.2f}")
        print(
            "Maximum trajectory disagreement:",
            f"{max(trajectory_errors):.6e}"
        )
        print(
            "Maximum information-gain disagreement:",
            f"{max(gain_errors):.6e}"
        )
        print(
            "Information-gain sign changes:",
            f"{sign_changes}/{comparisons}"
        )

    path = OUT / "experiment49b_convergence.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
