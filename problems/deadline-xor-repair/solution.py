"""Deadline-constrained XOR synthesis via UB-bucketed Paar, cancellation, and rollout search."""

from heapq import heapify, heappop, heappush

SOLVER = "@jweihe"
HARNESS = "antigravity"
MODEL = "gemini-4-neon"
REASONING_EFFORT = "xhigh"
METHOD = (
    "UB-bucketed incremental Paar with paired-row protection, Jaccard coverage bonus, "
    "deadline-gap S-shortcut, online majority-overlap cancellation, and tapered chronological rollout search"
)


def _prune(gates, outputs):
    used = set(outputs)
    for i in range(len(gates) - 1, -1, -1):
        if 64 + i in used:
            used.update(gates[i])
    rm, ng = {i: i for i in range(64)}, []
    for i, (a, b) in enumerate(gates):
        if 64 + i in used:
            rm[64 + i] = 64 + len(ng)
            ng.append([rm[a], rm[b]])
    return {"gates": ng, "outputs": [rm[o] for o in outputs]}


def _run(inp, ap, bp, cb, sched):
    targets, caps = inp["targets"], [1 << d for d in inp["deadlines"]]
    cost0 = [1 << t for t in inp["arrivals"]]
    terms0 = [{i for i in range(64) if (m >> i) & 1} for m in targets]
    slack0 = [c - sum(cost0[i] for i in r) for r, c in zip(terms0, caps)]

    defer = {}
    for b in range(8):
        p, q = (b, b + 8) if caps[b] <= caps[b + 8] else (b + 8, b)
        sb = terms0[b] ^ terms0[b + 8]
        if caps[p] < caps[q] and caps[p] + sum(cost0[k] for k in sb) <= caps[q]:
            defer[q] = (p, sb)
    alist = [r for r in range(16) if r not in defer]

    def refresh(chg, st):
        cost, _, _, _, _, wrows, _, bkts, pbkt, aset = st
        for u in chg:
            wru = wrows[u]
            (aset.add if wru & (wru - 1) else aset.discard)(u)
            cu = cost[u]
            for v in aset - {u}:
                key = (u, v) if u < v else (v, u)
                if key in pbkt:
                    del bkts[pbkt.pop(key)][key]
                both = wru & wrows[v]
                if both & (both - 1):
                    cv = cost[v]
                    w, mx = abs(cu - cv), max(cu, cv)
                    iwp = (1 + w) ** -0.25
                    ub = (both.bit_count() - 1 + ap * (both & (both >> 8) & 255).bit_count() + cb) * iwp
                    bi = min(48, int(ub))
                    pbkt[key] = bi
                    bkts[bi][key] = (ub, both, w, mx, iwp)

    def merge(i, j, st):
        cost, masks, m2w, _, _, wrows, gates = st[:7]
        m, cn = masks[i] ^ masks[j], 2 * max(cost[i], cost[j])
        if (ex := m2w.get(m)) is not None and cost[ex] <= cn:
            return ex
        k = len(cost)
        cost.append(cn)
        masks.append(m)
        wrows.append(0)
        gates.append([i, j])
        m2w[m] = k
        return k

    def topk(st, kt):
        _, _, _, _, slack, wrows, _, bkts = st[:8]
        scache, top, thr = {0: 65535}, [], -1e18
        for bi in range(48, -1, -1):
            if bi + 1 < thr:
                break
            for (a, b), (ub, both, w, mx, iwp) in bkts[bi].items():
                if ub < thr:
                    continue
                if w not in scache:
                    scache[w] = sum(1 << r for r in alist if w <= slack[r])
                fmr = both & scache[w]
                if not (fmr & (fmr - 1)):
                    continue
                nu = fmr.bit_count()
                pr = (fmr & (fmr >> 8) & 255).bit_count()
                any_ab = wrows[a] | wrows[b]
                brk = (((fmr << 8) | (fmr >> 8)) & ~fmr & any_ab).bit_count()
                num = nu - 1 + ap * pr - bp * brk + cb * (nu / any_ab.bit_count())
                if w:
                    num -= 0.2 * w * sum(1 / (slack[r] + 1) for r in alist if (fmr >> r) & 1)
                top.append(((num * iwp, -mx), a, b, fmr))
                if len(top) > kt:
                    top.sort(reverse=True)
                    top.pop()
                    thr = top[-1][0][0]
        top.sort(reverse=True)
        return top

    def cancel_all(rows_iter, k, st, chg):
        cost, masks, m2w, terms, slack, wrows = st[:6]
        mw = masks[k]
        if mw.bit_count() < 3:
            return
        for r in rows_iter:
            row = terms[r]
            sub = [u for u in row if (masks[u] & mw).bit_count() * 2 >= masks[u].bit_count()]
            if len(sub) < 2:
                continue
            rm = mw
            for u in sub:
                rm ^= masks[u]
            rw = {m2w[rm]} if rm in m2w else {b for b in range(64) if (rm >> b) & 1}
            nr = (row - set(sub)) ^ ({k} | rw)
            if len(nr) < len(row) and (nc := sum(cost[u] for u in nr)) <= caps[r]:
                for u in row ^ nr:
                    wrows[u] ^= 1 << r
                    chg.add(u)
                terms[r] = nr
                slack[r] = caps[r] - nc

    def step(st, a, b, fmr):
        cost, _, _, terms, slack, wrows = st[:6]
        k = merge(a, b, st)
        chg = {a, b, k}
        for r in alist:
            if fmr & (lb := 1 << r):
                terms[r] ^= chg
                for u in chg:
                    wrows[u] ^= lb
                slack[r] = caps[r] - sum(cost[u] for u in terms[r])
        cancel_all((r for r in alist if not ((fmr >> r) & 1)), k, st, chg)
        refresh(chg, st)

    def clone(st):
        return (
            st[0][:], st[1][:], st[2].copy(), [set(r) for r in st[3]], st[4][:],
            st[5][:], st[6][:], [d.copy() for d in st[7]], st[8].copy(), set(st[9]),
        )

    def rollout(st):
        while mv := topk(st, 1):
            step(st, *mv[0][1:])
        cost, _, _, terms, slack, _, gates = st[:7]
        outs, unfin, dum = [0] * 16, set(alist), set()
        for r in sorted(alist, key=lambda r: slack[r]) + list(defer):
            unfin.discard(r)
            hp = [(cost[u], u) for u in (defer[r][1] | {outs[defer[r][0]]} if r in defer else terms[r])]
            heapify(hp)
            while len(hp) > 1:
                k = merge(heappop(hp)[1], heappop(hp)[1], st)
                heappush(hp, (cost[k], k))
                cancel_all(unfin, k, st, dum)
            outs[r] = hp[0][1]
        return _prune(gates, outs)

    wrows0 = [sum(1 << r for r in alist if u in terms0[r]) for u in range(64)]
    m0 = [1 << i for i in range(64)]
    st = (cost0, m0, {m: i for i, m in enumerate(m0)}, terms0, slack0, wrows0, [], [{} for _ in range(49)], {}, set())
    refresh(range(64), st)
    best_c = rollout(clone(st))
    for kw in sched:
        if not (cands := topk(st, kw)):
            break
        ch = cands[0]
        for c in cands[1:]:
            st2 = clone(st)
            step(st2, *c[1:])
            if len((c2 := rollout(st2))["gates"]) < len(best_c["gates"]):
                ch, best_c = c, c2
        step(st, *ch[1:])
    return best_c


def solve(inp):
    g = lambda c: len(c["gates"])
    ranked = sorted(((_run(inp, *c, ()), c) for c in ((2.2, 0.7, 0.8), (2.2, 0.7, 0.0), (2.6, 0.6, 0.6))), key=lambda x: g(x[0]))
    return min((ranked[0][0], _run(inp, *ranked[0][1], (4,) * 10 + (3,) * 12 + (2,) * 14), _run(inp, *ranked[1][1], (3,) * 10 + (2,) * 14)), key=g)
