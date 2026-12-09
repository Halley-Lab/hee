SOLVER = "@kaikai23"
HARNESS = "antigravity"
MODEL = "gemini-4-neon"
REASONING_EFFORT = "high"
METHOD = "Adaptive Bures-Wasserstein / quantile-seeded weighted k-means coarse Sinkhorn dual warm-start, in-place float32 reduced-cost screening with two-epoch over-relaxed sparse Sinkhorn annealing and log-weight recentering, adaptive 2-hop Hall capacity repair, HiGHS dual simplex, and exact 2**42 integer spanning-tree certification."

from numpy import (
    arange, argmin, argpartition, argsort, bincount, clip, column_stack, exp,
    flatnonzero, full, log, maximum, minimum, ones, r_, searchsorted, sqrt,
    union1d, where,
)
from numpy.linalg import eigh
from scipy.optimize import linprog
from scipy.sparse import csc_matrix, csr_matrix
from scipy.sparse.csgraph import breadth_first_order, minimum_spanning_tree


def solve(inp):
    x, y, a, b = map(inp.get, "xyab")
    n, d = x.shape
    m, f, d10 = len(b), None, d <= 10
    k_, u0 = n + m, float(sqrt(x.var() * y.var() * d) * n ** (-2 / d))
    sq2 = lambda z: (z * z).sum(1)
    x32, y32 = x.astype("f"), y.astype("f")
    x2, y2, la, lb = sq2(x32), sq2(y32), log(a), log(b)
    C = (-2 * x32) @ y32.T

    def sq(M, p):
        ev, V = eigh(M)
        return (V * maximum(ev, 1e-12) ** p) @ V.T

    if d10:
        dx, dy = x - (mx := a @ x), y - (my := b @ y)
        sh, sih = sq(Sx := (dx.T * a) @ dx, 0.5), sq(Sx, -0.5)
        A = sih @ sq(sh @ ((dy.T * b) @ dy) @ sh, 0.5) @ sih
        yc = y - (c := my - A @ mx)
        qu, qv = (x * (x @ A + 2 * c)).sum(1), (yc * (yc @ sq(A, -1))).sum(1)
        Ds = C[:256, :256] + qu[:256, None] + qv[:256]
        if (log(exp((Ds.min(1, keepdims=True) - Ds) / (3 * u0)).sum(1)) - la[:256]).std() < 1.15:
            f, g = x2 - qu, y2 - qv

    if f is None:
        def km(p, w, np_):
            c = p[argsort(p[:, 0])[::np_ // 48][:48]]
            for _ in (0, 1):
                l = argmin(sq2(c) - 2 * (p @ c.T), 1)
                wc = bincount(l, w, 48)
                c = (csr_matrix((w, (l, arange(np_))), (48, np_)) @ p) / (wc[:, None] + 1e-35)
            return c, wc, sq2(c)

        px, wa, px2 = km(x32, a, n)
        py, wb, py2 = km(y32, b, m)
        e = 1.8 * u0
        K = exp(maximum((2 * (px @ py.T) - px2[:, None] - py2) / e, -80))
        v = ones(48)
        for _ in range(18):
            u = 1 / (K @ (wb * v))
            v = 1 / (K.T @ (wa * u))
        f, g = [
            -e * ((z := log(op) + (2 * (p @ o.T) - p2[:, None] - o2) / e).max(1) + log(exp(z - z.max(1, keepdims=True)) @ ow))
            for p, p2, o, o2, op, ow in ((x32, x2, py, py2, v, wb), (y32, y2, px, px2, u, wa))
        ]
    f += (u15 := 1.5 * u0) * la
    g += u15 * lb

    def sub(u, v):
        nonlocal C
        C -= u.astype("f")[:, None]
        C -= v.astype("f")

    def cmin(v, j, k):
        s = full(k, 1e30)
        minimum.at(s, j, v)
        return s

    addc = lambda E, v: union1d(E, flatnonzero(C < v))

    def rep(E, fac=1.18):
        i, j = divmod(E, m)
        for s, t_, ws, wt, M, a1, a2 in ((i, j, a, b, C, m, 1), (j, i, b, a, C.T, 1, m)):
            ns, nt = M.shape
            r1 = bincount(s, None, ns)[s] == 1
            bd = union1d(flatnonzero(bincount(s, wt[t_], ns) < ws * fac), s[r1 & (bincount(t_[r1], ws[s[r1]], nt) > wt)[t_]])
            if len(bd):
                kr = int(ws[bd].max() * nt * 2.5 + 12)
                E = union1d(E, (bd[:, None] * a1 + argpartition(M[bd], kr, 1)[:, :kr] * a2).ravel())
        return E

    sub(f - x2, g - y2)
    Es = 0
    for ep, stages, sh in (
        (0, ((0.85, 9, 2.7), (0.20, 12, 1.5)), 0.1),
        (1, ((0.06, 15, 0.95), (0.015, 19, 0.48), (0.003, 24, 0)), 0.0015),
    ):
        i, j = divmod(E := rep(addc(Es, 2.2 * u0)) if ep else flatnonzero((C < C.min(1, keepdims=True) + (p0 := (8 if d10 else 4.5) * u0)) | (C < C.min(0) + p0)), m)
        h = C.ravel()[E].astype(float)
        f0, g0 = f + 0, g + 0
        for fac, cnt, cut in stages:
            ptr = searchsorted(i, arange(n + 1))
            r = minimum.reduceat(h, ptr[:-1])
            s_ = cmin(h - r[i], j, m)
            eps = u0 * fac
            K = csr_matrix((exp((r[i] + s_[j] - h) / eps), j, ptr), (n, m))
            u = a / K.sum(1).A1
            v = b / (K.T @ u)
            for _ in range(cnt):
                u = (uu := a / (K @ v + 1e-90)) * sqrt(clip(uu / u, 0.25, 4))
                v = (vv := b / (K.T @ u + 1e-90)) * sqrt(clip(vv / v, 0.25, 4))
            h -= (du := r + eps * log(u))[i] + (dv := s_ + eps * log(v))[j]
            f += du; g += dv
            if cut:
                kp = h < maximum(minimum.reduceat(h, ptr[:-1])[i], cmin(h, j, m)[j]) + cut * u0
                i, j, h = i[kp], j[kp], h[kp]
        Es = i * m + j
        f -= (su := sh * u0) * la; g -= su * lb
        sub(f - f0, g - g0)

    E = rep(addc(Es, pad := (1.65 if d10 else 1.15) * u0))

    for _ in range(10):
        ki, kj = divmod(E, m)
        ne = len(E)
        kc = sq2(x[ki] - y[kj])
        rc = kc - f[ki] - g[kj]
        mr = cmin(rc, ki, n)
        M = csc_matrix((ones(2 * ne), column_stack((ki, n + kj)).ravel(), arange(ne + 1) * 2), (k_, ne))
        lp = linprog(rc - mr[ki], A_eq=M, b_eq=r_[a, b] * 16777216, method="highs-ds", options=dict(presolve=False, dual_feasibility_tolerance=1e-10))
        if not lp.success:
            pad *= 1.45
            E = rep(addc(E, pad), 1.4)
            continue
        sub(du := (mg := lp.eqlin.marginals)[:n] + mr, dv := mg[n:])
        f += du; g += dv
        hi, hj = divmod(he := flatnonzero(C < 0.01), m)
        nw = he[f[hi] + g[hj] - sq2(x[hi] - y[hj]) > 1e-12]
        if not nw.size:
            wt = where(lp.x > 1e-8, 1e-6, 2 + kc - f[ki] - g[kj])
            order, par = breadth_first_order(minimum_spanning_tree(csr_matrix((wt, (ki, kj + n)), (k_, k_))), 0, False)
            if len(order) == k_:
                net = (r_[a, -b] * 4398046511104).astype(int)
                for node in order[:0:-1]:
                    net[par[node]] += net[node]
                q = r_[net[1:n], -net[n:]]
                if q.min() >= 0:
                    u_ = flatnonzero(q > 0) + 1
                    return dict(source=minimum(u_, v_ := par[u_]), target=maximum(u_, v_) - n, mass=q[u_ - 1] / 4398046511104, u=f, v=g)
        E = union1d(E, nw)
