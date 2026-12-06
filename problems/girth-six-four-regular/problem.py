from hee.primitives.graphs import Graph

FORMALIZER = "@XIOQIGE"
# AI-assisted formalization: report the actual harness, model and reasoning setting.
HARNESS = "deepseek-harness"
MODEL = "deepseek-flash"
REASONING_EFFORT = "unavailable"
CLAIM = "exists"


def domain(g: Graph) -> bool:
    return g.n <= 40


def check(g: Graph) -> bool:
    return (
        g.n == 40
        and g.is_regular
        and g.max_degree == 4
        and g.girth >= 6
        and not g.is_bipartite
        and g.independence_number >= 15
    )
