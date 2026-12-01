import heapq
from time import perf_counter_ns

def load_bits_heap(g, budget, gap, bmax, *, timing=False):
    """Allocate bits using a min-heap and optionally return the initialization and allocation times in milliseconds."""
    if timing:
        start = perf_counter_ns() 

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
        setup_end = perf_counter_ns()  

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
        allocation_end = perf_counter_ns()  
        setup_ms = (setup_end - start) / 1_000_000
        allocation_ms = (allocation_end - setup_end) / 1_000_000
        return bits, setup_ms, allocation_ms

    return bits


if __name__ == "__main__":
    from baseline import load_bits_scan

    cases = [
        ([1, 1], 0, 1, 2),  
        ([1, 1], 3, 1, 2),   
        ([1, 1], 4, 1, 2),   
        ([1, 1], 6, 1, 2),   
        ([1, 1], 10, 1, 0),  
        ([1, 2, 4], 2, 1, 2),  
    ]

    for g, budget, gap, bmax in cases:
        expected = load_bits_scan(g, budget, gap, bmax)
        actual = load_bits_heap(g, budget, gap, bmax)
        assert actual == expected, (
            f"g={g}, budget={budget}, gap={gap}, bmax={bmax}: "
            f"heap={actual}, scan={expected}"
        )

    print("Heap and scan allocations match.")