import numpy as np
from scipy.optimize import minimize

FORMALIZER = "@zqxie77"
AGENT = "cursor/gemini-4-neon"


def _outer_ring_init(starts, goals, t_steps):
    n = starts.shape[0]
    s_ang = np.arctan2(starts[:, 1], starts[:, 0])
    g_ang = np.arctan2(goals[:, 1], goals[:, 0])
    s_rad = np.linalg.norm(starts, axis=1)
    g_rad = np.linalg.norm(goals, axis=1)
    d_ang = (g_ang - s_ang) % (2.0 * np.pi)

    u = np.linspace(0.0, 1.0, t_steps + 1)
    s_prof = 3.0 * u * u - 2.0 * u * u * u
    bump = np.sin(np.pi * u) ** 2

    order = np.argsort(d_ang)
    lane_r = np.zeros(n, dtype=np.float64)
    for rank, i in enumerate(order):
        lane_r[i] = 4.6 + 0.16 * rank

    traj = np.zeros((n, t_steps + 1, 2), dtype=np.float64)
    for i in range(n):
        ang = s_ang[i] + d_ang[i] * s_prof
        rad_base = (1.0 - s_prof) * s_rad[i] + s_prof * g_rad[i]
        rad = rad_base + (lane_r[i] - 0.5 * (s_rad[i] + g_rad[i])) * bump
        traj[i, :, 0] = rad * np.cos(ang)
        traj[i, :, 1] = rad * np.sin(ang)
    traj[:, 0, :] = starts
    traj[:, -1, :] = goals
    return traj


def solve(inp):
    """Lane-staggered outer-ring swirl followed by 3-stage swept-segment L-BFGS smoothing."""
    starts = inp["starts"]
    goals = inp["goals"]
    obs_c = inp["obs_centers"]
    obs_r = inp["obs_radii"]
    t_steps = int(inp["T"])
    r_a = float(inp["r_agent"])
    v_max = float(inp["v_max"])
    n = starts.shape[0]

    req_pair = 2.0 * r_a + 2e-3
    req_obs = obs_r + r_a + 2e-3
    v_lim = v_max - 5e-4
    iu, ju = np.triu_indices(n, k=1)

    def unpack(x_vec):
        p = np.empty((n, t_steps + 1, 2), dtype=np.float64)
        p[:, 0, :] = starts
        p[:, -1, :] = goals
        p[:, 1:-1, :] = x_vec.reshape(n, t_steps - 1, 2)
        return p

    def obj_and_grad(x_vec, weight):
        p = unpack(x_vec)
        vel = p[:, 1:, :] - p[:, :-1, :]
        acc = vel[:, 1:, :] - vel[:, :-1, :]
        energy = float(
            np.sum(vel[:, 0, :] ** 2)
            + np.sum(acc * acc)
            + np.sum(vel[:, -1, :] ** 2)
        )
        g_vel = np.zeros_like(vel)
        g_vel[:, 0, :] += 2.0 * vel[:, 0, :]
        g_vel[:, -1, :] += 2.0 * vel[:, -1, :]
        g_vel[:, 1:, :] += 2.0 * acc
        g_vel[:, :-1, :] -= 2.0 * acc
        g_p = np.zeros_like(p)

        v_norm = np.sqrt(np.sum(vel * vel, axis=2) + 1e-18)
        v_viol = np.maximum(0.0, v_norm - v_lim)
        if np.any(v_viol > 0.0):
            wv = 2.0 * weight
            energy += wv * float(np.sum(v_viol * v_viol))
            g_vel += ((2.0 * wv * v_viol / v_norm)[:, :, None]) * vel

        p0 = p[:, :-1, :]
        v2 = np.sum(vel * vel, axis=2)
        safe_v2 = np.where(v2 > 1e-18, v2, 1.0)
        for k in range(obs_c.shape[0]):
            d0 = p0 - obs_c[k][None, None, :]
            dot = np.sum(d0 * vel, axis=2)
            tau = np.where(v2 > 1e-18, np.clip(-dot / safe_v2, 0.0, 1.0), 0.0)
            closest = d0 + tau[:, :, None] * vel
            dist = np.sqrt(np.sum(closest * closest, axis=2) + 1e-18)
            viol = np.maximum(0.0, float(req_obs[k]) - dist)
            if np.any(viol > 0.0):
                energy += weight * float(np.sum(viol * viol))
                gc = ((-2.0 * weight * viol / dist)[:, :, None]) * closest
                g_p[:, :-1, :] += gc
                g_vel += tau[:, :, None] * gc

        d0 = p0[iu] - p0[ju]
        dv = vel[iu] - vel[ju]
        dv2 = np.sum(dv * dv, axis=2)
        safe_dv2 = np.where(dv2 > 1e-18, dv2, 1.0)
        dot = np.sum(d0 * dv, axis=2)
        tau = np.where(dv2 > 1e-18, np.clip(-dot / safe_dv2, 0.0, 1.0), 0.0)
        closest = d0 + tau[:, :, None] * dv
        dist = np.sqrt(np.sum(closest * closest, axis=2) + 1e-18)
        viol = np.maximum(0.0, req_pair - dist)
        if np.any(viol > 0.0):
            energy += weight * float(np.sum(viol * viol))
            gc = ((-2.0 * weight * viol / dist)[:, :, None]) * closest
            gt = tau[:, :, None] * gc
            np.add.at(g_p[:, :-1, :], iu, gc)
            np.add.at(g_p[:, :-1, :], ju, -gc)
            np.add.at(g_vel, iu, gt)
            np.add.at(g_vel, ju, -gt)

        g_p[:, 1:, :] += g_vel
        g_p[:, :-1, :] -= g_vel
        return energy, g_p[:, 1:-1, :].ravel()

    x_cur = _outer_ring_init(starts, goals, t_steps)[:, 1:-1, :].ravel()
    for weight, maxit in ((50.0, 35), (1000.0, 35), (20000.0, 35)):
        res = minimize(
            obj_and_grad,
            x_cur,
            args=(weight,),
            method="L-BFGS-B",
            jac=True,
            options={"maxiter": maxit, "ftol": 1e-12, "gtol": 1e-8},
        )
        x_cur = res.x
    return unpack(x_cur)
