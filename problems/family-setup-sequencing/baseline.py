FORMALIZER = "@XIOQIGE"
# Inherits harness/model from task.py.


def solve(inp):
    """Family-grouped Smith order, with a nearest-setup tour over the families."""
    family = inp["family"]
    processing = inp["processing"]
    weight = inp["weight"]
    setup = inp["setup"]
    n = inp["n"]

    groups = {}
    for job in range(n):
        groups.setdefault(family[job], []).append(job)
    for fam in groups:
        groups[fam].sort(key=lambda job: (-weight[job] / processing[job], job))

    family_weight = {fam: sum(weight[job] for job in jobs) for fam, jobs in groups.items()}
    remaining = set(groups)
    start = max(groups, key=lambda fam: (family_weight[fam], -fam))
    tour = [start]
    remaining.remove(start)
    while remaining:
        current = tour[-1]
        nxt = min(remaining, key=lambda fam: (setup[current][fam], -family_weight[fam], fam))
        tour.append(nxt)
        remaining.remove(nxt)

    order = []
    for fam in tour:
        order.extend(groups[fam])
    return {"order": order}
