"""Certified unregularized OT via entropic arc proposals and sparse SciPy HiGHS."""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csc_matrix
from scipy.spatial.distance import cdist
from scipy.spatial import cKDTree

FORMALIZER = "@2018cx"
HARNESS = "dot"
MODEL = "gpt-6.2-sol"

def seed_arcs(x, y, a, b, k):
    n, m = len(a), len(b)
    nx = cKDTree(y).query(x, k=k)[1]
    ny = cKDTree(x).query(y, k=k)[1]
    p, q = np.argsort(x[:, 0]), np.argsort(y[:, 0])
    aa, bb = np.cumsum(a[p]), np.cumsum(b[q])
    z = np.unique(np.r_[0., aa, bb])
    u = (z[:-1] + z[1:]) / 2
    ip, jp = p[np.searchsorted(aa,u)], q[np.searchsorted(bb,u)]
    return np.unique(np.r_[ip*m+jp,
                           (np.arange(n)[:,None]*m+nx).ravel(),
                           (ny*m+np.arange(m)[:,None]).ravel()])

def priced_arcs(C, a, b, k, refine):
    n, m = C.shape
    f, g = np.zeros(n), np.zeros(m)
    for eps, iters in ([(1.0, 18), (.28, 28), (.08, 42), (.022, 80), (.008, 120)] if refine else [(1.0, 14), (.3, 20), (.08, 35), (.023, 65)]):
        # Keep the kernel in FP32; double precision LP/certificate is unchanged.
        A = np.exp(((f[:,None]+g[None,:]-C)/eps).astype(np.float32))
        u = np.ones(n,dtype=np.float32)
        v = np.ones(m,dtype=np.float32)
        ar = a.astype(np.float32); br = b.astype(np.float32)
        for _ in range(iters):
            u = ar / np.maximum(A @ v, 1e-33)
            v = br / np.maximum(A.T @ u, 1e-33)
        f += eps*np.log(u.astype(np.float64))
        g += eps*np.log(v.astype(np.float64))
    reduced = C - f[:,None] - g[None,:]
    r = np.argpartition(reduced, k-1, axis=1)[:,:k]
    c = np.argpartition(reduced, k-1, axis=0)[:k,:]
    return np.unique(np.r_[(np.arange(n)[:,None]*m+r).ravel(), (c*m+np.arange(m)).ravel()]), f, g

def fit(inp, method="highs-ds", deadline=40., k=8, cols=4, refine=True, strategy=None, presolve=True):
    x, y, a, b = inp["x"], inp["y"], inp["a"], inp["b"]
    n, m = len(a), len(b)
    C = cdist(x,y,"sqeuclidean")
    E, f, g = priced_arcs(C,a,b,k,refine)
    repaired = False
    scale = 2**20
    rhs = np.r_[a,b]*scale
    for _ in range(24):
        i, j = E//m, E%m
        ne = len(E)
        row = np.stack([i,n+j],axis=1).astype(np.int32).ravel()
        M = csc_matrix((np.ones(2*ne),row,np.arange(0,2*ne+1,2,dtype=np.int32)),shape=(n+m,ne))
        lp = linprog(C[i,j] - f[i] - g[j], A_eq=M, b_eq=rhs, method=method, options={
            "primal_feasibility_tolerance":1e-10, "dual_feasibility_tolerance":1e-10,
            "time_limit":deadline, "simplex_dual_edge_weight_strategy": strategy, "presolve": presolve,
        })
        if not lp.success:
            if not repaired:
                E = np.union1d(E, seed_arcs(x,y,a,b,2))
                repaired = True
                continue
            raise ValueError("HiGHS did not reach an optimum: " + lp.message)
        w = lp.x/scale
        u,v = lp.eqlin.marginals[:n]+f,lp.eqlin.marginals[n:]+g
        z = np.empty(n)
        next_arcs = []
        for s in range(0,n,160):
            t = min(s+160,n)
            R = u[s:t,None]+v[None,:]-C[s:t]
            z[s:t] = np.maximum(0,R.max(axis=1))
            if cols:
                c = np.argpartition(R,-cols,axis=1)[:,-cols:]
                val = np.take_along_axis(R,c,axis=1)
                next_arcs.append(((s+np.arange(t-s))[:,None]*m+c)[val>1e-12])
        obj = w @ C[i,j]
        if a@z <= 5e-13 * max(abs(obj),1e-12):
            keep = w>0
            return {"source":i[keep],"target":j[keep],"mass":w[keep],"u":u,"v":v}
        E1 = np.unique(np.concatenate([E, *next_arcs]))
        if len(E1)==len(E):
            raise ValueError("reduced-cost search stalled")
        E = E1
    raise ValueError("column generation exceeded iteration budget")

def solve(inp):
    return fit(inp, deadline=15., k=10, cols=4, refine=False)
