"""Real-time hit stop and cosmetic camera shake, independent of world physics."""
import math

stop_remaining = 0.0
shake_remaining = 0.0
shake_duration = 0.0
shake_strength = 0.0


def reset():
    global stop_remaining, shake_remaining, shake_duration, shake_strength
    stop_remaining = shake_remaining = shake_duration = shake_strength = 0.0


def hit_stop(duration):
    global stop_remaining
    stop_remaining = max(stop_remaining, duration)


def shake(duration=.65, strength=8):
    global shake_remaining, shake_duration, shake_strength
    shake_remaining = shake_duration = duration
    shake_strength = strength


def advance(dt):
    """Consume real time and return only the unfrozen simulation portion."""
    global stop_remaining, shake_remaining
    dt = max(0, dt)
    frozen = min(dt, stop_remaining)
    stop_remaining = max(0, stop_remaining - dt)
    shake_remaining = max(0, shake_remaining - dt)
    return dt - frozen


def offset():
    if shake_remaining <= 0 or shake_duration <= 0:
        return 0.0, 0.0
    elapsed = shake_duration - shake_remaining
    strength = shake_strength * shake_remaining / shake_duration
    return (strength * math.sin(elapsed * 93),
            strength * .65 * math.sin(elapsed * 117))
