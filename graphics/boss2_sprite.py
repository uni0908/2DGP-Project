"""보스2 해파리의 대기·공격·돌진·제동·죽기 동작."""

import json
import math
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

    def draw(self, x, y, elapsed, radial_elapsed=None, homing_elapsed=None,
             state=None, state_time=0, direction=(-1, 1)):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))
        animation = IDLE
        for name, attack_elapsed in (('radial_attack', radial_elapsed), ('homing_attack', homing_elapsed)):
            attack = DATA['animations'][name]
            if attack_elapsed is not None and 0 <= attack_elapsed < attack['duration_seconds']:
                animation, elapsed = attack, attack_elapsed
                break
        angle = 0.0
        turn = (math.atan2(direction[1], direction[0]) - 3 * math.pi / 4 + math.pi) % math.tau - math.pi
        if state == 'charge':
            animation = DATA['animations']['dash_prepare']
            elapsed = state_time
            angle = turn * min(1, max(0, elapsed / animation['duration_seconds']))
        elif state == 'rush':
            animation, elapsed = DATA['animations']['diagonal_dash'], state_time
            angle = turn
        elif state == 'settle' and state_time < DATA['animations']['brake']['duration_seconds']:
            animation, elapsed = DATA['animations']['brake'], state_time
            angle = turn * (1 - max(0, elapsed / animation['duration_seconds']))
        elif state == 'death':
            animation, elapsed = DATA['animations']['death'], state_time
        index = int(max(0, elapsed) * animation['fps'])
        index = index % animation['frame_count'] if animation['loop'] else min(index, animation['frame_count'] - 1)
        frame = animation['frames'][index]
        width, height = DATA['grid']['cell_size_px']
        pivot_x, pivot_y = DATA['pivot']['pixels']
        center_x = game_world.screen_x(x) + (width / 2 - pivot_x) * SCALE
        center_y = game_world.screen_y(y) + (height / 2 - pivot_y) * SCALE
        if abs(angle) > 1e-9:
            self.image.clip_composite_draw(*frame['rect_pico2d'], angle, '',
                                           center_x, center_y, width * SCALE, height * SCALE)
        else:
            self.image.clip_draw(*frame['rect_pico2d'], center_x, center_y, width * SCALE, height * SCALE)


class Boss2Death:
    def __init__(self, sprite, x, y):
        self.sprite, self.x, self.y = sprite, x, y
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += max(0, dt)
        if self.elapsed >= DATA['animations']['death']['duration_seconds']:
            game_world.remove_object(self)

    def draw(self):
        self.sprite.draw(self.x, self.y, self.elapsed, state='death', state_time=self.elapsed)
