"""UFO v5 크레용 시트의 정렬된 대기 포즈와 연속 부유 표시."""

import json
import math
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'output/ufo-boss-final-v5'
DATA = json.loads((ASSET_DIR / 'ufo-boss-animations.json').read_text(encoding='utf-8-sig'))


class UFOSprite:
    def __init__(self):
        self.image = None

    def draw(self, x, y, phase, elapsed, hit=False, hover=True):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))
        animation = DATA['animations'][f'phase{phase}_idle']
        index = int(max(0, elapsed) * animation['fps']) % animation['frame_count']
        frame = DATA['frames'][animation['frames'][index]]
        width, height = DATA['cell_size']
        pivot_x, pivot_y = DATA['body_center_pico2d']
        hover_y = 2 * math.sin(math.tau * max(0, elapsed) / 1.2) if hover else 0
        if hit:
            self.image.opacify(.8)
        try:
            self.image.clip_draw(*frame['rect_pico2d'],
                                 game_world.screen_x(x) + width / 2 - pivot_x,
                                 game_world.screen_y(y) + height / 2 - pivot_y + hover_y, width, height)
        finally:
            if hit:
                self.image.opacify(1)
