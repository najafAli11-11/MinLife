from logic import (
    G,
    NONE,
    OSCILLATOR,
    SPACESHIP,
    STILL_LIFE,
    classify,
    detect,
    normalize,
    simulate,
    step,
)

block = {(0, 0), (1, 0), (0, 1), (1, 1)}
tub = {(1, 0), (0, 1), (2, 1), (1, 2)}
blinker = {(0, 0), (1, 0), (2, 0)}
glider = {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}
l_tromino = {(0, 0), (1, 0), (0, 1)}

blinker_before = set(blinker)
assert step(blinker) == {(1, -1), (1, 0), (1, 1)}
assert blinker == blinker_before

block_before = set(block)
assert step(block) == block
assert block == block_before

glider_before = set(glider)
glider_history = simulate(glider)
assert glider_history[4] == {(2, 1), (3, 2), (1, 3), (2, 3), (3, 3)}
assert glider == glider_before
assert G == 4
assert len(glider_history) == G + 1

assert classify(simulate(block)) == STILL_LIFE
assert classify(simulate(tub)) == STILL_LIFE
assert classify(simulate(blinker)) == OSCILLATOR
assert classify(glider_history) == SPACESHIP

assert detect(block) == STILL_LIFE
assert detect(tub) == STILL_LIFE
assert detect(blinker) == OSCILLATOR
assert detect(glider) == SPACESHIP

assert detect(set()) == NONE
assert simulate({(0, 0)}) == [{(0, 0)}, set()]
assert detect({(0, 0)}) == NONE
assert detect({(0, 0), (1, 0)}) == NONE
assert detect(l_tromino) == NONE
assert classify(simulate(l_tromino)) == NONE

assert normalize({(5, 7), (6, 7)}) == {(0, 0), (1, 0)}
assert normalize(set()) == set()

print("All logic tests passed.")
