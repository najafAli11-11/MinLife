from levels import (
    BASE_SCORE,
    EXTRA_CELL_PENALTY,
    HINT_PENALTY,
    LEVELS,
    LEVEL_MAX_CELLS,
    calculate_score,
    calculate_stars,
)
from logic import OSCILLATOR, SPACESHIP, STILL_LIFE

cases = [
    (4, 4, 0, 100, 3),
    (4, 4, 1, 85, 2),
    (6, 4, 0, 80, 2),
    (8, 4, 0, 60, 1),
    (20, 4, 0, 0, 1),
]

for cells_used, par, hints_used, expected_score, expected_stars in cases:
    assert calculate_score(cells_used, par, hints_used) == expected_score
    assert calculate_stars(cells_used, par, hints_used) == expected_stars

assert LEVEL_MAX_CELLS == 12
assert BASE_SCORE == 100
assert EXTRA_CELL_PENALTY == 10
assert HINT_PENALTY == 15

assert len(LEVELS) == 3
assert [level["par"] for level in LEVELS] == [4, 3, 5]
assert [level["id"] for level in LEVELS] == [1, 2, 3]
assert [level["name"] for level in LEVELS] == ["Still Life", "Oscillator", "Spaceship"]
assert [level["goal"] for level in LEVELS] == [STILL_LIFE, OSCILLATOR, SPACESHIP]
assert [level["max_cells"] for level in LEVELS] == [LEVEL_MAX_CELLS] * 3
assert LEVELS[0]["prompt"] == "Build a still life that never changes, using as few cells as possible."
assert LEVELS[1]["prompt"] == "Build an oscillator that alternates between two states, using as few cells as possible."
assert LEVELS[2]["prompt"] == "Build a spaceship that moves across the grid, using as few cells as possible."

assert sum(calculate_score(level["par"], level["par"], 0) for level in LEVELS) == 300

print("All level tests passed.")
