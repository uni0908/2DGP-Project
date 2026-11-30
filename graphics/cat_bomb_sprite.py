"""Crayon bomb and fixed landing marker; physics stays in ArcBomb."""
import json
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'assets/images/cat-bomb'


class CatBombSprite:
    def __init__(self):
        self.images = {}
        self.frames = None

    def draw_image(self, name, x, y, width, height, angle=0):
        if self.frames is None:
            self.frames = json.loads((ASSET_DIR / 'frames.json').read_text(encoding='utf-8-sig'))
        if name not in self.images:
            self.images[name] = pico2d.load_image(str(ASSET_DIR / f'{name}.png'))
        self.images[name].clip_composite_draw(*self.frames[name], angle, '',
            game_world.screen_x(x), game_world.screen_y(y), width, height)

    def draw(self, bomb, radius):
        self.draw_image('marker', bomb.target_x, bomb.ground_y + 5, radius * 2, 28)
        self.draw_image('bomb', bomb.x, bomb.y, 30, 34, -bomb.age * 3)


SPRITES = CatBombSprite()
