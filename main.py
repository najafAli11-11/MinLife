import ctypes
import sys

import pygame

import sound
from hint import HARDCODED, find_smallest
from levels import LEVELS, calculate_score, calculate_stars
from logic import NONE, detect, next_ages, step

WIDTH, HEIGHT = 1140, 680
HEADER_H = 70
GRID_W = 840
GRID_H = 560
PANEL_X = 840
PANEL_Y = HEADER_H
PANEL_W = 300
PANEL_H = 560
FOOTER_Y = 630
FOOTER_H = 50
COLS, ROWS = 30, 20
CELL = 28
FPS = 60
MAX_CELLS_SANDBOX = 60
SPEED = 5
MIN_SPEED = 1
MAX_SPEED = 20
MAX_AGE = 6
STEP_MS = 1000 // SPEED
PANEL_PADDING = 15
INNER_W = 270
SECTION_GAP = 12
BUTTON_W = 130
BUTTON_H = 36
BUTTON_GAP = 10
STATS_H = 80
BUTTON_GRID_H = BUTTON_H * 2 + BUTTON_GAP
CONTENT_H = 108
SLIDER_H = 8
SLIDER_LABEL_H = 34
SLIDER_SECTION_H = 48
LEGEND_SECTION_H = 34
LEGEND_H = 10
RESULT_W = 600
RESULT_H = 400
HEADER_BUTTON_W = 100

BG = (18, 20, 28)
PANEL = (26, 29, 42)
GRID_LINE = (35, 39, 54)
TEXT = (230, 232, 240)
MUTED = (138, 144, 166)
BUTTON = (42, 47, 69)
BUTTON_HOVER = (58, 65, 96)
ACCENT = (77, 226, 255)
OLD = (168, 85, 247)
SUCCESS = (91, 227, 125)
FAIL = (255, 107, 107)

PATTERNS = {
    "block": {(0, 0), (1, 0), (0, 1), (1, 1)},
    "tub": {(1, 0), (0, 1), (2, 1), (1, 2)},
    "blinker": {(0, 0), (1, 0), (2, 0)},
    "glider": {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)},
}
PRESET_NAMES = ["block", "tub", "blinker", "glider"]
PRESET_LABELS = {
    "block": "Block",
    "tub": "Tub",
    "blinker": "Blinker",
    "glider": "Glider",
}
MODE_BUTTONS = [
    ("level1", 1, "Level 1"),
    ("level2", 2, "Level 2"),
    ("level3", 3, "Level 3"),
    ("sandbox", "sandbox", "Sandbox"),
]

DEFAULT_MESSAGE = "Click cells to place them, then press Step or Play."

cells = set()
ages = {}
start_cells = set()
generation = 0
running = False
speed = SPEED
mode = 1
max_cells = LEVELS[0]["max_cells"]
best = {}
hints_used = {level["id"]: 0 for level in LEVELS}
solution_cache = {}
detected = NONE
solved_outline = False
results_open = False
results_shown = False
message = DEFAULT_MESSAGE
message_color = TEXT
last_step_time = 0


class Button:
    """A rounded button with enabled, hover, active and disabled states."""

    def __init__(self, rect, label, on_click):
        """Create a button with its rectangle, label and click action."""
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.enabled = True
        self.active = False

    def draw(self, surface, font, mouse_pos):
        """Draw the button using its current state."""
        if not self.enabled:
            fill, text_color = BUTTON, MUTED
        elif self.active:
            fill, text_color = ACCENT, BG
        elif self.rect.collidepoint(mouse_pos):
            fill, text_color = BUTTON_HOVER, TEXT
        else:
            fill, text_color = BUTTON, TEXT

        pygame.draw.rect(surface, fill, self.rect, border_radius=8)
        label = font.render(self.label, True, text_color)
        surface.blit(label, label.get_rect(center=self.rect.center))

    def handle_event(self, event):
        """Run the click action when the enabled button is left-clicked."""
        if not self.enabled:
            return
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        ):
            self.on_click()


