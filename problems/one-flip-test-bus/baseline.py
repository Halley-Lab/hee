from itertools import product


def solve(inp):
    """Commit two flips at a time, breaking ties by distance to the next requests."""
    scripts = inp["scripts"]
    wires = range(inp["wires"])
    pos = [0] * len(scripts)
    bus = 0
    flips = []
    for left in range(inp["ticks"] - 2, -1, -2):
        best = None
        for a, b in product(wires, repeat=2):
            first = bus ^ (1 << a)
            second = first ^ (1 << b)
            # A high wire needs at least one more flip before shutdown.
            if bin(second).count("1") > left:
                continue
            advanced = []
            distance = 0
            for script, j in zip(scripts, pos):
                for word in (first, second):
                    if j < len(script):
                        mask, value = script[j]
                        if word & mask == value:
                            j += 1
                advanced.append(j)
                if j < len(script):
                    mask, value = script[j]
                    distance += bin((second & mask) ^ value).count("1")
            key = (sum(advanced), -distance)
            if best is None or key > best:
                best = key
                chosen = (a, b)
                next_bus, next_pos = second, advanced
        flips.extend(chosen)
        bus, pos = next_bus, next_pos
    return flips
