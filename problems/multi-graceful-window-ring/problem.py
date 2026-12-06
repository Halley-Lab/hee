from hee.primitives.programs import Input

FORMALIZER = "@XIOQIGE"
# AI-assisted formalization: report the actual harness, model and reasoning setting.
HARNESS = "deepseek-harness"
MODEL = "deepseek-flash"
REASONING_EFFORT = "unavailable"
CLAIM = "exists"


def domain(x: Input) -> bool:
    return not x.text and x.n <= 80 and len(set(x.ints)) == x.n and all(0 <= v < 80 for v in x.ints)


def check(x: Input) -> bool:
    if x.n != 80:
        return False
    p = x.ints
    for length in (2, 3, 4, 5):
        sums = {sum(p[(i + t) % 80] for t in range(length)) for i in range(80)}
        if len(sums) != 80:
            return False
    return True
