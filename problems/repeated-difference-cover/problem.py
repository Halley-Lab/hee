from hee.primitives.sequences import IntSet

FORMALIZER = "@XIOQIGE"
# AI-assisted formalization: report the actual harness, model and reasoning setting.
HARNESS = "deepseek-harness"
MODEL = "deepseek-flash"
REASONING_EFFORT = "unavailable"
CLAIM = "exists"


def domain(s: IntSet) -> bool:
    return 2 <= s.size <= 32 and s.max_val <= 300


def check(s: IntSet) -> bool:
    if s.size != 32:
        return False
    marks = s.elements
    counts = [0] * 121
    for i in range(len(marks)):
        for j in range(i + 1, len(marks)):
            d = abs(marks[i] - marks[j])
            if d <= 120:
                counts[d] += 1
    return all(2 <= counts[d] <= 4 for d in range(1, 121))
