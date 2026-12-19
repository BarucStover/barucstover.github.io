import csv
import numpy as np
from pathlib import Path

from experiment41 import initial_states, NOISE
from experiment43 import simulate

OUT = Path("experiments/experiment41")

SIGMAS = np.linspace(0.7, 1.4, 8)
ALPHAS = np.linspace(0.3, 0.9, 7)
SEEDS = range(300, 316)

def separation(a, b):
    return float(np.sum(((a - b) / NOISE)**2))

def evaluate(seed, sigma, alpha):
    a, b, omega = initial_states(seed)
    omega = omega * (sigma / 0.7)

    results = {}

    for name, amplitude in [
        ("passive", 0.0),
        ("reduced", -1.5),
    ]:
        ra = simulate(a, omega, alpha, amplitude, 1.5)
        rb = simulate(b, omega, alpha, amplitude, 1.5)

        results[name] = separation(ra, rb)

    return results["reduced"] - results["passive"]

def main():
    rows = []

    for sigma in SIGMAS:
        for alpha in ALPHAS:
            gains = np.array([
                evaluate(seed, sigma, alpha)
                for seed in SEEDS
            ])

            rows.append({
                "sigma": float(sigma),
                "alpha": float(alpha),
                "mean_gain": float(gains.mean()),
                "median_gain": float(np.median(gains)),
                "improved": int(np.sum(gains > 0)),
                "total": len(gains),
                "positive_fraction": float(np.mean(gains > 0)),
            })

    path = OUT / "experiment44_regime_boundary.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    print("EXPERIMENT 44 — OBSERVABILITY REGIME BOUNDARY")
    print("=" * 62)
    print("Parameter combinations:", len(rows))
    print("Independent populations per combination:", len(SEEDS))

    print("\nMEAN INFORMATION GAIN")
    print("Rows = sigma; columns = alpha")

    print(
        "sigma ",
        " ".join(f"{a:>9.2f}" for a in ALPHAS)
    )

    for sigma in SIGMAS:
        subset = [
            r for r in rows
            if np.isclose(r["sigma"], sigma)
        ]

        print(
            f"{sigma:5.2f} ",
            " ".join(
                f"{r['mean_gain']:+9.1f}"
                for r in subset
            )
        )

    print("\nREGIMES WITH NEGATIVE MEAN INFORMATION GAIN")

    failures = [
        r for r in rows
        if r["mean_gain"] < 0
    ]

    for r in failures:
        print(
            f"sigma={r['sigma']:.2f} "
            f"alpha={r['alpha']:.2f} "
            f"mean={r['mean_gain']:+.4f} "
            f"improved={r['improved']}/{r['total']}"
        )

    print("\nSUMMARY")
    print("Positive mean regimes:", len(rows) - len(failures))
    print("Negative mean regimes:", len(failures))
    print("Saved:", path)

if __name__ == "__main__":
    main()
