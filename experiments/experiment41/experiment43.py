import numpy as np
import csv
from pathlib import Path

from experiment41 import initial_states, order_parameter

OUT = Path("experiments/experiment41")
OUT.mkdir(parents=True, exist_ok=True)

N = 72
DT = 0.02
T_END = 8.0
NOISE = 0.05
K0 = 1.5

SEEDS = range(200, 224)

REGIMES = [
    (0.35, 0.00),
    (0.70, 0.00),
    (0.70, 0.35),
    (0.70, 0.70),
    (1.20, 0.35),
    (1.20, 0.70),
]

INTERVENTIONS = {
    "passive": (0.0, 1.5),
    "optimized": (-1.5, 1.5),
    "alternative": (-1.0, 3.0),
    "increased": (1.0, 1.5),
}

def derivative(theta, omega, coupling, alpha):
    z = np.mean(np.exp(1j * theta))
    return omega + coupling * np.imag(
        z * np.exp(-1j * (theta + alpha))
    )

def rk4(theta, omega, coupling, alpha, dt):
    k1 = derivative(theta, omega, coupling, alpha)
    k2 = derivative(theta + dt*k1/2, omega, coupling, alpha)
    k3 = derivative(theta + dt*k2/2, omega, coupling, alpha)
    k4 = derivative(theta + dt*k3, omega, coupling, alpha)
    return theta + dt*(k1 + 2*k2 + 2*k3 + k4)/6

def simulate(theta, omega, alpha, amplitude, duration):
    theta = theta.copy()
    observations = [order_parameter(theta)]

    steps = round(T_END / DT)
    stride = round(0.1 / DT)

    for step in range(steps):
        t = step * DT

        coupling = (
            K0 + amplitude
            if 1.0 <= t < 1.0 + duration
            else K0
        )

        theta = rk4(theta, omega, coupling, alpha, DT)

        if (step + 1) % stride == 0:
            observations.append(order_parameter(theta))

    return np.asarray(observations)

def separation(a, b):
    return float(np.sum(((a - b) / NOISE)**2))

def main():
    rows = []

    for sigma, alpha in REGIMES:
        for seed in SEEDS:
            a, b, omega = initial_states(seed)

            # Preserve frequency realizations while varying dispersion.
            omega = omega * (sigma / 0.7)

            values = {}

            for name, (amplitude, duration) in INTERVENTIONS.items():
                ra = simulate(a, omega, alpha, amplitude, duration)
                rb = simulate(b, omega, alpha, amplitude, duration)
                values[name] = separation(ra, rb)

            row = {
                "seed": seed,
                "sigma": sigma,
                "alpha": alpha,
                **values,
            }

            for name in ["optimized", "alternative", "increased"]:
                row[f"gain_{name}"] = (
                    values[name] - values["passive"]
                )

            rows.append(row)

    path = OUT / "experiment43_results.csv"

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print("EXPERIMENT 43 — PARAMETER ROBUSTNESS")
    print("=" * 65)

    print("Populations per regime:", len(SEEDS))
    print("Parameter regimes:", len(REGIMES))

    for sigma, alpha in REGIMES:
        subset = [
            row for row in rows
            if row["sigma"] == sigma and row["alpha"] == alpha
        ]

        print(f"\nσ={sigma:.2f}  α={alpha:.2f}")

        for name in ["optimized", "alternative", "increased"]:
            gains = np.asarray([
                row[f"gain_{name}"] for row in subset
            ])

            print(
                f"  {name:12s} "
                f"mean={gains.mean():+10.4f} "
                f"median={np.median(gains):+10.4f} "
                f"improved={np.sum(gains > 0):2d}/{len(gains)}"
            )

    print("\nOVERALL")
    for name in ["optimized", "alternative", "increased"]:
        gains = np.asarray([
            row[f"gain_{name}"] for row in rows
        ])
        print(
            f"{name:12s} "
            f"improved={np.sum(gains > 0)}/{len(gains)} "
            f"median_gain={np.median(gains):+.6f}"
        )

    print("\nSaved:", path)
    print("Completed.")

if __name__ == "__main__":
    main()
