import math

FORMALIZER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "antigravity"
MODEL = "carbon-high"


def solve(inp):
    n = len(inp)
    d = len(inp[0])
    levels = [-1.5104, -0.4528, 0.4528, 1.5104]
    R = [[1.0 if i == j else 0.0 for j in range(d)] for i in range(d)]
    scales = []
    codes = []
    for row in inp:
        rms = math.sqrt(sum(x * x for x in row) / d) + 1e-12
        q = []
        for x in row:
            u = x / rms
            best_k = 0
            best_d = abs(u - levels[0])
            for k in range(1, 4):
                dk = abs(u - levels[k])
                if dk < best_d:
                    best_d = dk
                    best_k = k
            q.append(best_k)
        num = sum(x * levels[k] for x, k in zip(row, q))
        den = sum(levels[k] * levels[k] for k in q) + 1e-12
        scales.append(num / den)
        codes.append(q)
    return {"R": R, "levels": levels, "scales": scales, "codes": codes}
