import csv
import numpy as np
from pathlib import Path

from experiment41 import initial_states, NOISE
from experiment43 import simulate

OUT = Path("experiments/experiment41")
SEEDS = range(2000, 2032)

REGIMES = [
    (0.70, 0.50),
    (0.90, 0.60),
    (1.20, 0.70),
    (1.40, 0.50),
]

def make_states(seed):
    rng = np.random.default_rng(seed)

    # Independent frequency arrangement.
    omega = rng.normal(0, 0.7, 72)

    angle_a = np.arccos(0.6)
    angle_b = np.arccos(0.2)
    angle_c = np.arccos(-0.6)

    states = {
        "two_cluster": np.array(
            [angle_a] * 36 + [-angle_a] * 36
        ),
        "three_cluster": np.array(
            [0.0] * 36
            + [angle_b] * 18
            + [-angle_b] * 18
        ),
        "sparse_cluster": np.array(
            [0.0] * 54
            + [angle_c] * 9
            + [-angle_c] * 9
        ),
    }

    for name in states:
        rng.shuffle(states[name])

        r = abs(np.mean(np.exp(1j * states[name])))

        assert np.isclose(r, 0.6, atol=1e-12), (
            name, r
        )

    return states, omega

def separation(x, y):
    return float(np.sum(((x - y) / NOISE) ** 2))

def bootstrap_ci(values, rng, repeats=4000):
    values = np.asarray(values)

    indices = rng.integers(
        0, len(values),
        size=(repeats, len(values))
    )

    means = values[indices].mean(axis=1)

    return np.quantile(means, [0.025, 0.975])

def main():
    pairs = [
        ("two_cluster", "three_cluster"),
        ("two_cluster", "sparse_cluster"),
        ("three_cluster", "sparse_cluster"),
    ]

    rows = []

    for sigma, alpha in REGIMES:
        for seed in SEEDS:
            states, omega = make_states(seed)
            omega *= sigma / 0.7

            trajectories = {}

            for name, theta in states.items():
                trajectories[(name, "passive")] = simulate(
                    theta, omega, alpha, 0.0, 1.5
                )

                trajectories[(name, "reduced")] = simulate(
                    theta, omega, alpha, -1.5, 1.5
                )

            for a, b in pairs:
                passive = separation(
                    trajectories[(a, "passive")],
                    trajectories[(b, "passive")]
                )

                reduced = separation(
                    trajectories[(a, "reduced")],
                    trajectories[(b, "reduced")]
                )

                rows.append({
                    "seed": seed,
                    "sigma": sigma,
                    "alpha": alpha,
                    "pair": f"{a}_vs_{b}",
                    "passive_D2": passive,
                    "reduced_D2": reduced,
                    "gain_D2": reduced - passive,
                })

    path = OUT / "experiment46_results.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    rng = np.random.default_rng(46046)

    print("EXPERIMENT 46 — INITIAL-STATE GENERALIZATION")
    print("=" * 70)
    print("Independent seeds:", len(SEEDS))
    print("Initial-state pairings:", len(pairs))
    print("Parameter regimes:", len(REGIMES))

    for sigma, alpha in REGIMES:
        print(f"\nσ={sigma:.2f}, α={alpha:.2f}")

        for a, b in pairs:
            pair = f"{a}_vs_{b}"

            gains = np.array([
                r["gain_D2"]
                for r in rows
                if r["sigma"] == sigma
                and r["alpha"] == alpha
                and r["pair"] == pair
            ])

            lo, hi = bootstrap_ci(gains, rng)

            if lo > 0:
                verdict = "POSITIVE"
            elif hi < 0:
                verdict = "NEGATIVE"
            else:
                verdict = "UNCERTAIN"

            print(
                f"{pair:38s} "
                f"mean={gains.mean():+9.2f} "
                f"wins={np.sum(gains > 0):2d}/{len(gains)} "
                f"CI=[{lo:+8.2f},{hi:+8.2f}] "
                f"{verdict}"
            )

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
