"""UFO 광선탄·유도탄·레이저의 공용 크레용 렌더러."""

import json
import math
import pico2d
from core import game_world
from core.paths import PROJECT_ROOT

ASSET_DIR = PROJECT_ROOT / 'output/ufo-projectiles-v1'
DATA = json.loads((ASSET_DIR / 'projectiles.json').read_text(encoding='utf-8-sig'))


def projectile_name(prefix, reward):
    return prefix + {'doodle': '_parry_doodle', 'eraser': '_parry_eraser'}.get(reward, '_normal')


class UFOProjectileSprite:
    def __init__(self):
        self.image = None

    def load(self):
        if self.image is None:
            self.image = pico2d.load_image(str(ASSET_DIR / DATA['image']))

    def draw(self, name, x, y, height, angle=0, opacity=1):
        self.load()
        rect = DATA['frames'][name]['render_rect_pico2d']
        width = height * rect[2] / rect[3]
        offset = -.1 * width if name.startswith('homing') else 0
        if opacity != 1:
            self.image.opacify(opacity)
        try:
            self.image.clip_composite_draw(*rect, angle, '',
                                           game_world.screen_x(x) + offset * math.cos(angle),
                                           game_world.screen_y(y) + offset * math.sin(angle), width, height)
        finally:
            if opacity != 1:
                self.image.opacify(1)

    def draw_laser(self, x, y, width, height):
        self.load()
        sx, sy, sw, sh = DATA['frames']['laser_tile']['render_rect_pico2d']
        # 박스 끝선을 제외한 내부를 반복해 연결선과 무늬 늘어짐을 줄인다.
        inset = max(4, int(sw * .06))
        sx, sw = sx + inset, sw - 2 * inset
        offset = 0
        while offset < width:
            part = min(96, width - offset)
            source_width = max(1, round(sw * part / 96))
            self.image.clip_draw(sx, sy, source_width, sh,
                                 game_world.screen_x(x - width / 2 + offset + part / 2),
                                 game_world.screen_y(y), part, height)
            offset += part

    def draw_fan(self, beam, opacity):
        self.load()
        sx, sy, sw, sh = DATA['frames']['laser_tile']['render_rect_pico2d']
        inset = max(4, int(sw * .06))
        # 텍스처 내부만 사용해 수평 띠 사이의 외곽선이 반복되지 않게 한다.
        sx, sw = sx + inset, sw - 2 * inset
        sy, sh = sy + sh // 3, max(1, sh // 3)
        low = max(0, math.floor(game_world.screen_y(beam.ground_y)))
        high = min(540, math.ceil(game_world.screen_y(beam.y)))
        self.image.opacify(.75 * opacity)
        try:
            for screen_y in range(low, high, 6):
                strip_height = min(6, high - screen_y)
                width = beam.half_width(screen_y + game_world.camera_y) * 2
                self.image.clip_draw(sx, sy, sw, sh, game_world.screen_x(beam.x),
                                     screen_y + strip_height / 2, width, strip_height)
        finally:
            self.image.opacify(1)

    def draw_missile(self, missile):
        # 1페이즈의 분홍 유도탄은 같은 방향성의 분홍 에너지 탄 그림을 재사용한다.
        name = ('wave_parry_doodle' if missile.parry_reward == 'doodle'
                else projectile_name('homing', missile.parry_reward))
        self.draw(name, missile.x, missile.y, min(24, max(18, missile.HEIGHT)), missile.angle)


SPRITES = UFOProjectileSprite()


class UFOLaserEffects:
    def draw_projectile(self, projectile):
        from projectiles.homing_missile import HomingMissile
        if isinstance(projectile, HomingMissile):
            return SPRITES.draw_missile(projectile)
        angle = math.atan2(projectile.velocity_y, projectile.velocity_x)
        SPRITES.draw(projectile_name('laser', projectile.parry_reward), projectile.x, projectile.y,
                     min(18, max(10, projectile.HEIGHT)), angle)

    def draw_effect(self, name, elapsed, x, y, width, height, angle=0):
        if name == 'laser_tile':
            return SPRITES.draw_laser(x, y, width, height)
        SPRITES.draw('beam_origin', x, y, max(width, height), angle)
