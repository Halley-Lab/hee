def solve(inp):
    """Fill the tray in order, favoring parts that can share sweeps."""
    side = inp["side"]
    orders = [set() for _ in range(side * side)]
    for i, order in enumerate(inp["orders"]):
        for part in order:
            orders[part].add(i)

    rows = [set() for _ in range(side)]
    cols = [set() for _ in range(side)]
    left = list(range(side * side))
    layout = [0] * len(left)
    for cell in range(len(layout)):
        r, c = divmod(cell, side)
        nearby = rows[r] | cols[c]
        chosen = max(left, key=lambda part: len(orders[part] & nearby))
        left.remove(chosen)
        layout[chosen] = cell
        rows[r].update(orders[chosen])
        cols[c].update(orders[chosen])
    return layout
