"""UFO v1 디자인의 고정 대기 포즈와 연속 부유 표시."""

import json
import math
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'output/ufo-boss-final-v1'
DATA = json.loads((ASSET_DIR / 'ufo-boss-animations.json').read_text(encoding='utf-8-sig'))


class UFOSprite:
    def __init__(self):
        self.image = None

    def draw(self, x, y, phase, elapsed, hit=False, hover=True, action=None):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))
        animation = DATA['animations'][action or f'phase{phase}_idle']
        # 대기는 첫 포즈로 고정하고, 죽기는 그림 자체의 뒤집힘을 한 번 재생한다.
        index = (min(animation['frame_count'] - 1, int(max(0, elapsed) * animation['fps']))
                 if action else 0)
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


class UFODeath:
    SHAKE_TIME = .35
    FALL_GRAVITY = 1000.0

    def __init__(self, sprite, x, y, camera_y):
        from core import combat_feedback
        combat_feedback.shake(.75, 9)
        from graphics.cat_robot_sprite import CatRobotSprite, CatRobotDeath
        self.explosion = CatRobotDeath(CatRobotSprite(), x, y, 1)
        self.sprite = sprite
        self.x, self.y = x, y
        self.start_y, self.camera_y = y, camera_y
        self.elapsed = 0.0
        self.finished = False

    def update(self, dt):
        if self.finished:
            return
        self.elapsed += max(0, dt)
        self.explosion.update(dt)
        fall_time = max(0, self.elapsed - self.SHAKE_TIME - DATA['animations']['death']['duration_seconds'])
        self.y = self.start_y - 50 * fall_time - .5 * self.FALL_GRAVITY * fall_time ** 2
        if self.y + DATA['cell_size'][1] / 2 < self.camera_y:
            self.finished = True
            game_world.remove_object(self)

    def draw(self):
        if self.finished:
            return
        shake = 0
        if self.elapsed < self.SHAKE_TIME:
            shake = 3 * math.sin(self.elapsed * 70) * (1 - self.elapsed / self.SHAKE_TIME)
        self.sprite.draw(self.x + shake, self.y, 2, max(0, self.elapsed - self.SHAKE_TIME),
                         hover=False, action='death')
        self.explosion.draw()
