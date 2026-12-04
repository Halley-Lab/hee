import numpy as np

FORMALIZER = "@zqxie77"
AGENT = "cursor/gemini-4-neon"

RANK = 8


def solve(inp):
    """Wanda 2:4 ternary rounding + exact Hessian-optimal row scales + X-weighted rank-8 SVD."""
    w = inp["W"]
    x = inp["X"]
    m, d = w.shape

    h_mat = x.T @ x
    _, r_x = np.linalg.qr(x, mode="reduced")

    col_norm = np.sqrt(np.diag(h_mat) + 1e-12)
    imp = np.abs(w) * col_norm[None, :]
    codes = np.zeros((m, d), dtype=np.int64)
    rows = np.arange(m)[:, None]

    for b in range(d // 4):
        sub_imp = imp[:, 4 * b : 4 * b + 4]
        idx = np.argpartition(sub_imp, 2, axis=1)[:, 2:]
        vals = w[rows, 4 * b + idx]
        codes[rows, 4 * b + idx] = np.where(vals >= 0.0, 1, -1)

    qf = codes.astype(np.float64)
    qh = qf @ h_mat
    num = np.einsum("ij,ij->i", w, qh)
    den = np.einsum("ij,ij->i", qf, qh) + 1e-12
    scales = num / den

    s_mat = scales[:, None] * qf
    res_x = (w - s_mat) @ r_x.T
    u_svd, s_svd, vt_svd = np.linalg.svd(res_x, full_matrices=False)
    u_mat = u_svd[:, :RANK] * s_svd[:RANK][None, :]
    v_mat = np.linalg.solve(r_x, vt_svd[:RANK].T).T
    return {"scales": scales, "codes": codes, "U": u_mat, "V": v_mat}
