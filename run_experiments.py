import argparse
import csv
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from src.baseline import load_bits_scan
from src.data import make_loading_case
from src.modified import load_bits_heap


def measure(loader, gains, budget, gap, bmax):
    """预热一次，再运行七次，返回比特分配和耗时中位数（毫秒）。"""
    bits = loader(gains, budget, gap, bmax)
    durations_ms = []

    for _ in range(7):
        start = perf_counter_ns()
        loader(gains, budget, gap, bmax)
        durations_ms.append((perf_counter_ns() - start) / 1_000_000)

    return bits, median(durations_ms)


def run_case(seed, tones, rho):
    """生成一个信道，对两种信道输入分别比较扫描版和最小堆版。"""
    budget = rho * tones
    gap = 2
    bmax = 8
    rows = []

    g_true, g_hat = make_loading_case(seed, tones)
    for source, gains in (("g_true", g_true), ("g_hat", g_hat)):
        scan, scan_ms = measure(load_bits_scan, gains, budget, gap, bmax)
        heap, heap_ms = measure(load_bits_heap, gains, budget, gap, bmax)
        match = scan == heap
        
        setup_times = []
        allocation_times = []

        for _ in range(7):
            timed_bits, setup_ms, allocation_ms = load_bits_heap(
                gains, budget, gap, bmax, timing=True
            )
            if timed_bits != heap:
                raise RuntimeError("Timed heap allocation differs from heap result.")

            setup_times.append(setup_ms)
            allocation_times.append(allocation_ms)

        for method, bits, runtime_ms in (
            ("scan", scan, scan_ms),
            ("heap", heap, heap_ms),
        ):
            # 根据最终分配独立重算总能量。
            energy = sum(
                (gap / gain) * (2**bit_count - 1)
                for bit_count, gain in zip(bits, gains)
            )

            rows.append({
                "seed": seed,
                "tones": tones,
                "rho": rho,
                "gain_source": source,
                "method": method,
                "total_bits": sum(bits),
                "energy_used": energy,
                "energy_budget": budget,
                "within_budget": bool(energy <= budget + 1e-9),
                "allocations_match": match,
                "runtime_ms": runtime_ms,
                "heap_setup_ms": median(setup_times) if method == "heap" else "",
                "heap_allocation_ms": ( median(allocation_times) if method == "heap" else ""),
            })

    return rows


def main():
    parser = argparse.ArgumentParser(description="Compare scan and heap bit loading.")
    parser.add_argument(
        "--final",
        action="store_true",
        help="Run the full benchmark and low-budget stress test.",
    )
    args = parser.parse_args()

    if args.final:
        rows = []

        # 普通条件：每个规模使用 20 个独立的信道种子。
        for tones, first_seed in ((64, 1000), (256, 2000), (1024, 3000)):
            for seed in range(first_seed, first_seed + 20):
                rows.extend(run_case(seed, tones, rho=1))

        # 压力测试：复用 1024 子载波的信道种子，只降低能量预算。
        for seed in range(3000, 3020):
            rows.extend(run_case(seed, tones=1024, rho=0.001))

        filename = "final.csv"
        expected_rows = 320
    else:
        rows = run_case(seed=0, tones=64, rho=1)
        filename = "smoke.csv"
        expected_rows = 4

    output = Path(__file__).resolve().parent / "results" / filename
    output.parent.mkdir(exist_ok=True)

    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows to {output}")

    if len(rows) != expected_rows:
        raise RuntimeError(f"Expected {expected_rows} rows, got {len(rows)}.")

    failed = [
        row for row in rows
        if not row["within_budget"] or not row["allocations_match"]
    ]
    if failed:
        raise RuntimeError(f"{len(failed)} rows failed. First failure: {failed[0]}")

    print("All allocations match and are within budget.")


if __name__ == "__main__":
    main()