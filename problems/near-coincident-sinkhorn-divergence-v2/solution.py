import numpy as np
from scipy.linalg.blas import dsyrk
from scipy.linalg.lapack import dpotrf, dpotrs

SOLVER = "@kaikai23"
HARNESS = "antigravity"
MODEL = "gemini-4-neon"
REASONING_EFFORT = "high"
METHOD = "Pure float64 second-order variationally stationary cluster-perturbation Woodbury Newton (fused self-polish & RKHS GEMMs, single cross-Newton step + exact -0.5 g^T H^-1 g Hessian residual correction, row-major LAPACK Cholesky, BLAS dsyrk, and cancellation-free Sinkhorn divergence decomposition)"


def _eh_v(t):
    return t * (1.0 + t * (0.5 + t * (0.16666666666666666 + t * 0.041666666666666664)))


def _eh3(E):
    w = E * 0.16666666666666666
    w += 0.5
    w *= E
    w += 1.0
    w *= E
    return w


def _mkM(C, A1, A2, W, av):
    t = C * C
    t *= W
    b2 = (av @ t).sum()
    C += A1
    C += A2
    np.multiply(C, 0.16666666666666666, out=t)
    t += 0.5
    t *= C
    t += 1.0
    t *= C
    t *= W
    return t, b2


