"""Pencil projectile art and event-triggered player effects."""
import math
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

_bullet_image = None
_spark_image = None


def draw_bullet(bullet):
    global _bullet_image
    if _bullet_image is None:
        _bullet_image = pico2d.load_image(str(PROJECT_ROOT / 'output/player-bullet-v1/player-bullet.png'))
    _bullet_image.clip_composite_draw(600, 220, 960, 280,
        math.atan2(bullet.velocity_y, bullet.velocity_x), '',
        game_world.screen_x(bullet.x), game_world.screen_y(bullet.y), 20, 6)


class PencilSpark:
    # Independent motifs on a 3-column, 6-row sheet, not animation frames.
    SETTINGS = {'muzzle': (5, .065, 44), 'parry': (2, .20, 76), 'hurt': (4, .16, 140)}

    def __init__(self, kind, x, y, angle=0):
        self.index, self.duration, self.size = self.SETTINGS[kind]
        self.x, self.y, self.angle = x, y, angle
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += max(0, dt)
        if self.elapsed >= self.duration:
            game_world.remove_object(self)

    def draw(self):
        global _spark_image
        if self.elapsed >= self.duration:
            return
        if _spark_image is None:
            _spark_image = pico2d.load_image(str(PROJECT_ROOT / 'output/pencil-sparkles-v1/pencil-sparkles.png'))
        row, col = divmod(self.index, 3)
        left, right = round(col * 724 / 3), round((col + 1) * 724 / 3)
        progress = self.elapsed / self.duration
        size = self.size * (.75 + .25 * min(1, progress * 4))
        _spark_image.opacify(.85 * (1 - progress ** 2))
        try:
            _spark_image.clip_composite_draw(left, 2172 - (row + 1) * 362, right-left, 362,
                self.angle, '', game_world.screen_x(self.x), game_world.screen_y(self.y),
                size, size * 1.5)
        finally:
            _spark_image.opacify(1)


def spawn_spark(kind, x, y, angle=0):
    effect = PencilSpark(kind, x, y, angle)
    game_world.add_object(effect, game_world.EFFECTS)
    return effect
