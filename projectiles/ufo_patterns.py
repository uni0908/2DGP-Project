"""UFO의 물결 광선탄과 직선 예고 후 펼쳐지는 하향 광선."""

import math
import pico2d
from core import game_world
from projectiles.bullet import Bullet


class UFOBullet(Bullet):
    def draw(self):
        from graphics.ufo_projectile_sprite import SPRITES, projectile_name
        SPRITES.draw(projectile_name('laser', self.parry_reward), self.x, self.y,
                     min(18, max(10, self.HEIGHT)), math.atan2(self.velocity_y, self.velocity_x))


class WaveLaser(Bullet):
    AMPLITUDE = 90.0
    FREQUENCY = 4.5
    FORWARD_SPEED = 270.0

    def __init__(self, x, y, world_height=540, reward=None):
        super().__init__(x, y, -1, 'enemy', 960, parry_reward=reward, world_height=world_height)
        self.base_y = y
        self.age = 0.0
        self.WIDTH, self.HEIGHT = 24, 8

    def update(self, dt):
        remaining = max(0, dt)
        while self.active and remaining > 0:
            step = min(remaining, 1 / 120)
            self.age += step
            next_y = self.base_y + self.AMPLITUDE * math.sin(self.age * self.FREQUENCY)
            vx, vy = -self.FORWARD_SPEED, (next_y - self.y) / step
            self.speed = math.hypot(vx, vy)
            self.velocity_x, self.velocity_y = vx / self.speed, vy / self.speed
            super().update(step)
            remaining -= step

    def draw(self):
        from graphics.ufo_projectile_sprite import SPRITES, projectile_name
        SPRITES.draw(projectile_name('wave', self.parry_reward), self.x, self.y, 14,
                     math.atan2(self.velocity_y, self.velocity_x))


class FanBeam:
    WARNING = .9
    EXPAND = 1.2
    HOLD = .8
    FADE = .3
    MAX_HALF_WIDTH = 260.0

    def __init__(self, x, y, ground_y=144):
        self.x, self.y, self.ground_y = x, y, ground_y
        self.elapsed = 0.0
        self.active = True

    @property
    def damaging(self):
        return self.WARNING <= self.elapsed < self.WARNING + self.EXPAND + self.HOLD

    def half_width(self, y, full=False):
        spread = 1 if full else max(0, min(1, (self.elapsed - self.WARNING) / self.EXPAND))
        depth = max(0, min(1, (self.y - y) / max(1, self.y - self.ground_y)))
        return 6 + self.MAX_HALF_WIDTH * spread * depth

    def update(self, dt):
        remaining = max(0, dt)
        while self.active and remaining > 0:
            step = min(remaining, 1 / 120)
            self.elapsed += step
            if self.damaging:
                for player in game_world.objects(game_world.ACTORS):
                    if getattr(player, 'team', None) != 'player' or player.hp <= 0:
                        continue
                    left, bottom, right, top = player.get_bb()
                    if top < self.ground_y or bottom > self.y:
                        continue
                    width = self.half_width(max(self.ground_y, bottom))
                    if left < self.x + width and right > self.x - width:
                        player.take_damage(1)
            if self.elapsed >= self.WARNING + self.EXPAND + self.HOLD + self.FADE:
                self.active = False
                game_world.remove_object(self)
            remaining -= step

    def draw(self):
        if not self.active:
            return
        from graphics.ufo_projectile_sprite import SPRITES
        sx = game_world.screen_x(self.x)
        top, bottom = game_world.screen_y(self.y), game_world.screen_y(self.ground_y)
        if self.elapsed < self.WARNING:
            # 중앙 직선과 최종 범위의 윤곽을 먼저 보여준다.
            for edge in (-1, 1):
                pico2d.draw_line(sx + edge * 6, top,
                                 sx + edge * self.half_width(self.ground_y, full=True), bottom,
                                 140, 155, 160)
            pico2d.draw_line(sx, top, sx, bottom, 225, 165, 45)
            SPRITES.draw('beam_origin', self.x, self.y, 24)
            return
        fade = max(0, min(1, (self.WARNING + self.EXPAND + self.HOLD + self.FADE - self.elapsed) / self.FADE))
        SPRITES.draw_fan(self, fade)
        SPRITES.draw('beam_origin', self.x, self.y, 32, opacity=fade)
