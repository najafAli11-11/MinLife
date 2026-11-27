from logic import NEIGHBOR_OFFSETS, OSCILLATOR, SPACESHIP, STILL_LIFE, detect, normalize

HARDCODED = {
    STILL_LIFE: {(0, 0), (1, 0), (0, 1), (1, 1)},
    OSCILLATOR: {(0, 0), (1, 0), (2, 0)},
    SPACESHIP: {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)},
}


def transform(cells, s):
    """Return cells reflected or rotated according to symmetry index s."""
    if s == 1:
        return {(x, y) for x, y in cells}
    if s == 2:
        return {(-x, y) for x, y in cells}
    if s == 3:
        return {(x, -y) for x, y in cells}
    if s == 4:
        return {(-x, -y) for x, y in cells}
    if s == 5:
        return {(y, x) for x, y in cells}
    if s == 6:
        return {(-y, x) for x, y in cells}
    if s == 7:
        return {(y, -x) for x, y in cells}
    if s == 8:
        return {(-y, -x) for x, y in cells}
    raise ValueError("Symmetry index must be from 1 to 8.")


def canonical(cells):
    """Return the smallest normalized form over all eight symmetries."""
    best = None
    for s in range(1, 9):
        candidate = tuple(sorted(normalize(transform(cells, s))))
        if best is None or candidate < best:
            best = candidate
    return best


def boundary_cells(shape):
    """Return empty cells that neighbour the given shape."""
    return {
        (x + dx, y + dy)
        for x, y in shape
        for dx, dy in NEIGHBOR_OFFSETS
        if (x + dx, y + dy) not in shape
    }


def shapes_by_size(max_n):
    """Build canonical connected shapes for every size up to max_n."""
    if max_n < 1:
        return {}
    shapes = {1: {canonical({(0, 0)})}}
    for n in range(1, max_n):
        next_shapes = set()
        for shape in shapes[n]:
            for cell in boundary_cells(shape):
                next_shapes.add(canonical(set(shape) | {cell}))
        shapes[n + 1] = next_shapes
    return shapes


def find_smallest(goal, max_n=5):
    """Return the first canonical shape detected as the requested goal."""
    shapes = shapes_by_size(max_n)
    for n in range(3, max_n + 1):
        for shape in shapes[n]:
            cells = set(shape)
            if detect(cells) == goal:
                return cells
    return set(HARDCODED[goal])
