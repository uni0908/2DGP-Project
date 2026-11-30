"""해파리 탄환의 투명 여백을 제외하고 그리는 공유 렌더러."""

import json
import math
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'output/boss2-projectiles-v1'
DATA = json.loads((ASSET_DIR / 'projectiles.json').read_text(encoding='utf-8-sig'))


class Boss2ProjectileSprite:
    def __init__(self):
        self.image = None

    def draw(self, name, x, y, angle=0):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))
        rect = DATA['frames'][name]['render_rect_pico2d']
        missile = name.startswith('homing')
        height = (22 if 'parry' in name else 18) if missile else (28 if 'parry' in name else 24)
        width = height * rect[2] / rect[3]
        # 유도탄의 꼬리 대신 머리 쪽을 물리 중심에 둔다.
        offset = -.2 * width if missile else 0
        x = game_world.screen_x(x) + offset * math.cos(angle)
        y = game_world.screen_y(y) + offset * math.sin(angle)
        self.image.clip_composite_draw(*rect, angle if missile else 0, '', x, y, width, height)


SPRITES = Boss2ProjectileSprite()
