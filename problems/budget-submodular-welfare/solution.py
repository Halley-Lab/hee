import numpy as np

SOLVER = "@2018cx"
HARNESS = "chatgpt"
MODEL = "gpt-6.2-sol"
REASONING_EFFORT = "unavailable"
METHOD = "Deterministic multistart fractional-density greedy with exact log-det marginals and destroy-and-repair local search."


def solve(inp):
    u = np.asarray(inp["U"], dtype=float)
    cost = np.asarray(inp["costs"], dtype=float)
    group = np.asarray(inp["groups"])
    weight = np.asarray(inp["r"], dtype=float)
    budget = float(inp["budget"])
    alpha = float(inp["alpha"])
    ng = int(inp["n_groups"])
    n, d, k = u.shape
    eye = np.eye(d)
    small = np.eye(k)
    def state(s):
        mask = np.ones(n, dtype=bool)
        mask[s] = False
        sums = np.bincount(group[s], weights=weight[s], minlength=ng)
        if s:
            mat = eye + np.einsum("ndk,nek->de", u[s], u[s])
            val = np.linalg.slogdet(mat)[1] + alpha * np.log1p(sums).sum()
            inv = np.linalg.inv(mat)
        else:
            inv = eye.copy()
            val = 0.0
        return list(s), mask, inv, sums, budget - cost[s].sum(), float(val)

    def marginal(inv, sums, j):
        z = u[j]
        # Contract across items with one BLAS GEMM, followed by 6x6 determinants.
        zz = z.transpose(1, 0, 2).reshape(d, -1)
        v = (inv @ zz).reshape(d, len(j), k).transpose(1, 0, 2)
        gram = small + z.transpose(0, 2, 1) @ v
        gain = np.linalg.slogdet(gram)[1] + alpha * np.log1p(weight[j] / (1.0 + sums[group[j]]))
        return gain

    def greedy(seed, p):
        s, mask, inv, sums, rem, val = state(seed)
        while True:
            j = np.flatnonzero(mask & (cost <= rem + 1e-10))
            if not len(j):
                return val, s
            mg = marginal(inv, sums, j)
            priority = mg / (cost[j] ** p)
            pos = int(np.argmax(priority))
            i = int(j[pos])
            z = inv @ u[i]
            inv -= z @ np.linalg.solve(small + u[i].T @ z, z.T)
            sums[group[i]] += weight[i]
            rem -= cost[i]
            val += mg[pos]
            mask[i] = False
            s.append(i)

    results = []
    seen = set()
    def record(res):
        val, s = res
        key = tuple(sorted(s))
        if key not in seen:
            seen.add(key)
            results.append((val, key))

    for p in (0.5, 0.65, 0.75, 0.85, 0.95, 1.0, 1.1, 1.25, 1.4, 1.6):
        record(greedy([], p))
    for pass_id in range(2):
        best = sorted(results, reverse=True)[:(2 if pass_id == 0 else 1)]
        for _, s in best:
            s = list(s)
            for i in s:
                seed = [j for j in s if j != i]
                for p in (0.65, 0.9, 1.1, 1.3):
                    record(greedy(seed, p))
    return {"selected": list(max(results)[1])}