def solve(inp):
    X, a, Y, b, eps = inp
    ie = 1.0 / eps
    sie2 = (2.0 * ie) ** 0.5
    Nx, d = X.shape
    Ny = len(Y)
    ar, pt, sq, ex, zr, sm, em = np.arange, dpotrs, np.sqrt, np.exp, np.zeros, np.sum, np.empty
    ix, iy = ar(Nx), ar(Ny)

    # 1. Fast in-place float64 BLAS clustering (reused directly for Dzz!)
    xsq = np.einsum("ij,ij->i", X, X)
    D = X @ X.T
    D *= -2.0
    D += xsq[:, None]
    D += xsq
    first = (D < 1e-5 * eps).argmax(1)
    reps = np.flatnonzero(first == ix)
    cx = np.searchsorted(reps, first)
    m = len(reps)
    Z = X[reps]
    cy = (xsq[reps] - 2.0 * (Y @ Z.T)).argmin(1)

    ab, bb = np.bincount(cx, a, m), np.bincount(cy, b, m)
    dm = bb - ab
    wa, wb = a / ab[cx], b / bb[cy]
    Cx, Cy = zr((m, Nx)), zr((m, Ny))
    Cx[cx, ix], Cy[cy, iy] = wa, wb
    xi, eta = X - Z[cx], Y - Z[cy]

    # 2. Coarse symmetric Sinkhorn on m x m (reusing D[reps][:, reps] + in-place K0!)
    Dzz = D[reps][:, reps]
    Dzz.flat[::m + 1] = 0.0
    K0 = ex(-Dzz * ie)
    u0 = sq(ab)
    for _ in range(4):
        u0 = sq(u0 * ab / (K0 @ u0))
    for _ in range(2):
        q = u0 * (K0 @ u0)
        Js = u0[:, None] * K0 * u0
        Js.flat[::m + 1] += q
        Ls = dpotrf(Js, 1, 1)[0]
        u0 *= ex(pt(Ls, ab - q, 1, 1)[0])
    tol = 1e-15 * ab.max()
    for _ in range(2):
        r = ab - u0 * (K0 @ u0)
        if abs(r).max() <= tol:
            break
        u0 *= ex(pt(Ls, r, 1, 1)[0])

    K0 *= u0[:, None]
    K0 *= u0
    P = K0
    r0 = P.sum(1)
    T0 = P / r0[:, None]
    Jc = dsyrk(-1.0, P[:, :-1] / sq(r0)[:, None], trans=1, lower=1)
    Jc.flat[::m] += r0[:-1]
    Lc = dpotrf(Jc, 1, 1)[0]

    # 3. Row-major contiguous gathers + L1-hot pB2 & buffer-reused _mkM
    def _mkAT(v, idx, c):
        z = Z @ v.T
        return (2.0 * (z - z[c, idx]) - np.einsum("ij,ij->i", v, v)) * ie

    ah, bh0 = r0[cx] * wa, r0[cy] * wb
    AxT, AyT = _mkAT(xi, ix, cx), _mkAT(eta, iy, cy)
    xis, etas = sie2 * xi, sie2 * eta
    Tx, Ty = T0[:, cx] * wa, T0[:, cy] * wb
    Ax_x, Ay_y = AxT[cx], AyT[cy]
    Maa, b2a = _mkM(xis @ xis.T, Ax_x, Ax_x.T, Tx[cx], ah)
    Mbb, b2b = _mkM(etas @ etas.T, Ay_y, Ay_y.T, Ty[cy], bh0)
    Mab, b2c = _mkM(xis @ etas.T, AyT[cx], AxT[cy].T, Ty[cx], ah)

    # 4. Fused 1-polish phi, psi + Maa@X1, Mbb@Y1 in single BLAS DGEMMs!
    gy = (dm / r0)[cy]

    def _sym_fused(M, C, cid, gs, xs):
        def _step(R):
            Rb = C @ R
            return -R + (Rb - pt(Ls, r0 * Rb, 1, 1)[0])[cid]

        p = _step(M.sum(1) - gs)
        e = _eh_v(p)
        e1 = 1 + e
        E = em((1 + d, len(p)))
        E[0], E[1:] = e1, (e1[:, None] * xs).T
        ME = M @ E.T
        return p + _step(e + e1 * ((T0 @ (C @ e))[cid] + ME[:, 0]) - gs), ME[:, 1:]

    phi, MX1 = _sym_fused(Maa, Cx, cx, 0.0, xis)
    psi, MY1 = _sym_fused(Mbb, Cy, cy, gy, etas)

    # 5. SINGLE Woodbury Newton step for (alpha, beta) + -0.5 g^T H^-1 g correction!
    ep, eq = _eh_v(phi), _eh_v(psi)
    ep1, eq1 = 1 + ep, 1 + eq
    cep, ceq = Cx @ ep, Cy @ eq
    R1 = ep + ep1 * ((T0 @ ceq)[cx] + Mab @ eq1)
    R2 = eq + eq1 * ((T0 @ cep)[cy] + ((ah * ep1) @ Mab) / bh0) - gy
    dbb = zr(m)

    def _wb(r1, r2):
        r1b, r2b = Cx @ r1, Cy @ r2
        dbb[:-1] = pt(Lc, (r0 * (T0 @ r1b - r2b))[:-1], 1, 1)[0]
        td = T0 @ dbb
        return -r1 - td[cx], -r2 + (T0 @ (r1b + td))[cy]

    u, v = _wb(R1, R2)
    al, be = phi + u, psi + v

    ea, eb = _eh_v(al), _eh_v(be)
    ea1, eb1 = 1 + ea, 1 + eb
    R2 = eb + eb1 * ((T0 @ (Cx @ ea))[cy] + ((ah * ea1) @ Mab) / bh0) - gy
    Y1 = eq1[:, None] * etas
    u2, v2 = u * u, v * v
    WY = em((4 + d, Ny))
    WY[0], WY[1], WY[2], WY[3], WY[4:] = eb1, eb1 * v, eb1 * v2, eb1 * (v2 * v), Y1.T
    MW = Mab @ WY.T
    R1 = ea + ea1 * ((T0 @ (Cy @ eb))[cx] + MW[:, 0])
    ra, cb = ah * (1 + R1), (r0[cy] + dm[cy]) * wb + bh0 * R2
    p0, p1, p2 = ((ah * ea1)[:, None] * ((T0 @ (Cy @ WY[1:4].T))[cx] + MW[:, 1:4])).T
    dal, dbe = _wb(R1, R2)
    t1 = (
        ra @ (u2 * (0.5 + u * (-0.16666666666666666 + u * 0.041666666666666664)))
        + cb @ (v2 * (0.5 + v * (-0.16666666666666666 + v * 0.041666666666666664)))
        + p0 @ (u * (1.0 + u * (-0.5 + u * 0.16666666666666666)))
        + p1 @ (u * (-0.5 + 0.25 * u))
        + (u @ p2) * 0.16666666666666666
        - ah @ (R1 * (u + 0.5 * dal)) - bh0 @ (R2 * (v + 0.5 * dbe))
    )

    # 6. Exact Term 2 reusing MX1, MY1, MW[:, 4:] + L1-hot pB2!
    F = (cep - ceq)[:, None] + Cx @ (_eh3(AxT) * ep1).T - Cy @ (_eh3(AyT) * eq1).T
    pA = sm(P * F * F.T)

    X1 = ep1[:, None] * xis
    V0 = Cx @ X1 - Cy @ Y1
    aX1 = (ah * ep1)[:, None] * xis
    pB1 = sm(V0 * (P @ V0)) + sm(aX1 * (MX1 - 2 * MW[:, 4:])) + sm(((bh0 * eq1)[:, None] * etas) * MY1)

    return float(eps * (t1 + 0.5 * (pA + pB1) - 0.25 * (b2a + b2b - 2 * b2c)))
