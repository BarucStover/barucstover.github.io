import csv
import numpy as np
from pathlib import Path

from experiment43 import rk4
from experiment46 import make_states

OUT = Path("experiments/experiment41")
OUT.mkdir(parents=True, exist_ok=True)

SEEDS = range(5000, 5024)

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
    (5.0, 10.0),
    (10.0, 20.0),
    (20.0, 30.0),
    (30.0, 40.0),
    (40.0, 50.0),
    (50.0, 60.0),
]

T_END = 60.0
DT = 0.04
SAMPLE_DT = 0.2
K0 = 1.5
NOISE = 0.05

def simulate(theta, omega, alpha, reduced, dt=DT):
    theta = theta.copy()

    steps = round(T_END / dt)
    stride = round(SAMPLE_DT / dt)

    assert np.isclose(steps * dt, T_END)
    assert np.isclose(stride * dt, SAMPLE_DT)

    observations = [
        abs(np.exp(1j * theta).mean())
    ]

    for step in range(steps):
        t = step * dt

        coupling = (
            0.0
            if reduced and 1.0 <= t < 2.5
            else K0
        )

        theta = rk4(
            theta, omega, coupling, alpha, dt
        )

        if (step + 1) % stride == 0:
            observations.append(
                abs(np.exp(1j * theta).mean())
            )

    return np.asarray(observations)

def bootstrap_ci(values, rng, repeats=5000):
    values = np.asarray(values, dtype=float)

    indices = rng.integers(
        0, len(values),
        size=(repeats, len(values))
    )

    means = values[indices].mean(axis=1)

    return np.quantile(means, [0.025, 0.975])

def main():
    rows = []

    for sigma, alpha in REGIMES:
        for seed in SEEDS:
            states, omega = make_states(seed)
            omega *= sigma / 0.7

            trajectories = {}

            for name, theta in states.items():
                for mode in ("passive", "reduced"):
                    trajectories[(name, mode)] = simulate(
                        theta,
                        omega,
                        alpha,
                        mode == "reduced"
                    )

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

                    segment = gain[i:j]

                    rows.append({
                        "seed": seed,
                        "sigma": sigma,
                        "alpha": alpha,
                        "pair": f"{a}_vs_{b}",
                        "start": start,
                        "end": end,
                        "mean_gain_per_sample": float(
                            segment.mean()
                        ),
                        "total_gain": float(
                            segment.sum()
                        ),
                    })

    path = OUT / "experiment49_long_term.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    rng = np.random.default_rng(49049)

    print("EXPERIMENT 49 — LONG-TERM INFORMATION")
    print("=" * 75)
    print("Populations:", len(SEEDS))
    print("End time:", T_END)
    print("Integration step:", DT)
    print("Observation interval:", SAMPLE_DT)

    for sigma, alpha in REGIMES:
        print(f"\nσ={sigma:.2f}, α={alpha:.2f}")

        for start, end in WINDOWS:
            gains = []

            for seed in SEEDS:
                subset = [
                    r["mean_gain_per_sample"]
                    for r in rows
                    if r["sigma"] == sigma
                    and r["alpha"] == alpha
                    and r["seed"] == seed
                    and r["start"] == start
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
                f"  [{start:4.1f},{end:4.1f}) "
                f"mean={gains.mean():+9.4f} "
                f"wins={np.sum(gains > 0):2d}/{len(gains)} "
                f"CI=[{low:+8.4f},{high:+8.4f}] "
                f"{verdict}"
            )

    print("\nNUMERICAL STEP-SIZE CHECK")

    for sigma, alpha in REGIMES:
        states, omega = make_states(5000)
        omega *= sigma / 0.7

        differences = []

        for name in (
            "two_cluster",
            "three_cluster",
            "sparse_cluster"
        ):
            for reduced in (False, True):
                coarse = simulate(
                    states[name], omega, alpha,
                    reduced, dt=0.04
                )

                fine = simulate(
                    states[name], omega, alpha,
                    reduced, dt=0.02
                )

                differences.append(
                    np.max(np.abs(coarse - fine))
                )

        print(
            f"σ={sigma:.2f} α={alpha:.2f} "
            f"max|R(dt=.04)-R(dt=.02)|="
            f"{max(differences):.3e}"
        )

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
