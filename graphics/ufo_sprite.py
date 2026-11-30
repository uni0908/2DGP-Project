"""UFO v3 시트의 페이즈별 대기·부유 동작 첫 적용."""

import json
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'output/ufo-boss-final-v3'
DATA = json.loads((ASSET_DIR / 'ufo-boss-animations.json').read_text(encoding='utf-8-sig'))


class UFOSprite:
    def __init__(self):
        self.image = None

    def draw(self, x, y, phase, elapsed, hit=False):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))
        animation = DATA['animations'][f'phase{phase}_idle']
        index = int(max(0, elapsed) * animation['fps']) % animation['frame_count']
        frame = DATA['frames'][animation['frames'][index]]
        width, height = DATA['cell_size']
        pivot_x, pivot_y = DATA['body_center_pico2d']
        if hit:
            self.image.opacify(.8)
        try:
            self.image.clip_draw(*frame['rect_pico2d'],
                                 game_world.screen_x(x) + width / 2 - pivot_x,
                                 game_world.screen_y(y) + height / 2 - pivot_y, width, height)
        finally:
            if hit:
                self.image.opacify(1)
