import heapq
from time import perf_counter_ns

def load_bits_heap(g, budget, gap, bmax, *, timing=False):
    """用最小堆分配比特，可选返回初始化和分配耗时（毫秒）。"""
    if timing:
        start = perf_counter_ns()  # 创建 bits 和堆之前开始计时

    bits = [0] * len(g)
    if bmax == 0:
        if timing:
            setup_ms = (perf_counter_ns() - start) / 1_000_000
            return bits, setup_ms, 0.0
        return bits

    remaining = budget
    heap = [(gap / gain, i) for i, gain in enumerate(g)]
    heapq.heapify(heap)

    if timing:
        setup_end = perf_counter_ns()  # 初始化结束，分配即将开始

    while heap:
        cost, i = heap[0]
        if cost > remaining:
            break

        heapq.heappop(heap)
        remaining -= cost
        bits[i] += 1

        if bits[i] < bmax:
            heapq.heappush(heap, (2 * cost, i))

    if timing:
        allocation_end = perf_counter_ns()  # 整个循环结束后再计时
        setup_ms = (setup_end - start) / 1_000_000
        allocation_ms = (allocation_end - setup_end) / 1_000_000
        return bits, setup_ms, allocation_ms

    return bits


if __name__ == "__main__":
    from baseline import load_bits_scan

    cases = [
        ([1, 1], 0, 1, 2),   # 零预算
        ([1, 1], 3, 1, 2),   # 剩余预算买不起下一比特
        ([1, 1], 4, 1, 2),   # 刚好买得起第三比特，平局时选下标 0
        ([1, 1], 6, 1, 2),   # 所有子载波达到上限
        ([1, 1], 10, 1, 0),  # 每个子载波的上限为零
        ([1, 2, 4], 2, 1, 2),  # 不同信道增益
    ]

    for g, budget, gap, bmax in cases:
        expected = load_bits_scan(g, budget, gap, bmax)
        actual = load_bits_heap(g, budget, gap, bmax)
        assert actual == expected, (
            f"g={g}, budget={budget}, gap={gap}, bmax={bmax}: "
            f"heap={actual}, scan={expected}"
        )

    print("Heap and scan allocations match.")