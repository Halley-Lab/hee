from hee.primitives.sequences import IntSet

FORMALIZER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "antigravity"
MODEL = "gemini-4-carbon"
REASONING_EFFORT = "high"
CLAIM = "exists"


def domain(marks: IntSet) -> bool:
    return 2 <= marks.size <= 20 and marks.max_val < 63


def check(marks: IntSet) -> bool:
    for failed in marks.elements:
        working = set(marks.elements) - {failed}
        for stride in range(1, 63):
            if not any((x + stride) % 63 in working and (x + 3 * stride) % 63 in working for x in working):
                return False
    return True
