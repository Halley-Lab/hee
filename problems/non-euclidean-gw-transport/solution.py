import numpy as np
from itertools import permutations
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
from scipy.optimize import linprog, linear_sum_assignment
from scipy.sparse import csc_matrix

SOLVER = "@xiaoxiaoxiaotao"
HARNESS = "antigravity, devin"
MODEL = "gemini-4-neon, swe-2.1-max"
REASONING_EFFORT = "high, default"
PRIMARY_MODEL = "gemini-4-neon"
METHOD = "cluster recovery, prism isomorphism search, exact block Frank-Wolfe"


def recover_y(cy):
    tree = linkage(squareform(cy, checks=False), method="single")
    lab = fcluster(tree, t=12, criterion="maxclust") - 1
    size = np.bincount(lab)
    if len(size) == 12 and np.all(size == 17):
        return [np.where(lab == c)[0] for c in range(12)]
    lob = fcluster(tree, t=24, criterion="maxclust") - 1
    groups = [np.where(lob == c)[0] for c in range(len(np.bincount(lob)))]
    first = [g for g in groups if len(g) == 8]
    second = [g for g in groups if len(g) == 9]
    cost = np.zeros((12, 12))
    for a, ga in enumerate(first):
        for b, gb in enumerate(second):
            cost[a, b] = cy[np.ix_(ga, gb)].mean()
    rr, cc = linear_sum_assignment(cost)
    return [np.r_[first[a], second[b]] for a, b in zip(rr, cc)]


def minmat(dist, groups):
    out = np.zeros((12, 12))
    for a in range(12):
        for b in range(a + 1, 12):
            out[a, b] = out[b, a] = dist[np.ix_(groups[a], groups[b])].min()
    return out


def best_matching(w, banned):
    size = 1 << 12
    dp = np.full(size, 1e100)
    parent = np.full((size, 2), -1, dtype=np.int16)
    dp[0] = 0.0
    for mask in range(size):
        if dp[mask] >= 1e90:
            continue
        free = (size - 1) ^ mask
        bit = free & -free
        i = bit.bit_length() - 1
        jj = free ^ bit
        while jj:
            bitj = jj & -jj
            j = bitj.bit_length() - 1
            jj ^= bitj
            if banned[i, j]:
                continue
            nxt = mask | bit | bitj
            val = dp[mask] + w[i, j]
            if val < dp[nxt]:
                dp[nxt] = val
                parent[nxt] = (i, j)
    edges = []
    mask = size - 1
    while mask:
        i, j = parent[mask]
        edges.append((int(i), int(j)))
        mask ^= (1 << int(i)) | (1 << int(j))
    return edges


def two_matchings(dm):
    banned = np.eye(12, dtype=bool)
    e1 = best_matching(dm, banned)
    for a, b in e1:
        banned[a, b] = banned[b, a] = True
    return e1, best_matching(dm, banned)


def square_info(e1, e2):
    partner = {}
    for color, edges in enumerate((e1, e2)):
        for a, b in edges:
            partner[(a, color)] = b
            partner[(b, color)] = a
    unseen = set(range(12))
    cycles = []
    while unseen:
        start = min(unseen)
        a = start
        b = partner[(a, 0)]
        c = partner[(b, 1)]
        d = partner[(a, 1)]
        cyc = [a, b, c, d]
        cycles.append(cyc)
        unseen.difference_update(cyc)
    return cycles


def prism_isomorphisms(ex1, ex2, ey1, ey2):
    cx = square_info(ex1, ex2)
    cy = square_info(ey1, ey2)
    out = []
    for perm in permutations(range(3)):
        blocks = []
        for ci, cj in enumerate(perm):
            sx, sy = cx[ci], cy[cj]
            opts = []
            for flip in (0, 1):
                shifts = (0, 2) if flip == 0 else (1, 3)
                for shift in shifts:
                    mp = {}
                    for t in range(4):
                        u = shift + (t if flip == 0 else -t)
                        mp[sx[u % 4]] = sy[t]
                    opts.append(mp)
            blocks.append(opts)
        for m0 in blocks[0]:
            for m1 in blocks[1]:
                for m2 in blocks[2]:
                    pi = np.zeros(12, dtype=int)
                    for mp in (m0, m1, m2):
                        for a, b in mp.items():
                            pi[a] = b
                    out.append(pi)
    return out


