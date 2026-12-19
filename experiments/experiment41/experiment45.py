import csv
import numpy as np
from pathlib import Path

from experiment41 import initial_states, NOISE
from experiment43 import simulate

OUT = Path("experiments/experiment41")

SEEDS = range(1000, 1064)
BOOTSTRAPS = 10000

REGIMES = [
    (0.70, 0.50),
    (0.70, 0.80),
    (0.80, 0.60),
    (0.90, 0.60),
    (1.00, 0.50),
    (1.20, 0.50),
    (1.20, 0.70),
    (1.40, 0.50),
]

def separation(a, b):
    return float(np.sum(((a - b) / NOISE) ** 2))

def evaluate(seed, sigma, alpha):
    a, b, omega = initial_states(seed)
    omega = omega * (sigma / 0.7)

    values = {}

    for name, amplitude in [
        ("passive", 0.0),
        ("reduced", -1.5),
    ]:
        ra = simulate(a, omega, alpha, amplitude, 1.5)
        rb = simulate(b, omega, alpha, amplitude, 1.5)
        values[name] = separation(ra, rb)

    return values["reduced"] - values["passive"]

def bootstrap_ci(values, rng):
    values = np.asarray(values, dtype=float)

    indices = rng.integers(
        0,
        len(values),
        size=(BOOTSTRAPS, len(values))
    )

    estimates = values[indices].mean(axis=1)

    return np.quantile(estimates, [0.025, 0.975])

def main():
    rng = np.random.default_rng(45045)

    rows = []
    summary = []

    for sigma, alpha in REGIMES:
        gains = []

        for seed in SEEDS:
            gain = evaluate(seed, sigma, alpha)

            gains.append(gain)

            rows.append({
                "seed": seed,
                "sigma": sigma,
                "alpha": alpha,
                "gain_D2": gain,
            })

        gains = np.asarray(gains)

        low, high = bootstrap_ci(gains, rng)

        if low > 0:
            classification = "POSITIVE"
        elif high < 0:
            classification = "NEGATIVE"
        else:
            classification = "UNCERTAIN"

        summary.append({
            "sigma": sigma,
            "alpha": alpha,
            "mean_gain": float(gains.mean()),
            "median_gain": float(np.median(gains)),
            "ci_low": float(low),
            "ci_high": float(high),
            "improved": int(np.sum(gains > 0)),
            "total": len(gains),
            "classification": classification,
        })

    for filename, data in [
        ("experiment45_results.csv", rows),
        ("experiment45_summary.csv", summary),
    ]:
        path = OUT / filename

        with path.open("w", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=list(data[0])
            )
            writer.writeheader()
            writer.writerows(data)

    print("EXPERIMENT 45 — BOUNDARY REPRODUCIBILITY")
    print("=" * 76)
    print("Independent holdout seeds:", len(SEEDS))
    print("Tested regimes:", len(REGIMES))
    print("Bootstrap resamples:", BOOTSTRAPS)

    print("\nPARAMETER REGIME VALIDATION")
    print("-" * 76)

    for row in summary:
        print(
            f"σ={row['sigma']:.2f} "
            f"α={row['alpha']:.2f} "
            f"mean={row['mean_gain']:+9.3f} "
            f"95%CI=[{row['ci_low']:+9.3f}, "
            f"{row['ci_high']:+9.3f}] "
            f"{row['classification']}"
        )

    print("\nCLASSIFICATION COUNTS")

    for label in ["POSITIVE", "NEGATIVE", "UNCERTAIN"]:
        count = sum(
            row["classification"] == label
            for row in summary
        )
        print(f"{label}: {count}")

    print("\nSaved results and summary.")
    print("Completed.")

if __name__ == "__main__":
    main()
