"""사격 외계인의 고정 몸체 기준점·반동·총구 좌표."""

import json
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'output/air-shooter-sheet-v1'
DATA = json.loads((ASSET_DIR / 'air-shooter.json').read_text(encoding='utf-8-sig'))
SHOOT = DATA['animations']['shoot']
FIRE_TIME = SHOOT['fire_frame'] / SHOOT['fps']
SCALE = .25


class ParryFlyerSprite:
    def __init__(self):
        self.image = None

    @staticmethod
    def frame(enemy):
        if enemy.state == 'hover':
            time = enemy.shot_pose_time
            if 0 < enemy.fire_timer <= FIRE_TIME:
                time = FIRE_TIME - enemy.fire_timer
            if time is not None and time < len(SHOOT['frames']) / SHOOT['fps']:
                index = min(len(SHOOT['frames']) - 1, int(max(0, time) * SHOOT['fps']))
                return DATA['frames'][SHOOT['frames'][index]]
        return DATA['frames'][DATA['animations']['idle']['frames'][0]]

    @staticmethod
    def facing(enemy):
        return 1 if enemy.player.x >= enemy.x else -1

    def muzzle(self, enemy):
        frame = self.frame(enemy)
        body, muzzle = frame['body_center'], frame['muzzle']
        return (enemy.x + self.facing(enemy) * (muzzle['x'] - body['x']) * SCALE,
                enemy.y + (body['y'] - muzzle['y']) * SCALE)

    def draw(self, enemy):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))
        frame = self.frame(enemy)
        width, height = DATA['layout']['cell_width'], DATA['layout']['cell_height']
        body = frame['body_center']
        direction = self.facing(enemy)
        clip = frame['clip_pico2d']
        if enemy.hit_time < .04:
            self.image.opacify(.8)
        try:
            self.image.clip_composite_draw(clip['left'], clip['bottom'], clip['width'], clip['height'],
                                           0, 'h' if direction < 0 else '',
                                           game_world.screen_x(enemy.x) + direction * (width / 2 - body['x']) * SCALE,
                                           game_world.screen_y(enemy.y) + (body['y'] - height / 2) * SCALE,
                                           width * SCALE, height * SCALE)
        finally:
            if enemy.hit_time < .04:
                self.image.opacify(1)
