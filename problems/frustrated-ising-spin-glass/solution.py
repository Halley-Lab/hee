import numpy as np

SOLVER = "@xiaoxiaoxiaotao"
AGENT = "devin/swe-2.1-max"


def _quench_micro(J, h, s, Js, cur):
    while True:
        delta = -2.0 * s * (2.0 * Js + h)
        k = int(np.argmin(delta))
        if delta[k] >= -1e-11:
            break
        s[k] = -s[k]
        cur += float(delta[k])
        Js += 2.0 * s[k] * J[:, k]
    return cur


def _quench_macro(JM, hM, x, xj, cur):
    while True:
        delta = -2.0 * x * (2.0 * xj + hM)
        k = int(np.argmin(delta))
        if delta[k] >= -1e-11:
            break
        x[k] = -x[k]
        cur += float(delta[k])
        xj += 2.0 * x[k] * JM[:, k]
    return cur


def solve(inp):
    J = np.asarray(inp["J"], dtype=np.float64)
    h = np.asarray(inp["h"], dtype=np.float64)
    n = J.shape[0]
    rng = np.random.default_rng(123456789)

    aabs = np.abs(J)
    np.fill_diagonal(aabs, 0.0)
    tri = aabs[np.triu_indices(n, 1)]
    thresh = 0.5 * np.percentile(tri, 99.0)
    adj = aabs > thresh
    np.fill_diagonal(adj, False)

    seen = np.zeros(n, dtype=bool)
    blocks = []
    for seed in range(n):
        if seen[seed]:
            continue
        stack = [seed]
        seen[seed] = True
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            nb = np.flatnonzero(adj[u] & ~seen)
            seen[nb] = True
            stack.extend(nb.tolist())
        blocks.append(np.array(comp, dtype=np.int64))

    big = [x for x in blocks if len(x) > 1]
    if len(big) < len(blocks) and big:
        for x in blocks:
            if len(x) == 1:
                u = int(x[0])
                j_best = int(np.argmax([float(np.sum(aabs[u, b])) for b in big]))
                big[j_best] = np.concatenate((big[j_best], x))
        blocks = big

    m = len(blocks)
    tau = np.ones(n, dtype=np.float64)
    for b in blocks:
        sub = -J[np.ix_(b, b)]
        _, V = np.linalg.eigh(sub)
        t = np.sign(V[:, -1])
        t[t == 0] = 1.0
        for _ in range(16):
            delta = 2.0 * t * (sub @ t)
            k = int(np.argmin(delta))
            if delta[k] >= -1e-12:
                break
            t[k] = -t[k]
        tau[b] = t

    T = np.zeros((n, m), dtype=np.float64)
    for j, b in enumerate(blocks):
        T[b, j] = tau[b]
    JM = T.T @ J @ T
    np.fill_diagonal(JM, 0.0)
    hM = T.T @ h

    restarts = 48
    x = rng.choice(np.array([-1.0, 1.0]), size=(restarts, m))
    xj = x @ JM
    e = np.einsum("bi,bi->b", x, xj) + x @ hM
    bestx = x.copy()
    beste = e.copy()
    betas = np.geomspace(0.25, 8.0, restarts)

    for _ in range(450):
        for pos in range(m):
            delta = -2.0 * x[:, pos] * (2.0 * xj[:, pos] + hM[pos])
            acc = (delta <= 0.0) | (rng.random(restarts) < np.exp(-betas * delta))
            if np.any(acc):
                old = x[acc, pos]
                x[acc, pos] = -old
                xj[acc] -= 2.0 * old[:, None] * JM[pos]
                e[acc] += delta[acc]
        better = e < beste
        if np.any(better):
            beste[better] = e[better]
            bestx[better] = x[better]
        for parity in (0, 1):
            for q in range(parity, restarts - 1, 2):
                de = e[q] - e[q + 1]
                db = betas[q] - betas[q + 1]
                if de * db >= 0.0 or rng.random() < np.exp(de * db):
                    x[[q, q + 1]] = x[[q + 1, q]]
                    xj[[q, q + 1]] = xj[[q + 1, q]]
                    e[[q, q + 1]] = e[[q + 1, q]]

    order = np.argsort(beste)
    cands = []
    for idx in order:
        xx = bestx[idx].copy()
        xj_c = xx @ JM
        _quench_macro(JM, hM, xx, xj_c, float(xx @ xj_c + hM @ xx))
        if all(np.any(xx != prev) for prev in cands):
            cands.append(xx)
        if len(cands) >= 6:
            break

    best_s = None
    best_e = np.inf
    for xx in cands:
        s = np.sign(T @ xx)
        s[s == 0] = 1.0
        Js = J @ s
        cur = _quench_micro(J, h, s, Js, float(s @ Js + h @ s))
        for _ in range(6):
            changed = False
            for b in blocks:
                sub_s = s[b]
                # Exact energy change of flipping whole block b:
                # J_bb term is invariant under s[b] -> -s[b]; only cross + h terms flip!
                js_in = J[np.ix_(b, b)] @ sub_s
                delta_b = -2.0 * float(sub_s @ (2.0 * (Js[b] - js_in) + h[b]))
                if delta_b < -1e-10:
                    s[b] = -sub_s
                    cur += delta_b
                    Js += 2.0 * (J[:, b] @ s[b])
                    changed = True
            cur2 = _quench_micro(J, h, s, Js, cur)
            if cur2 < cur - 1e-10:
                cur = cur2
                changed = True
            if not changed:
                break
        if cur < best_e:
            best_e = cur
            best_s = s.copy()

    return {"s": best_s.astype(np.float64)}
