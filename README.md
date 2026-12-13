# MinLife

MinLife is an interactive Pygame puzzle game about finding the smallest still life, oscillator, and spaceship in the Game of Life. The player places cells on an infinite logical grid and submits the pattern for scoring.

## Requirements

- Python 3.10 or newer
- Pygame

Install the dependency with:

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

On Windows, if `python` opens the Microsoft Store, use your Python launcher instead, for example:

```bash
py -3.13 main.py
```

The window opens at 1140 x 680 by default. It is resizable and maximizable; the logical game size stays 1140 x 680.

## How to play

1. Start in Level 1 and place cells by clicking the grid.
2. Click **Submit** to check the pattern against the level goal.
3. Use **Step** or **Play/Pause** to simulate the pattern.
4. Use **Reset** to return to the starting pattern, or **Clear** to remove all cells.
5. Switch between Levels 1-3 or the sandbox with the mode buttons.
6. Use **Hint (-15)** in a level to place a smallest known solution with a score penalty.
7. Open **Results** from the header to view the best score for each level and the total.

Presets are available only in sandbox mode. Clicking the grid during a run does not edit the pattern. Press Escape or close the window to quit.

## Controls

- **Click a grid cell**: toggle it on or off while editing.
- **Step**: advance one generation.
- **Play/Pause**: start or stop automatic simulation.
- **Reset**: restore the saved generation-zero pattern.
- **Clear**: empty the grid.
- **Speed slider**: change the simulation speed from 1 to 20 generations per second.
- **Submit**: score the current or starting pattern in level modes.
- **Hint (-15)**: place a smallest valid solution and apply the hint penalty.
- **Results**: show level scores and the total out of 300.

## Sound

All audio is generated in code at startup by `sound.py`; no audio files or extra libraries are used. If no audio device or mixer is available, the game runs silently.

- Every action has its own short retro effect: placing and removing cells, blocked actions, stepping, play/pause, reset, clear, mode and preset buttons, hints, wrong and correct answers, results, and Play Again.
- A quiet background music loop plays by default.
- **M**: mute or unmute everything, including while the results screen is open.
- **N**: turn only the background music on or off.

## Game rules

- A live cell with 2 or 3 live neighbours survives; otherwise it dies.
- A dead cell with exactly 3 live neighbours becomes live.
- All cells update at once.

## Levels and scoring

| Level | Goal | Par | Known smallest pattern |
|---|---|---:|---|
| 1 | Still life | 4 | block or tub |
| 2 | Oscillator | 3 | blinker |
| 3 | Spaceship | 5 | glider |

A correct answer starts at 100 points. Each extra cell costs 10 points, and each hint costs 15 points. Each level receives 1 to 3 stars, and the maximum total score is 300.

## Tests

Run all automated tests from the project folder:

```bash
python test_logic.py
python test_levels.py
python test_hint.py
```

## Project files

- `logic.py`: Game of Life rules and pattern classification.
- `levels.py`: level definitions and scoring rules.
- `hint.py`: smallest-solution search and fallback patterns.
- `sound.py`: generated sound effects and background music.
- `main.py`: Pygame window, drawing, input, gameplay, and results screen.
- `test_logic.py`: logic tests.
- `test_levels.py`: level and scoring tests.
- `test_hint.py`: hint search tests.
- `requirements.txt`: Python dependency list.
