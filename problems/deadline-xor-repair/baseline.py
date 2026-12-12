"""Share common pairs subject to residual capacity, then build optimal trees."""

from collections import defaultdict
from heapq import heapify, heappop, heappush
from itertools import combinations


def solve(inp):
    cost = [1 << t for t in inp["arrivals"]]
    terms = [{i for i in range(64) if mask & (1 << i)} for mask in inp["targets"]]
    slack = [(1 << d) - sum(cost[i] for i in row)
             for row, d in zip(terms, inp["deadlines"])]
    gates = []
    memo = {}

    def merge(i, j):
        key = min(i, j), max(i, j)
        if key not in memo:
            memo[key] = len(cost)
            cost.append(2 * max(cost[i], cost[j]))
            gates.append(list(key))
        return memo[key]

    while True:
        uses = defaultdict(list)
        for r, row in enumerate(terms):
            for i, j in combinations(sorted(row), 2):
                if abs(cost[i] - cost[j]) <= slack[r]:
                    uses[i, j].append(r)
        if not uses:
            break

        def priority(pair):
            i, j = pair
            rows = uses[pair]
            # The two repairs differ in exactly seven inputs at each bit position.
            # Keep opportunities for those paired rows to share their common part.
            paired = sum(r + 8 in rows for r in rows if r < 8)
            waste = abs(cost[i] - cost[j])
            return ((len(rows) - 1 + 2 * paired) / (1 + waste) ** 0.25,
                    -max(cost[i], cost[j]))

        i, j = max(uses, key=priority)
        if len(uses[i, j]) < 2:
            break
        k = merge(i, j)
        for r in uses[i, j]:
            terms[r].remove(i)
            terms[r].remove(j)
            terms[r].add(k)
            slack[r] -= cost[k] - cost[i] - cost[j]

    outputs = []
    for row in terms:
        heap = [(cost[i], i) for i in row]
        heapify(heap)
        while len(heap) > 1:
            k = merge(heappop(heap)[1], heappop(heap)[1])
            heappush(heap, (cost[k], k))
        outputs.append(heap[0][1])
    return {"gates": gates, "outputs": outputs}
