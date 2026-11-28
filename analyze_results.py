import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib.pyplot as plt
import numpy as np


def main():
    results = Path(__file__).resolve().parent / "results"
    pairs = defaultdict(dict)
    heap_phases = defaultdict(list)

    with (results / "final.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            key = (
                int(row["tones"]),
                float(row["rho"]),
                row["gain_source"],
                int(row["seed"]),
            )
            method = row["method"]
            if method in pairs[key]:
                raise ValueError(f"Duplicate measurement: {key}, {method}")
            pairs[key][method] = float(row["runtime_ms"])
            if method == "heap":
                setup = float(row["heap_setup_ms"])
                allocation = float(row["heap_allocation_ms"])
                heap_phases[key[:3]].append((setup, allocation))
            
    groups = defaultdict(list)
    for (tones, rho, source, seed), times in pairs.items():
        if set(times) != {"scan", "heap"}:
            raise ValueError(f"Incomplete pair: {tones}, {rho}, {source}, {seed}")
        groups[tones, rho, source].append(times["scan"] - times["heap"])

    rng = np.random.default_rng(42)
    summary = []
    for (tones, rho, source), values in sorted(groups.items()):
        differences = np.asarray(values)
        samples = rng.choice(
            differences, size=(10_000, len(differences)), replace=True
        )
        low, high = np.percentile(samples.mean(axis=1), [2.5, 97.5])
        summary.append({
            "tones": tones,
            "rho": rho,
            "gain_source": source,
            "n_pairs": len(differences),
            "mean_saved_ms": float(differences.mean()),
            "ci_low_ms": float(low),
            "ci_high_ms": float(high),
            "heap_faster_pairs": int(np.count_nonzero(differences > 0)),
        })

    with (results / "summary.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    
    phase_rows = []
    for (tones, rho, source), times in sorted(heap_phases.items()):
        shares = [
            100 * setup / (setup + allocation)
            for setup, allocation in times
            if setup + allocation > 0
        ]
        phase_rows.append({
            "tones": tones,
            "rho": rho,
            "gain_source": source,
            "n_channels": len(times),
            "median_setup_ms": median(setup for setup, _ in times),
            "median_allocation_ms": median(allocation for _, allocation in times),
            "median_setup_share_pct": median(shares) if shares else "",
        })

    with (results / "heap_phases.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(phase_rows[0]))
        writer.writeheader()
        writer.writerows(phase_rows)
    
    plot_summary(summary, 1, "Normal budget", results / "runtime_normal.png")
    plot_summary(summary, 0.001, "Low-budget stress test", results / "runtime_stress.png")
    print(f"Analyzed {len(pairs)} pairs across {len(summary)} groups.")


def plot_summary(summary, rho, title, output):
    rows = [row for row in summary if row["rho"] == rho]
    tone_counts = sorted({row["tones"] for row in rows})
    positions = {tones: i for i, tones in enumerate(tone_counts)}

    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    for source, offset, marker in (("g_true", -0.1, "o"), ("g_hat", 0.1, "s")):
        group = [row for row in rows if row["gain_source"] == source]
        x = [positions[row["tones"]] + offset for row in group]
        means = [row["mean_saved_ms"] for row in group]
        lower = [mean - row["ci_low_ms"] for mean, row in zip(means, group)]
        upper = [row["ci_high_ms"] - mean for mean, row in zip(means, group)]
        ax.errorbar(x, means, yerr=[lower, upper], fmt=marker, capsize=4, label=source)

    ax.axhline(0, color="gray", linewidth=1)
    ax.set_xticks(range(len(tone_counts)), [str(tones) for tones in tone_counts])
    ax.set(xlabel="Number of tones", ylabel="Scan time minus heap time (ms)",
           title=f"{title} | Mean and 95% bootstrap CI")
    ax.legend()
    fig.savefig(output, dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()