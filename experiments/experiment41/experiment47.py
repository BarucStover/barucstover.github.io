import csv
import numpy as np
from pathlib import Path

from experiment43 import simulate
from experiment46 import make_states

OUT = Path("experiments/experiment41")
OUT.mkdir(parents=True, exist_ok=True)

SEEDS = range(3000, 3064)
NOISE = 0.05
DT_SAMPLE = 0.1

REGIMES = [
    (0.70, 0.50),
    (0.90, 0.60),
    (1.20, 0.70),
    (1.40, 0.50),
]

PAIRS = [
    ("two_cluster", "three_cluster"),
    ("two_cluster", "sparse_cluster"),
    ("three_cluster", "sparse_cluster"),
]

WINDOWS = {
    "before": (0.0, 1.0),
    "during": (1.0, 2.5),
    "after": (2.5, 8.0),
}

def window_D2(a, b, start, end):
    times = np.arange(len(a)) * DT_SAMPLE

    mask = (times >= start - 1e-9) & (
        times < end - 1e-9
    )

    return float(np.sum(((a[mask] - b[mask]) / NOISE)**2))

def bootstrap_ci(values, rng, repeats=4000):
    values = np.asarray(values)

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
            omega = omega * (sigma / 0.7)

            trajectories = {}

            for name, theta in states.items():
                for intervention, amplitude in [
                    ("passive", 0.0),
                    ("reduced", -1.5),
                ]:
                    trajectories[(name, intervention)] = simulate(
                        theta, omega, alpha, amplitude, 1.5
                    )

            for a, b in PAIRS:
                for window, (start, end) in WINDOWS.items():
                    passive = window_D2(
                        trajectories[(a, "passive")],
                        trajectories[(b, "passive")],
                        start, end
                    )

                    reduced = window_D2(
                        trajectories[(a, "reduced")],
                        trajectories[(b, "reduced")],
                        start, end
                    )

                    rows.append({
                        "seed": seed,
                        "sigma": sigma,
                        "alpha": alpha,
                        "pair": f"{a}_vs_{b}",
                        "window": window,
                        "passive_D2": passive,
                        "reduced_D2": reduced,
                        "gain_D2": reduced - passive,
                    })

    path = OUT / "experiment47_windows.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    rng = np.random.default_rng(47047)

    print("EXPERIMENT 47 — TEMPORAL INFORMATION DECOMPOSITION")
    print("=" * 75)
    print("Populations:", len(SEEDS))
    print("Parameter regimes:", len(REGIMES))
    print("Initial-state pairings:", len(PAIRS))

    for sigma, alpha in REGIMES:
        print(f"\nσ={sigma:.2f}  α={alpha:.2f}")

        for window in WINDOWS:
            # Average across pairings within each seed.
            # Seeds, not pairings, are bootstrap units.
            gains = []

            for seed in SEEDS:
                subset = [
                    r["gain_D2"]
                    for r in rows
                    if r["sigma"] == sigma
                    and r["alpha"] == alpha
                    and r["window"] == window
                    and r["seed"] == seed
                ]

                gains.append(np.mean(subset))

            gains = np.asarray(gains)
            low, high = bootstrap_ci(gains, rng)

            if low > 0:
                classification = "POSITIVE"
            elif high < 0:
                classification = "NEGATIVE"
            else:
                classification = "UNCERTAIN"

            print(
                f"  {window:7s} "
                f"mean={gains.mean():+10.3f} "
                f"median={np.median(gains):+10.3f} "
                f"wins={np.sum(gains > 0):2d}/{len(gains)} "
                f"CI=[{low:+9.3f},{high:+9.3f}] "
                f"{classification}"
            )

    before = [
        abs(r["gain_D2"])
        for r in rows
        if r["window"] == "before"
    ]

    assert max(before) < 1e-9, (
        "Pre-intervention trajectories unexpectedly differ."
    )

    print("\nPRE-INTERVENTION CONSISTENCY: PASS")
    print("Saved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
