from hee.primitives.sequences import IntSet

FORMALIZER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "codex"
MODEL = "gpt-6.2-astra"
REASONING_EFFORT = "high"
CLAIM = "exists"


def domain(marks: IntSet) -> bool:
    return marks.size <= 14 and marks.max_val < 31


def check(marks: IntSet) -> bool:
    for failed in marks.elements:
        working = set(marks.elements) - {failed}
        for stride in range(1, 31):
            if not any((x + stride) % 31 in working and (x + 3 * stride) % 31 in working for x in working):
                return False
    return True
