"""Crayon pellets for the scrolling parry flyer."""
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT


class FlyerProjectileSprite:
    def __init__(self):
        self.images = {}

    def draw_projectile(self, bullet):
        name = {None: 'normal', 'doodle': 'pink', 'eraser': 'sky-blue'}[bullet.parry_reward]
        if name not in self.images:
            self.images[name] = pico2d.load_image(str(
                PROJECT_ROOT / 'output/air-shooter-bullets-v1' / f'bullet-{name}.png'))
        size = 22 if bullet.parry_reward else 16
        self.images[name].clip_draw(260, 270, 730, 740,
            game_world.screen_x(bullet.x), game_world.screen_y(bullet.y), size, size)


SPRITES = FlyerProjectileSprite()
