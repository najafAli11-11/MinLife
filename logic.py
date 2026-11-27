from collections import Counter

G = 4
STILL_LIFE = "still life"
OSCILLATOR = "oscillator"
SPACESHIP = "spaceship"
NONE = "none"

NEIGHBOR_OFFSETS = tuple(
    (dx, dy)
    for dx in (-1, 0, 1)
    for dy in (-1, 0, 1)
    if (dx, dy) != (0, 0)
)


def step(cells):
    """Return the next generation without modifying the input."""
    counts = Counter()
    for x, y in cells:
        for dx, dy in NEIGHBOR_OFFSETS:
            counts[(x + dx, y + dy)] += 1

    return {
        cell
        for cell, neighbours in counts.items()
        if neighbours == 3 or (neighbours == 2 and cell in cells)
    }


def next_ages(old_cells, new_cells, ages):
    """Return ages for the new generation without modifying the old ages."""
    return {
        cell: ages[cell] + 1 if cell in old_cells else 0
        for cell in new_cells
    }


def simulate(cells, g=G):
    """Return a history of up to g generations from the given cells."""
    history = [set(cells)]
    for _ in range(g):
        next_cells = step(history[-1])
        history.append(next_cells)
        if not next_cells:
            break
    return history


def normalize(cells):
    """Return cells shifted so the smallest x and y are both zero."""
    if not cells:
        return set()

    min_x = min(x for x, _ in cells)
    min_y = min(y for _, y in cells)
    return {(x - min_x, y - min_y) for x, y in cells}


def classify(history):
    """Return the pattern type found in a generation history."""
    if not history or not history[0]:
        return NONE

    if len(history) > 1 and history[1] == history[0]:
        return STILL_LIFE

    if len(history) > 2 and history[1] != history[0] and history[2] == history[0]:
        return OSCILLATOR

    start = normalize(history[0])
    for cells in history[1:]:
        if cells and cells != history[0] and normalize(cells) == start:
            return SPACESHIP

    return NONE


def detect(cells, g=G):
    """Return the classified type of a configuration after simulation."""
    return classify(simulate(cells, g))
