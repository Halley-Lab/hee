from itertools import combinations

from hee.primitives.geometry import PointSet

FORMALIZER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "codex"
MODEL = "gpt-6.3-astra"
REASONING_EFFORT = "max"
CLAIM = "exists"


def domain(board: PointSet) -> bool:
    return board.is_lattice and all(
        0 <= x < 64 and 0 <= y < 64 for x, y in board.points
    )


def check(board: PointSet) -> bool:
    if board.n != 31:
        return False
    seen = set()
    for (x, y), (u, v) in combinations(board.points, 2):
        a, b = sorted((abs(x - u), abs(y - v)))
        if a == 0 or a == b or (a, b) in seen:
            return False
        seen.add((a, b))
    return True