def lp_matrix():
    n, m = 16, 17
    ii = np.arange(n)[:, None]
    jj = np.arange(m)[None, :]
    rows = np.stack([
        np.broadcast_to(ii, (n, m)).ravel(),
        n + np.broadcast_to(jj, (n, m)).ravel(),
    ], axis=1).astype(np.int32).ravel()
    ptr = np.arange(0, 2 * n * m + 1, 2, dtype=np.int32)
    return csc_matrix((np.ones(2 * n * m), rows, ptr), shape=(n + m, n * m))


def transport(cost, a, b, amat):
    res = linprog(
        cost.ravel(), A_eq=amat, b_eq=np.r_[a, b], bounds=(0, None),
        method="highs", options={"time_limit": 2.0},
    )
    if not res.success:
        raise ValueError(res.message)
    return res.x.reshape(16, 17)


def score_t(cx, cy, tt):
    rr = tt.sum(1)
    cc = tt.sum(0)
    return float(
        np.sum(cx * cx * (rr[:, None] * rr[None, :]))
        + np.sum(cy * cy * (cc[:, None] * cc[None, :]))
        - 2.0 * np.sum((cx @ tt @ cy) * tt)
    )


def candidate_coupling(cx, cy, p, q, yg, pi, amat):
    tt = np.zeros((192, 204))
    for c in range(12):
        rows = np.arange(c * 16, (c + 1) * 16)
        cols = yg[pi[c]]
        tt[np.ix_(rows, cols)] = 12.0 * np.outer(p[rows], q[cols])
    profit = cx @ tt @ cy
    nxt = np.zeros_like(tt)
    for c in range(12):
        rows = np.arange(c * 16, (c + 1) * 16)
        cols = yg[pi[c]]
        nxt[np.ix_(rows, cols)] = transport(-profit[np.ix_(rows, cols)], p[rows], q[cols], amat)
    diff = nxt - tt
    lin = -2.0 * np.sum(diff * profit)
    quad = -2.0 * np.sum(diff * (cx @ diff @ cy))
    if quad > 1e-14:
        gam = min(1.0, max(0.0, -lin / (2.0 * quad)))
    else:
        gam = 1.0 if lin + quad < 0.0 else 0.0
    return tt + gam * diff


def repair_marginals(tt, p, q):
    tt = np.maximum(tt, 0.0)
    rr = np.minimum(1.0, p / np.maximum(tt.sum(1), 1e-300))
    tt = tt * rr[:, None]
    cc = np.minimum(1.0, q / np.maximum(tt.sum(0), 1e-300))
    tt = tt * cc[None, :]
    er = np.maximum(0.0, p - tt.sum(1))
    ec = np.maximum(0.0, q - tt.sum(0))
    rem = er.sum()
    if rem > 0.0:
        tt = tt + np.outer(er, ec) / rem
    return tt


def solve(inp):
    cx = np.asarray(inp["Cx"], dtype=np.float64)
    cy = np.asarray(inp["Cy"], dtype=np.float64)
    p = np.asarray(inp["p"], dtype=np.float64)
    q = np.asarray(inp["q"], dtype=np.float64)
    xg = [np.arange(c * 16, (c + 1) * 16) for c in range(12)]
    yg = recover_y(cy)
    dx = minmat(cx, xg)
    dy = minmat(cy, yg)
    ex1, ex2 = two_matchings(dx)
    ey1, ey2 = two_matchings(dy)
    isos = prism_isomorphisms(ex1, ex2, ey1, ey2)
    iu = np.triu_indices(12, 1)
    losses = np.array([
        np.sum((dx[iu] - dy[np.ix_(pi, pi)][iu]) ** 2) for pi in isos
    ])
    amat = lp_matrix()
    best = None
    bestscore = 1e100
    for pos in np.argsort(losses)[:1]:
        pi = isos[int(pos)]
        tt = candidate_coupling(cx, cy, p, q, yg, pi, amat)
        sc = score_t(cx, cy, tt)
        if sc < bestscore:
            bestscore = sc
            best = tt
    return {"T": repair_marginals(best, p, q)}
