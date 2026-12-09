SOLVER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "codex"
MODEL = "gpt-6.2-astra"
REASONING_EFFORT = "xhigh"
METHOD = "After over-relaxed scaling, project the source conditional expectation onto tensor cosine modes and factor the resulting coarse Schur complement. Apply its mixed-precision Woodbury correction with momentum to the primal and three differentiated Sinkhorn residuals in a shared batched iteration."

import numpy as np
from scipy.linalg import cholesky
from scipy.linalg.blas import dtrsm


def kernel(inp, axis, index):
    delta = inp["a" + axis][:, None] - inp["b" + axis]
    return np.exp((-inp["metric"][index] / inp["eps"]) * delta**2)


def coarse_inverse(a, u, v, cc, kx, ky, modes):
    n = len(a)
    basis = np.cos(np.pi * (np.arange(n)[:, None] + 0.5) / n * np.arange(modes))
    rank = modes * modes

    # Gram matrix of the tensor trial functions under the source marginal.
    pairs = (basis[:, :, None] * basis[:, None, :]).reshape(n, rank)
    gram = (pairs.T @ a @ pairs).reshape(modes, modes, modes, modes)
    gram = gram.transpose(0, 2, 1, 3).reshape(rank, rank)
    mass = (basis.T @ a @ basis).ravel()
    gram += np.outer(mass, mass) / a.sum()

    # Compute all conditional expectations with two axial contractions.
    xx = (kx.T[:, None, :] * basis.T).reshape(n * modes, n)
    yy = (ky.T[:, None, :] * basis.T).reshape(n * modes, n)
    features = (xx @ u @ yy.T).reshape(n, modes, n, modes)
    features = features.transpose(1, 3, 0, 2).reshape(rank, n * n)
    root = np.sqrt(cc).ravel()
    features *= v.ravel() / root
    chol = cholesky(gram - features @ features.T, lower=True, check_finite=False)
    factors = dtrsm(1., chol, features.T, side=1, lower=1, trans_a=1).T
    lift = np.ascontiguousarray(factors / root, dtype=np.float32)
    restrict = np.ascontiguousarray((factors * root).T, dtype=np.float32)
    return restrict, lift


def fallback(a, b, da, db, kx, ky):
    # A conservative restart for an unusually ill-conditioned coarse iteration.
    lv = np.zeros_like(b)
    for it in range(5000):
        v = np.exp(lv)
        u = a / (kx @ v @ ky.T)
        cc = v * (kx.T @ u @ ky)
        residual = np.log(b / cc)
        if np.max(np.abs(residual)) < 1.e-9:
            break
        lv += 1.85 * residual
        lv -= lv.mean()

    root = np.sqrt(cc)
    h = v / root
    g = u * u / a
    sda = da / a
    r = db / root - h * (kx.T @ (u * sda) @ ky)
    d = r.copy()
    z = np.zeros_like(r)
    norm = (r * r).sum(axis=(1, 2), keepdims=True)
    for it in range(500):
        if np.max(np.abs(r / root)) < 8.e-9:
            break
        ad = d - h * (kx.T @ (g * (kx @ (h * d) @ ky.T)) @ ky)
        step = norm / np.maximum((d * ad).sum(axis=(1, 2), keepdims=True), 1.e-280)
        z += step * d
        r -= step * ad
        new = (r * r).sum(axis=(1, 2), keepdims=True)
        d = r + (new / np.maximum(norm, 1.e-280)) * d
        norm = new
    tv = z / root
    tv -= tv.mean(axis=(1, 2), keepdims=True)
    tu = sda - (u / a) * (kx @ (v * tv) @ ky.T)
    gauge = lv.mean()
    return dict(lu=np.log(u) + gauge, lv=lv - gauge, tu=tu, tv=tv)


def solve(inp):
    a, b = inp["a"], inp["b"]
    da, db = inp["da"], inp["db"]
    kx, ky = kernel(inp, "x", 0), kernel(inp, "y", 1)
    v = b.copy()
    u = a / (kx @ v @ ky.T)
    for it in range(19):
        q = b / (kx.T @ u @ ky)
        v = q * (0.2 + 0.8 * (q / v))
        p = a / (kx @ v @ ky.T)
        u = p * (0.2 + 0.8 * (p / u))

    u = a / (kx @ v @ ky.T)
    cc = v * (kx.T @ u @ ky)
    modes = 6
    restrict, lift = coarse_inverse(a, u, v, cc, kx, ky, modes)
    channels = 1 + len(da)
    z = np.zeros((channels,) + b.shape)
    z[0] = np.log(v)
    direction = np.zeros_like(z)
    work = np.empty_like(z)
    sda, sdb = da / a, db / b

    # Approximate the spectral interval left above the coarse frequency cutoff.
    low = 1. - np.exp(-0.33 * (np.pi * modes)**2 * inp["eps"] / max(inp["metric"]))
    alpha = 4. / (np.sqrt(1.055) + np.sqrt(low))**2
    beta = (1. - np.sqrt(alpha * low))**2
    for it in range(100):
        v = np.exp(z[0])
        work[0] = v
        work[1:] = v * z[1:]
        row = kx @ work @ ky.T
        u = a / row[0]
        tu = sda - row[1:] / row[0]
        work[0] = u
        work[1:] = u * tu
        col = kx.T @ work @ ky
        work[0] = np.log(b / (v * col[0]))
        work[1:] = sdb - z[1:] - col[1:] / col[0]
        if it % 2 == 0 and np.max(np.abs(work[0])) < 2.e-9 and np.max(np.abs(work[1:])) < 1.5e-8:
            break
        flat = work.reshape(channels, -1)
        flat += (flat.astype(np.float32) @ restrict) @ lift
        direction *= beta
        direction += alpha * work
        z += direction
    else:
        return fallback(a, b, da, db, kx, ky)

    gauge = z[0].mean()
    shift = z[1:].mean(axis=(1, 2), keepdims=True)
    return dict(lu=np.log(u) + gauge, lv=z[0] - gauge, tu=tu + shift, tv=z[1:] - shift)