class Slider:
    """A horizontal integer slider with a draggable handle."""

    def __init__(self, rect, min_value, max_value, value):
        """Create a slider with its track, value range and starting value."""
        self.rect = pygame.Rect(rect)
        self.min_value = min_value
        self.max_value = max_value
        self.value = value
        self.dragging = False

    def value_from_x(self, x):
        """Convert a pixel x position into a clamped integer value."""
        ratio = (x - self.rect.x) / self.rect.width
        value = self.min_value + round(ratio * (self.max_value - self.min_value))
        return max(self.min_value, min(self.max_value, value))

    def handle_event(self, event):
        """Update the slider value from drag mouse events."""
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        ):
            self.dragging = True
            self.value = self.value_from_x(event.pos[0])
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self.value = self.value_from_x(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False

    def draw(self, surface):
        """Draw the slider track, filled part and handle."""
        pygame.draw.rect(surface, BUTTON, self.rect)
        span = self.max_value - self.min_value
        ratio = 0 if span == 0 else (self.value - self.min_value) / span
        filled_width = round(ratio * self.rect.width)
        pygame.draw.rect(
            surface,
            ACCENT,
            (self.rect.x, self.rect.y, filled_width, self.rect.height),
        )
        handle_x = self.rect.x + filled_width
        pygame.draw.circle(surface, TEXT, (handle_x, self.rect.centery), 9)


def in_edit_mode():
    """Return True when the current cells can be edited."""
    return generation == 0 and not running


def current_level():
    """Return the current level data, or None in sandbox mode."""
    if not isinstance(mode, int):
        return None
    return LEVELS[mode - 1]


def current_config():
    """Return the configuration used for detection and submission."""
    return start_cells if generation > 0 else cells


def recompute_detected():
    """Update the detected pattern type for the current configuration."""
    global detected
    detected = detect(current_config())


def reset_ages():
    """Give every current cell an age of zero."""
    global ages
    ages = {cell: 0 for cell in cells}


def set_message(text, color=TEXT):
    """Set the footer message and colour."""
    global message, message_color
    message = text
    message_color = color


def cell_from_pixel(pos):
    """Return the grid cell under a pixel position, or None if outside."""
    mx, my = pos
    if not (0 <= mx < GRID_W and HEADER_H <= my < HEADER_H + GRID_H):
        return None

    cell = (mx // CELL, (my - HEADER_H) // CELL)
    if 0 <= cell[0] < COLS and 0 <= cell[1] < ROWS:
        return cell
    return None


def take_start_snapshot():
    """Remember the current cells as the generation-zero state."""
    global start_cells
    start_cells = set(cells)


def toggle_cell(pos):
    """Toggle a grid cell only while in edit mode."""
    global cells
    cell = cell_from_pixel(pos)
    if cell is None:
        return
    if not in_edit_mode():
        set_message("Press Reset to edit.", FAIL)
        sound.blocked()
        return

    if cell in cells:
        cells.remove(cell)
        reset_ages()
        recompute_detected()
        set_message(DEFAULT_MESSAGE, TEXT)
        sound.remove_cell()
    elif len(cells) >= max_cells:
        set_message(f"Limit reached ({max_cells} cells).", FAIL)
        sound.blocked()
    else:
        cells.add(cell)
        reset_ages()
        recompute_detected()
        set_message(DEFAULT_MESSAGE, TEXT)
        sound.place_cell()


def advance_generation():
    """Move the simulation forward by one generation."""
    global cells, ages, generation, running
    if not cells:
        return
    if generation == 0:
        take_start_snapshot()

    old_cells = set(cells)
    cells = step(cells)
    ages = next_ages(old_cells, cells, ages)
    generation += 1
    if not cells:
        running = False
        set_message("Pattern died out.", FAIL)
        sound.died_out()
    else:
        sound.step_tick(running)


def play_or_pause():
    """Start or stop automatic simulation."""
    global running, last_step_time
    if not cells:
        return
    if running:
        running = False
        sound.pause()
        return
    if generation == 0:
        take_start_snapshot()
    running = True
    last_step_time = pygame.time.get_ticks()
    sound.play()


def reset_cells():
    """Restore the cells saved when generation zero was left."""
    global cells, generation, running, solved_outline
    cells = set(start_cells)
    generation = 0
    running = False
    solved_outline = False
    reset_ages()
    recompute_detected()
    set_message(DEFAULT_MESSAGE, TEXT)
    sound.reset()


def clear_cells():
    """Remove all cells and return to an empty generation zero."""
    global cells, ages, start_cells, generation, running, solved_outline
    had_cells = bool(cells or start_cells)
    cells = set()
    ages = {}
    start_cells = set()
    generation = 0
    running = False
    solved_outline = False
    recompute_detected()
    set_message(DEFAULT_MESSAGE, TEXT)
    if had_cells:
        sound.clear()


def place_pattern(pattern):
    """Replace the cells with a centred copy of a preset pattern."""
    global cells, start_cells, generation, running
    width = max(x for x, _ in pattern) + 1
    height = max(y for _, y in pattern) + 1
    offset_x = COLS // 2 - width // 2
    offset_y = ROWS // 2 - height // 2
    cells = {(x + offset_x, y + offset_y) for x, y in pattern}
    start_cells = set(cells)
    generation = 0
    running = False
    reset_ages()
    recompute_detected()
    set_message(DEFAULT_MESSAGE, TEXT)


def preset_callback(pattern):
    """Return a click action that places one preset pattern."""
    def action():
        """Place the selected preset pattern."""
        place_pattern(pattern)
        sound.preset()

    return action


def use_hint():
    """Place a cached smallest solution and apply the hint penalty."""
    global running, hints_used, solution_cache, solved_outline
    level = current_level()
    if level is None:
        return

    running = False
    level_id = level["id"]
    goal = level["goal"]
    hints_used[level_id] += 1
    if goal not in solution_cache:
        try:
            solution_cache[goal] = find_smallest(goal)
        except Exception:
            solution_cache[goal] = set(HARDCODED[goal])

    solution = solution_cache[goal]
    place_pattern(solution)
    solved_outline = False
    set_message(
        f'Hint used (-15). Smallest {goal}: {len(solution)} cells. Press Submit to score it.',
        TEXT,
    )
    sound.hint()


def set_mode(new_mode):
    """Switch mode and clear the current puzzle state."""
    global mode, max_cells, cells, start_cells, ages, generation, running, solved_outline
    mode = new_mode
    if new_mode == "sandbox":
        max_cells = MAX_CELLS_SANDBOX
    else:
        max_cells = LEVELS[new_mode - 1]["max_cells"]
    running = False
    cells = set()
    start_cells = set()
    ages = {}
    generation = 0
    solved_outline = False
    set_message(DEFAULT_MESSAGE, TEXT)
    recompute_detected()


def mode_callback(new_mode):
    """Return a click action that switches to one mode."""
    def action():
        """Switch to the selected mode."""
        set_mode(new_mode)
        sound.select()

    return action


def open_results(automatic=False):
    """Open the results overlay and record automatic opening."""
    global results_open, results_shown
    results_open = True
    if automatic:
        results_shown = True
    sound.results(900 if automatic else 0)


def show_results():
    """Open the results overlay from the header button."""
    open_results(False)


def close_results():
    """Close the results overlay."""
    global results_open
    results_open = False
    sound.close()


def play_again():
    """Clear all progress and return to level one."""
    global best, hints_used, results_open, results_shown
    best = {}
    hints_used = {level["id"]: 0 for level in LEVELS}
    results_open = False
    results_shown = False
    set_mode(1)
    sound.play_again()


def submit_answer():
    """Check the current pattern against the goal and score a success."""
    global solved_outline
    level = current_level()
    if level is None:
        return

    config = current_config()
    found = detect(config)
    if not config:
        set_message("Place some cells first.", FAIL)
        sound.blocked()
        return

    if found != level["goal"]:
        set_message(f'Try again. Goal: {level["goal"]}. Detected: {found}.', FAIL)
        sound.wrong()
        return

    level_id = level["id"]
    used = len(config)
    hint_count = hints_used[level_id]
    score = calculate_score(used, level["par"], hint_count)
    stars = calculate_stars(used, level["par"], hint_count)
    entry = best.get(level_id)
    if entry is None or score > entry["score"]:
        best[level_id] = {"score": score, "stars": stars, "cells": used}

    hints_used[level_id] = 0
    solved_outline = True
    set_message(
        f'{level["name"]} found with {used} cells! Score {score}, stars: {stars}/3.',
        SUCCESS,
    )
    sound.correct(stars)
    if len(best) == len(LEVELS) and not results_shown:
        open_results(True)


def next_section_rect(stack, height):
    """Return the next panel section rectangle and advance the stack."""
    rect = pygame.Rect(PANEL_X + PANEL_PADDING, stack["y"], INNER_W, height)
    stack["y"] += height + SECTION_GAP
    return rect


def panel_button_rect(stack):
    """Return a button rectangle for the current panel row."""
    rect = next_section_rect(stack, BUTTON_H)
    rect.width = BUTTON_W
    return rect


def grid_rects(section):
    """Return four button rectangles inside a panel section."""
    x, y = section.x, section.y
    return [
        pygame.Rect(x, y, BUTTON_W, BUTTON_H),
        pygame.Rect(x + BUTTON_W + BUTTON_GAP, y, BUTTON_W, BUTTON_H),
        pygame.Rect(x, y + BUTTON_H + BUTTON_GAP, BUTTON_W, BUTTON_H),
        pygame.Rect(
            x + BUTTON_W + BUTTON_GAP,
            y + BUTTON_H + BUTTON_GAP,
            BUTTON_W,
            BUTTON_H,
        ),
    ]


def button_grid_rects(stack):
    """Return the next panel button grid and advance the stack."""
    return grid_rects(next_section_rect(stack, BUTTON_GRID_H))


def make_buttons():
    """Create all mode, preset, control, action and result buttons."""
    stack = {"y": PANEL_Y + PANEL_PADDING}
    mode_rects = button_grid_rects(stack)
    content_rect = next_section_rect(stack, CONTENT_H)
    preset_rects = grid_rects(content_rect)
    next_section_rect(stack, STATS_H)
    control_rects = button_grid_rects(stack)
    next_section_rect(stack, SLIDER_SECTION_H)
    submit_rect = panel_button_rect(stack)
    hint_rect = submit_rect.copy()
    hint_rect.x += BUTTON_W + BUTTON_GAP

    buttons = {}
    for (key, value, label), rect in zip(MODE_BUTTONS, mode_rects):
        buttons[key] = Button(rect, label, mode_callback(value))
    for name, rect in zip(PRESET_NAMES, preset_rects):
        buttons[name] = Button(rect, PRESET_LABELS[name], preset_callback(PATTERNS[name]))

    control_callbacks = [advance_generation, play_or_pause, reset_cells, clear_cells]
    control_labels = ["Step", "Play", "Reset", "Clear"]
    control_names = ["step", "play", "reset", "clear"]
    for name, rect, label, callback in zip(
        control_names, control_rects, control_labels, control_callbacks
    ):
        buttons[name] = Button(rect, label, callback)

    buttons["submit"] = Button(submit_rect, "Submit", submit_answer)
    buttons["hint"] = Button(hint_rect, "Hint (-15)", use_hint)
    header_rect = pygame.Rect(
        WIDTH - PANEL_PADDING - HEADER_BUTTON_W,
        (HEADER_H - BUTTON_H) // 2,
        HEADER_BUTTON_W,
        BUTTON_H,
    )
    buttons["results"] = Button(header_rect, "Results", show_results)

    card = pygame.Rect(
        (WIDTH - RESULT_W) // 2,
        (HEIGHT - RESULT_H) // 2,
        RESULT_W,
        RESULT_H,
    )
    close_x = card.centerx - BUTTON_W - BUTTON_GAP // 2
    again_x = card.centerx + BUTTON_GAP // 2
    button_y = card.bottom - BUTTON_H - 24
    buttons["close"] = Button(
        pygame.Rect(close_x, button_y, BUTTON_W, BUTTON_H), "Close", close_results
    )
    buttons["play_again"] = Button(
        pygame.Rect(again_x, button_y, BUTTON_W, BUTTON_H), "Play Again", play_again
    )
    return buttons


def make_slider():
    """Create the simulation speed slider below the control buttons."""
    stack = {"y": PANEL_Y + PANEL_PADDING}
    button_grid_rects(stack)
    next_section_rect(stack, CONTENT_H)
    next_section_rect(stack, STATS_H)
    button_grid_rects(stack)
    section = next_section_rect(stack, SLIDER_SECTION_H)
    track = pygame.Rect(section.x, section.y + SLIDER_LABEL_H, INNER_W, SLIDER_H)
    return Slider(track, MIN_SPEED, MAX_SPEED, speed)


def update_buttons(buttons):
    """Enable buttons that are valid in the current state."""
    for key, value, _ in MODE_BUTTONS:
        buttons[key].active = mode == value
        buttons[key].enabled = True
    for name in PRESET_NAMES:
        buttons[name].enabled = mode == "sandbox" and in_edit_mode()
    buttons["play"].enabled = bool(cells)
    buttons["reset"].enabled = generation != 0
    buttons["submit"].enabled = mode != "sandbox"
    buttons["hint"].enabled = mode != "sandbox"
    buttons["results"].enabled = True
    buttons["close"].enabled = True
    buttons["play_again"].enabled = True


def update_button_labels(buttons):
    """Keep the Play/Pause button label in sync with the running state."""
    buttons["play"].label = "Pause" if running else "Play"


def handle_events(buttons, slider=None):
    """Process one frame of window and input events."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            sound.toggle_mute()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_n:
            sound.toggle_music()
        if results_open:
            for name in ("close", "play_again"):
                if name in buttons:
                    buttons[name].handle_event(event)
            continue
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return False
        if slider is not None:
            slider.handle_event(event)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, button in buttons.items():
                if name in ("close", "play_again"):
                    continue
                button.handle_event(event)
            if event.pos[0] < GRID_W:
                toggle_cell(event.pos)
    return True


def update_simulation():
    """Advance automatic simulation at the current speed."""
    global last_step_time
    if not running:
        return
    now = pygame.time.get_ticks()
    if now - last_step_time >= 1000 // speed:
        advance_generation()
        last_step_time = now


def create_fonts():
    """Return the fonts used by the game window."""
    return {
        "title": pygame.font.SysFont("segoeui,arial,helvetica", 34, bold=True),
        "heading": pygame.font.SysFont("segoeui,arial,helvetica", 20, bold=True),
        "body": pygame.font.SysFont("segoeui,arial,helvetica", 18),
        "small": pygame.font.SysFont("segoeui,arial,helvetica", 15),
    }


def blend_colors(t):
    """Blend ACCENT to OLD by the fraction t."""
    return tuple(round(start + (end - start) * t) for start, end in zip(ACCENT, OLD))


def age_color(age):
    """Return the display colour for a cell age."""
    return blend_colors(min(age, MAX_AGE) / MAX_AGE)


def wrap_text(text, font, max_width):
    """Return the text split into lines that fit the width."""
    lines = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and font.size(candidate)[0] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_grid(surface):
    """Draw the grid lines inside the grid area."""
    for x in range(0, GRID_W + 1, CELL):
        pygame.draw.line(surface, GRID_LINE, (x, HEADER_H), (x, HEADER_H + GRID_H))
    for y in range(HEADER_H, HEADER_H + GRID_H + 1, CELL):
        pygame.draw.line(surface, GRID_LINE, (0, y), (GRID_W, y))


def draw_cells(surface):
    """Draw live cells that are inside the viewport."""
    for cell in cells:
        x, y = cell
        if 0 <= x < COLS and 0 <= y < ROWS:
            pygame.draw.rect(
                surface,
                age_color(ages.get(cell, 0)),
                (x * CELL + 1, HEADER_H + y * CELL + 1, CELL - 2, CELL - 2),
            )
            if solved_outline:
                pygame.draw.rect(
                    surface,
                    SUCCESS,
                    (x * CELL, HEADER_H + y * CELL, CELL, CELL),
                    2,
                )


def draw_hover(surface, mouse_pos):
    """Draw the edit-mode outline under the mouse."""
    if not in_edit_mode():
        return
    cell = cell_from_pixel(mouse_pos)
    if cell is None:
        return
    x, y = cell
    pygame.draw.rect(
        surface,
        MUTED,
        (x * CELL, HEADER_H + y * CELL, CELL, CELL),
        2,
    )


def draw_header(surface, fonts, buttons, mouse_pos):
    """Draw the title and Results button in the header."""
    title = fonts["title"].render("MinLife", True, TEXT)
    surface.blit(title, title.get_rect(x=20, centery=HEADER_H // 2))
    if "results" in buttons:
        buttons["results"].draw(surface, fonts["body"], mouse_pos)


def draw_gradient(surface, rect):
    """Draw the age legend gradient inside a rectangle."""
    for offset in range(rect.width):
        fraction = offset / max(1, rect.width - 1)
        pygame.draw.line(
            surface,
            blend_colors(fraction),
            (rect.x + offset, rect.y),
            (rect.x + offset, rect.y + rect.height - 1),
        )


def draw_goal_card(surface, fonts, rect):
    """Draw the current level name, prompt and par value."""
    level = current_level()
    if level is None:
        return
    heading = fonts["heading"].render(
        f'Level {level["id"]}: {level["name"]}', True, TEXT
    )
    surface.blit(heading, (rect.x, rect.y))
    lines = wrap_text(level["prompt"], fonts["small"], rect.width)
    line_y = rect.y + fonts["heading"].get_height() + 2
    for line in lines:
        text = fonts["small"].render(line, True, MUTED)
        surface.blit(text, (rect.x, line_y))
        line_y += fonts["small"].get_height()
    par = fonts["body"].render(f'Par: {level["par"]} cells', True, ACCENT)
    surface.blit(par, (rect.x, line_y + 2))


def draw_panel(surface, fonts, buttons, mouse_pos, slider=None):
    """Draw the side-panel sections and controls."""
    pygame.draw.rect(surface, PANEL, (PANEL_X, PANEL_Y, PANEL_W, PANEL_H))
    stack = {"y": PANEL_Y + PANEL_PADDING}
    button_grid_rects(stack)
    content_rect = next_section_rect(stack, CONTENT_H)
    stats = next_section_rect(stack, STATS_H)
    control_rects = button_grid_rects(stack)
    slider_section = next_section_rect(stack, SLIDER_SECTION_H)
    panel_button_rect(stack)
    legend_section = next_section_rect(stack, LEGEND_SECTION_H)

    for key, _, _ in MODE_BUTTONS:
        if key in buttons:
            buttons[key].draw(surface, fonts["body"], mouse_pos)

    if mode == "sandbox":
        for name in PRESET_NAMES:
            if name in buttons:
                buttons[name].draw(surface, fonts["body"], mouse_pos)
    else:
        draw_goal_card(surface, fonts, content_rect)

    level = current_level()
    used = len(cells) if in_edit_mode() else len(start_cells)
    lines = [
        (f"Generation: {generation}", TEXT),
        (f"Cells: {used} / {max_cells}", TEXT),
    ]
    detected_color = SUCCESS if level and detected == level["goal"] else TEXT
    lines.append((f"Detected: {detected}", detected_color))
    if level is not None:
        lines.append((f'Hints used: {hints_used[level["id"]]}', TEXT))
    for index, (text, color) in enumerate(lines):
        surface.blit(fonts["body"].render(text, True, color), (stats.x, stats.y + index * 20))

    for name in ("step", "play", "reset", "clear"):
        if name in buttons:
            buttons[name].draw(surface, fonts["body"], mouse_pos)

    speed_text = fonts["body"].render(f"Speed: {speed} gen/s", True, TEXT)
    surface.blit(speed_text, (slider_section.x, slider_section.y))
    if slider is not None:
        slider.draw(surface)

    if mode != "sandbox":
        for name in ("submit", "hint"):
            if name in buttons:
                buttons[name].draw(surface, fonts["body"], mouse_pos)

    legend_rect = pygame.Rect(legend_section.x, legend_section.y, INNER_W, LEGEND_H)
    draw_gradient(surface, legend_rect)
    newborn = fonts["small"].render("newborn", True, MUTED)
    older = fonts["small"].render("older", True, MUTED)
    surface.blit(newborn, (legend_rect.x, legend_rect.bottom + 4))
    surface.blit(older, (legend_rect.right - older.get_width(), legend_rect.bottom + 4))


def draw_footer(surface, fonts):
    """Draw the current footer message."""
    text = fonts["body"].render(message, True, message_color)
    surface.blit(text, text.get_rect(x=20, centery=FOOTER_Y + FOOTER_H // 2))


def draw_results(surface, fonts, buttons, mouse_pos):
    """Draw the dimmed results overlay and score card."""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))

    card = pygame.Rect(
        (WIDTH - RESULT_W) // 2,
        (HEIGHT - RESULT_H) // 2,
        RESULT_W,
        RESULT_H,
    )
    pygame.draw.rect(surface, PANEL, card, border_radius=8)
    title = fonts["heading"].render("Results", True, TEXT)
    surface.blit(title, (card.x + 30, card.y + 25))

    for index, level in enumerate(LEVELS):
        entry = best.get(level["id"])
        if entry is None:
            detail = "-"
        else:
            detail = (
                f'{entry["cells"]} cells, score {entry["score"]}, '
                f'stars {entry["stars"]}/3'
            )
        row = fonts["body"].render(f'{level["name"]}: {detail}', True, TEXT)
        surface.blit(row, (card.x + 30, card.y + 80 + index * 50))

    total = sum(entry["score"] for entry in best.values())
    total_text = fonts["heading"].render(f"Total: {total} / 300", True, ACCENT)
    surface.blit(total_text, (card.x + 30, card.y + 250))

    for name in ("close", "play_again"):
        if name in buttons:
            buttons[name].draw(surface, fonts["body"], mouse_pos)


def draw(surface, fonts, buttons, mouse_pos, slider=None):
    """Draw one complete game window frame."""
    surface.fill(BG)
    draw_grid(surface)
    draw_cells(surface)
    draw_hover(surface, mouse_pos)
    draw_header(surface, fonts, buttons, mouse_pos)
    draw_panel(surface, fonts, buttons, mouse_pos, slider)
    draw_footer(surface, fonts)
    if results_open:
        draw_results(surface, fonts, buttons, mouse_pos)
    pygame.display.flip()


def main():
    """Run the Pygame event loop."""
    global last_step_time, speed
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    pygame.init()
    sound.init()
    surface = pygame.display.set_mode(
        (WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE
    )
    pygame.display.set_caption("MinLife")
    clock = pygame.time.Clock()
    fonts = create_fonts()
    buttons = make_buttons()
    slider = make_slider()
    last_step_time = pygame.time.get_ticks()
    window_open = True

    while window_open:
        mouse_pos = pygame.mouse.get_pos()
        update_buttons(buttons)
        update_button_labels(buttons)
        window_open = handle_events(buttons, slider)
        if not window_open:
            break
        speed = slider.value
        update_simulation()
        sound.update()
        draw(surface, fonts, buttons, mouse_pos, slider)
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
