import math

FORMALIZER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "antigravity"
MODEL = "carbon-high"

# Standard-basis 2-bit Gaussian Lloyd-Max quantizer (R = I).
LLOYD_LEVELS = [-1.5104, -0.4528, 0.4528, 1.5104]


def solve(inp):
    keys = inp["K"]
    d = len(keys[0])
    eye = [[1.0 if i == j else 0.0 for j in range(d)] for i in range(d)]
    scales = []
    codes = []
    t0 = 0.5 * (LLOYD_LEVELS[0] + LLOYD_LEVELS[1])
    t1 = 0.5 * (LLOYD_LEVELS[1] + LLOYD_LEVELS[2])
    t2 = 0.5 * (LLOYD_LEVELS[2] + LLOYD_LEVELS[3])
    for row in keys:
        rms = math.sqrt(sum(v * v for v in row) / d) or 1.0
        scales.append(rms)
        q_row = []
        for v in row:
            u = v / rms
            if u < t0:
                q_row.append(0)
            elif u < t1:
                q_row.append(1)
            elif u < t2:
                q_row.append(2)
            else:
                q_row.append(3)
        codes.append(q_row)
    return {"R": eye, "levels": list(LLOYD_LEVELS), "scales": scales, "codes": codes}
