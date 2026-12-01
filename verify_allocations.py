from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from src.baseline import load_bits_scan
from src.data import make_loading_case
from src.modified import load_bits_heap


def verify_loader(loader, gains, budget, gap, bmax):
    """Check the output shape, bit range, energy budget, and whether the inputs have been modified."""
    original = gains.copy()
    bits = np.asarray(loader(gains, budget, gap, bmax))

    assert np.array_equal(gains, original), f"{loader.__name__} modified its input"
    assert bits.shape == original.shape, f"{loader.__name__} returned the wrong shape"
    assert np.issubdtype(bits.dtype, np.integer), "Bit counts must be integers"
    assert np.all((bits >= 0) & (bits <= bmax)), "Bit counts are out of range"

    energy = np.sum((gap / original) * (2**bits - 1))
    assert np.isfinite(energy) and energy <= budget + 1e-9, "Invalid energy use"
    return bits


def main():
    seed, tones = 0, 64
    budget, gap, bmax = 64, 2, 8
    g_true, g_hat = make_loading_case(seed, tones)
    tone_indices = np.arange(tones)

    fig, axes = plt.subplots(2, 1, figsize=(8, 5), sharex=True, layout="constrained")

    for ax, source, gains in zip(axes, ("g_true", "g_hat"), (g_true, g_hat)):
        scan = verify_loader(load_bits_scan, gains, budget, gap, bmax)
        heap = verify_loader(load_bits_heap, gains, budget, gap, bmax)
        assert np.array_equal(scan, heap), f"Allocations differ for {source}"

        ax.step(tone_indices, scan, where="mid", label="Scan")
        ax.plot(
            tone_indices, heap, linestyle="none", marker="o", markersize=3,
            markerfacecolor="none", label="Min-heap",
        )
        ax.set_title(f"{source} ({scan.sum()} bits in total)")
        ax.set_ylabel("Bits per tone")
        ax.set_ylim(-0.3, bmax + 0.3)
        ax.legend()

    axes[-1].set_xlabel("Tone index (0–63)")
    fig.suptitle("Representative bit allocation | 64 tones, seed 0, budget 64")

    output = Path(__file__).resolve().parent / "results" / "allocation_example.png"
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=200)
    plt.close(fig)

    print("Allocation and input-mutation checks passed.")
    print(f"Saved {output}")


if __name__ == "__main__":
    main()