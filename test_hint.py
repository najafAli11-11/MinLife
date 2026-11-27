from hint import canonical, find_smallest, shapes_by_size
from logic import OSCILLATOR, SPACESHIP, STILL_LIFE, detect

shapes = shapes_by_size(5)
assert [len(shapes[n]) for n in range(1, 6)] == [1, 2, 5, 22, 94]

horizontal = {(0, 0), (1, 0), (2, 0)}
vertical = {(1, 0), (1, 1), (1, 2)}
assert canonical(horizontal) == canonical(vertical)

block = {(0, 0), (1, 0), (0, 1), (1, 1)}
tub = {(1, 0), (0, 1), (2, 1), (1, 2)}
assert canonical(block) != canonical(tub)

expected_sizes = [STILL_LIFE, OSCILLATOR, SPACESHIP]
actual_sizes = [4, 3, 5]
for goal, expected_size in zip(expected_sizes, actual_sizes):
    solution = find_smallest(goal)
    assert len(solution) == expected_size
    assert detect(solution) == goal

print("All hint tests passed.")
