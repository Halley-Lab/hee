import numpy as np

FORMALIZER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "antigravity"
MODEL = "carbon-high"


def solve(inp):
    q = inp["Q"]
    k = inp["K"]
    v = inp["V"]
    g = inp["log_decay"]
    freqs = inp["freqs"]
    n, _ = q.shape

    pos = np.arange(n, dtype=np.float64)
    ang = pos[:, None] * freqs[None, :]
    cos_a = np.cos(ang)
    sin_a = np.sin(ang)

    qr = np.empty_like(q)
    kr = np.empty_like(k)
    qr[:, 0::2] = q[:, 0::2] * cos_a - q[:, 1::2] * sin_a
    qr[:, 1::2] = q[:, 0::2] * sin_a + q[:, 1::2] * cos_a
    kr[:, 0::2] = k[:, 0::2] * cos_a - k[:, 1::2] * sin_a
    kr[:, 1::2] = k[:, 0::2] * sin_a + k[:, 1::2] * cos_a

    csi = np.cumsum(g)
    diff = csi[:, None] - csi[None, :]
    mask = np.tril(np.ones((n, n), dtype=np.float64))
    decay = np.exp(np.where(mask > 0, diff, 0.0)) * mask
    dots = qr @ kr.T
    weights = decay * (1.0 + dots + 0.5 * dots * dots)
    return (weights @ v) / np.sum(weights, axis=1, keepdims=True)
