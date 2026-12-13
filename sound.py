"""Generated retro-arcade audio for MinLife.

Every sound is synthesised at startup with the standard library and cached.
If the mixer or an audio device is unavailable the game runs silently.
"""

import math
import random
from array import array

import pygame

SAMPLE_RATE = 44100
MUSIC_VOLUME = 0.6
STEP_MIN_INTERVAL = 80

_ready = False
_muted = False
_music_on = True
_music_channel = None
_sounds = {}
_scheduled = []
_last_step_ms = 0


def _audio_channels():
    """Return the mixer channel count, defaulting to mono."""
    info = pygame.mixer.get_init()
    return info[2] if info else 1


def _to_sound(samples):
    """Convert float samples in [-1, 1] into a mixer Sound."""
    channels = _audio_channels()
    frames = array("h")
    for value in samples:
        sample = int(max(-1.0, min(1.0, value)) * 32767)
        for _ in range(channels):
            frames.append(sample)
    return pygame.mixer.Sound(buffer=frames.tobytes())


def _wave(kind, phase):
    """Return one waveform sample for the given phase."""
    if kind == "triangle":
        return 2.0 / math.pi * math.asin(math.sin(phase))
    if kind == "square":
        return 0.6 if math.sin(phase) >= 0 else -0.6
    return math.sin(phase)


