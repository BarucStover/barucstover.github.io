import numpy as np
import csv
from pathlib import Path

OUT = Path("experiments/experiment41")
N = 72
SIGMA = 0.7
ALPHA = 0.35
K0 = 1.5
T_END = 8.0
NOISE = 0.05
SEEDS = range(12)

CONDITIONS = {
    "passive": 0.0,
    "reduced": -1.5,
    "increased": 1.0,
}

def order_parameter(theta):
    return abs(np.exp(1j * theta).mean())

def initial_states(seed):
    rng = np.random.default_rng(seed)
    frequencies = rng.normal(0, SIGMA, N)

    # Two different phase configurations with R(0) = 0.6.
    angle = np.arccos(0.6)

    a = np.array([angle] * 36 + [-angle] * 36)

    beta = np.arccos(-0.7066666666666667)
    b = np.array([0.0] * 54 + [beta] * 18)

    rng.shuffle(a)
    rng.shuffle(b)

    b -= np.angle(np.exp(1j * b).mean())

    assert abs(order_parameter(a) - 0.6) < 1e-12
    assert abs(order_parameter(b) - 0.6) < 1e-12

    return a, b, frequencies

def derivative(theta, omega, coupling):
    z = np.exp(1j * theta).mean()

    return (
        omega
        + coupling
        * np.imag(z * np.exp(-1j * (theta + ALPHA)))
    )

def rk4(theta, omega, coupling, dt):
    k1 = derivative(theta, omega, coupling)
    k2 = derivative(theta + dt*k1/2, omega, coupling)
    k3 = derivative(theta + dt*k2/2, omega, coupling)
    k4 = derivative(theta + dt*k3, omega, coupling)

    return theta + dt*(k1 + 2*k2 + 2*k3 + k4)/6

def simulate(theta, omega, amplitude, dt):
    theta = theta.copy()
    steps = round(T_END / dt)
    trajectory = np.empty(steps + 1)

    trajectory[0] = order_parameter(theta)

    for step in range(steps):
        t = step * dt

        coupling = (
            K0 + amplitude
            if 1.0 <= t < 2.5
            else K0
        )

        theta = rk4(theta, omega, coupling, dt)
        trajectory[step + 1] = order_parameter(theta)

    return trajectory

def experiment(seed, dt=0.01):
    a, b, omega = initial_states(seed)
    results = {}

    for condition, amplitude in CONDITIONS.items():
        ra = simulate(a, omega, amplitude, dt)
        rb = simulate(b, omega, amplitude, dt)

        # Independent Gaussian observation-noise assumption.
        # Sample every 0.1 simulation-time units.
        stride = round(0.1 / dt)

        difference = ra[::stride] - rb[::stride]

        d2 = np.sum((difference / NOISE)**2)

        results[condition] = float(d2)

    return results

def main():
    rows = []

    for seed in SEEDS:
        values = experiment(seed)

        rows.append({
            "seed": seed,
            "passive": values["passive"],
            "reduced": values["reduced"],
            "increased": values["increased"],
            "gain_reduced": (
                values["reduced"] - values["passive"]
            ),
            "gain_increased": (
                values["increased"] - values["passive"]
            ),
        })

    output = OUT / "experiment41_results.csv"

    with output.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\nEXPERIMENT 41")
    print("=" * 48)

    for condition in CONDITIONS:
        values = [r[condition] for r in rows]

        print(
            f"{condition:12s} "
            f"median D² = {np.median(values):.6f}"
        )

    print("\nINTERVENTION RESULTS")

    for condition in ["reduced", "increased"]:
        gains = np.array([
            r[f"gain_{condition}"] for r in rows
        ])

        print(
            f"{condition:12s} "
            f"improved={np.sum(gains > 0)}/12 "
            f"median_gain={np.median(gains):+.6f}"
        )

    print("\nNUMERICAL VALIDATION")

    coarse = experiment(0, dt=0.01)
    fine = experiment(0, dt=0.005)

    for condition in CONDITIONS:
        difference = abs(
            coarse[condition] - fine[condition]
        )

        print(
            f"{condition:12s} "
            f"RK4 step-size difference={difference:.3e}"
        )

    print("\nSaved:", output)
    print("Completed.")

if __name__ == "__main__":
    main()
