"""보스2 해파리의 대기·부유와 탄막·유도탄 발사 동작."""

import json
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'output/boss2_final_v1'
DATA = json.loads((ASSET_DIR / 'boss2_animation.json').read_text(encoding='utf-8'))
IDLE = DATA['animations']['idle']
DISPLAY_HEIGHT = 160
# 첫 프레임의 보이는 높이를 기준으로 한 배율을 모든 프레임에 유지한다.
REFERENCE_BOUNDS = IDLE['frames'][0]['visible_bounds_top_left']
SCALE = DISPLAY_HEIGHT / (REFERENCE_BOUNDS[3] - REFERENCE_BOUNDS[1])


class Boss2Sprite:
    def __init__(self):
        self.image = None

    def draw(self, x, y, elapsed, radial_elapsed=None, homing_elapsed=None):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))
        animation = IDLE
        for name, attack_elapsed in (('radial_attack', radial_elapsed), ('homing_attack', homing_elapsed)):
            attack = DATA['animations'][name]
            if attack_elapsed is not None and 0 <= attack_elapsed < attack['duration_seconds']:
                animation, elapsed = attack, attack_elapsed
                break
        index = int(max(0, elapsed) * animation['fps'])
        index = index % animation['frame_count'] if animation['loop'] else min(index, animation['frame_count'] - 1)
        frame = animation['frames'][index]
        width, height = DATA['grid']['cell_size_px']
        pivot_x, pivot_y = DATA['pivot']['pixels']
        self.image.clip_draw(*frame['rect_pico2d'],
                             game_world.screen_x(x) + (width / 2 - pivot_x) * SCALE,
                             game_world.screen_y(y) + (height / 2 - pivot_y) * SCALE,
                             width * SCALE, height * SCALE)
