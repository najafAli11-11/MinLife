from logic import OSCILLATOR, SPACESHIP, STILL_LIFE

LEVEL_MAX_CELLS = 12
BASE_SCORE = 100
EXTRA_CELL_PENALTY = 10
HINT_PENALTY = 15

LEVELS = [
    {
        "id": 1,
        "name": "Still Life",
        "goal": STILL_LIFE,
        "par": 4,
        "max_cells": LEVEL_MAX_CELLS,
        "prompt": "Build a still life that never changes, using as few cells as possible.",
    },
    {
        "id": 2,
        "name": "Oscillator",
        "goal": OSCILLATOR,
        "par": 3,
        "max_cells": LEVEL_MAX_CELLS,
        "prompt": "Build an oscillator that alternates between two states, using as few cells as possible.",
    },
    {
        "id": 3,
        "name": "Spaceship",
        "goal": SPACESHIP,
        "par": 5,
        "max_cells": LEVEL_MAX_CELLS,
        "prompt": "Build a spaceship that moves across the grid, using as few cells as possible.",
    },
]


def calculate_score(cells_used, par, hints_used):
    """Return the score for a successful submission."""
    return max(
        0,
        BASE_SCORE
        - EXTRA_CELL_PENALTY * max(0, cells_used - par)
        - HINT_PENALTY * hints_used,
    )


def calculate_stars(cells_used, par, hints_used):
    """Return the star rating for a successful submission."""
    if cells_used == par and hints_used == 0:
        return 3
    if calculate_score(cells_used, par, hints_used) >= 70:
        return 2
    return 1