def _tone(start_freq, duration, volume=0.3, kind="sine", end_freq=None,
          attack=0.006, release=0.04):
    """Return a soft tone with an optional pitch glide and envelope."""
    total = max(1, int(SAMPLE_RATE * duration))
    attack_n = max(1, int(SAMPLE_RATE * attack))
    release_n = max(1, min(int(SAMPLE_RATE * release), total // 2))
    samples = []
    phase = 0.0
    for i in range(total):
        t = i / total
        freq = start_freq if end_freq is None else start_freq + (end_freq - start_freq) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        if i < attack_n:
            env = i / attack_n
        elif i > total - release_n:
            env = max(0.0, (total - i) / release_n)
        else:
            env = 1.0
        samples.append(_wave(kind, phase) * env * volume)
    return samples


def _silence(duration):
    """Return a block of silence with the given duration."""
    return [0.0] * int(SAMPLE_RATE * duration)


def _sequence(*parts):
    """Join sample blocks one after another."""
    result = []
    for part in parts:
        result.extend(part)
    return result


def _add_note(buffer, start, freq, duration, volume, kind="sine",
              attack=0.01, release=0.2):
    """Add one note into a shared buffer at a start time in seconds."""
    offset = int(start * SAMPLE_RATE)
    tone = _tone(freq, duration, volume, kind, attack=attack, release=release)
    for i, value in enumerate(tone):
        index = offset + i
        if 0 <= index < len(buffer):
            buffer[index] += value


def _swoosh():
    """Return a soft noise sweep for clearing the grid."""
    total = int(SAMPLE_RATE * 0.28)
    samples = []
    for i in range(total):
        t = i / total
        env = math.sin(math.pi * t) ** 2
        noise = random.uniform(-1.0, 1.0)
        tone = math.sin(2.0 * math.pi * (900 - 600 * t) * i / SAMPLE_RATE)
        samples.append((noise * 0.35 + tone * 0.65) * env * 0.10)
    return samples


def _sparkle():
    """Return a quick rising shimmer for hints."""
    notes = [1046.5, 1318.5, 1568.0, 2093.0]
    parts = []
    for freq in notes:
        parts.append(_tone(freq, 0.06, 0.10, "sine", release=0.03))
        parts.append(_silence(0.015))
    parts.append(_tone(1568.0, 0.18, 0.08, "sine", release=0.12))
    return _sequence(*parts)


def _build_music():
    """Return a quiet eight-second loopable background track."""
    buffer = [0.0] * int(SAMPLE_RATE * 8.0)
    chords = [
        [261.63, 329.63, 392.00],
        [220.00, 261.63, 329.63],
        [174.61, 220.00, 261.63],
        [196.00, 246.94, 293.66],
    ]
    for index, notes in enumerate(chords):
        for note in notes:
            _add_note(buffer, index * 2.0, note, 1.9, 0.04,
                      attack=0.2, release=0.6)
    melody = [
        523.25, 659.25, 783.99, 659.25,
        440.00, 523.25, 659.25, 523.25,
        349.23, 440.00, 523.25, 440.00,
        392.00, 493.88, 587.33, 493.88,
    ]
    for index, freq in enumerate(melody):
        _add_note(buffer, index * 0.5, freq, 0.45, 0.025,
                  kind="triangle", attack=0.02, release=0.3)
    return _to_sound(buffer)


def _build_sounds():
    """Return every generated effect keyed by event name."""
    sounds = {}
    sounds["place"] = _to_sound(
        _tone(520, 0.09, 0.22, "triangle", end_freq=760, release=0.05)
    )
    sounds["remove"] = _to_sound(
        _tone(300, 0.09, 0.18, "triangle", end_freq=200, release=0.05)
    )
    sounds["blocked"] = _to_sound(_sequence(
        _tone(120, 0.07, 0.10, "square", release=0.02),
        _silence(0.02),
        _tone(110, 0.08, 0.10, "square", release=0.03),
    ))
    sounds["tick"] = _to_sound(_tone(880, 0.035, 0.12, "sine", release=0.015))
    sounds["tick_quiet"] = _to_sound(_tone(880, 0.03, 0.05, "sine", release=0.012))
    sounds["died"] = _to_sound(
        _tone(440, 0.45, 0.16, "triangle", end_freq=150, release=0.12)
    )
    sounds["play"] = _to_sound(_sequence(
        _tone(440, 0.09, 0.16, "triangle", release=0.03),
        _silence(0.02),
        _tone(660, 0.12, 0.16, "triangle", release=0.05),
    ))
    sounds["pause"] = _to_sound(_sequence(
        _tone(660, 0.09, 0.16, "triangle", release=0.03),
        _silence(0.02),
        _tone(440, 0.12, 0.16, "triangle", release=0.05),
    ))
    sounds["reset"] = _to_sound(
        _tone(900, 0.22, 0.14, "triangle", end_freq=280, release=0.06)
    )
    sounds["clear"] = _to_sound(_swoosh())
    sounds["select"] = _to_sound(_sequence(
        _tone(520, 0.07, 0.13, "sine", release=0.02),
        _tone(680, 0.09, 0.13, "sine", release=0.04),
    ))
    sounds["preset"] = _to_sound(_sequence(
        _tone(523.25, 0.07, 0.14, "triangle", release=0.03),
        _tone(659.25, 0.07, 0.14, "triangle", release=0.03),
        _tone(783.99, 0.10, 0.14, "triangle", release=0.05),
    ))
    sounds["hint"] = _to_sound(_sparkle())
    sounds["wrong"] = _to_sound(_sequence(
        _tone(392, 0.14, 0.13, "sine", release=0.05),
        _silence(0.02),
        _tone(330, 0.20, 0.13, "sine", release=0.08),
    ))
    sounds["correct_1"] = _to_sound(
        _tone(523.25, 0.22, 0.16, "triangle", release=0.10)
    )
    sounds["correct_2"] = _to_sound(_sequence(
        _tone(523.25, 0.14, 0.16, "triangle", release=0.05),
        _tone(659.25, 0.22, 0.16, "triangle", release=0.10),
    ))
    sounds["correct_3"] = _to_sound(_sequence(
        _tone(523.25, 0.13, 0.16, "triangle", release=0.05),
        _tone(659.25, 0.13, 0.16, "triangle", release=0.05),
        _tone(783.99, 0.26, 0.16, "triangle", release=0.12),
    ))
    sounds["fanfare"] = _to_sound(_sequence(
        _tone(392.00, 0.13, 0.14, "triangle", release=0.04),
        _tone(523.25, 0.13, 0.14, "triangle", release=0.04),
        _tone(659.25, 0.13, 0.14, "triangle", release=0.04),
        _tone(783.99, 0.32, 0.15, "triangle", release=0.15),
    ))
    sounds["close"] = _to_sound(_tone(600, 0.05, 0.12, "sine", release=0.03))
    sounds["again"] = _to_sound(_sequence(
        _tone(392.00, 0.09, 0.14, "triangle", release=0.03),
        _tone(523.25, 0.09, 0.14, "triangle", release=0.03),
        _tone(659.25, 0.09, 0.14, "triangle", release=0.03),
        _tone(783.99, 0.20, 0.15, "triangle", release=0.10),
    ))
    return sounds


def _start_music():
    """Start the looping music on its reserved channel."""
    if _music_channel is None:
        return
    _music_channel.set_volume(MUSIC_VOLUME)
    _music_channel.play(_sounds["music"], loops=-1)


def _resume_music():
    """Resume the music, restarting it if the channel is idle."""
    if _music_channel is None:
        return
    if _music_channel.get_busy():
        _music_channel.unpause()
    else:
        _start_music()


def _play(name):
    """Play a cached sound unless audio is unavailable or muted."""
    if not _ready or _muted:
        return
    sound = _sounds.get(name)
    if sound is not None:
        sound.play()


def init():
    """Initialise the mixer and cache every generated sound."""
    global _ready, _music_channel, _sounds
    try:
        if pygame.mixer.get_init() is None:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
        info = pygame.mixer.get_init()
        if info is None:
            return
        if info[1] != -16:
            pygame.mixer.quit()
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
        pygame.mixer.set_num_channels(16)
        _sounds = _build_sounds()
        _sounds["music"] = _build_music()
        _music_channel = pygame.mixer.Channel(0)
        _ready = True
        if _music_on:
            _start_music()
    except Exception:
        _ready = False
        _sounds = {}
        _music_channel = None


def toggle_mute():
    """Mute or unmute every sound, including the music."""
    global _muted
    _muted = not _muted
    if not _ready:
        return
    if _muted:
        pygame.mixer.stop()
    elif _music_on:
        _resume_music()


def toggle_music():
    """Turn only the background music on or off."""
    global _music_on
    _music_on = not _music_on
    if not _ready or _music_channel is None:
        return
    if _music_on and not _muted:
        _resume_music()
    else:
        _music_channel.pause()


def update():
    """Play any scheduled sounds whose time has arrived."""
    if not _ready:
        return
    now = pygame.time.get_ticks()
    pending = []
    for due, name in _scheduled:
        if now >= due:
            _play(name)
        else:
            pending.append((due, name))
    _scheduled[:] = pending


def place_cell():
    """Play the bright placement pop."""
    _play("place")


def remove_cell():
    """Play the lower removal pop."""
    _play("remove")


def blocked():
    """Play the short low buzz for a refused action."""
    _play("blocked")


def step_tick(quiet=False):
    """Play a step tick, throttled and softer while playing."""
    global _last_step_ms
    if not _ready or _muted:
        return
    now = pygame.time.get_ticks()
    if quiet:
        if now - _last_step_ms < STEP_MIN_INTERVAL:
            return
        _last_step_ms = now
        _play("tick_quiet")
    else:
        _last_step_ms = now
        _play("tick")


def died_out():
    """Play the falling tone for a pattern that died."""
    _play("died")


def play():
    """Play the rising two-note start sound."""
    _play("play")


def pause():
    """Play the falling two-note pause sound."""
    _play("pause")


def reset():
    """Play the quick rewind sound."""
    _play("reset")


def clear():
    """Play the clear swoosh."""
    _play("clear")


def select():
    """Play the soft mode-selection sound."""
    _play("select")


def preset():
    """Play the preset placement chime."""
    _play("preset")


def hint():
    """Play the magical hint sparkle."""
    _play("hint")


def wrong():
    """Play the gentle try-again tone."""
    _play("wrong")


def correct(stars):
    """Play a success jingle with one note per earned star."""
    _play(f"correct_{max(1, min(3, stars))}")


def results(delay_ms=0):
    """Play or schedule the results fanfare."""
    if not _ready:
        return
    if delay_ms <= 0:
        _play("fanfare")
    else:
        _scheduled.append((pygame.time.get_ticks() + delay_ms, "fanfare"))


def close():
    """Play a soft click and cancel any pending fanfare."""
    global _scheduled
    _scheduled = [item for item in _scheduled if item[1] != "fanfare"]
    _play("close")


def play_again():
    """Cancel pending fanfare and play the start-game jingle."""
    global _scheduled
    _scheduled = []
    _play("again")
