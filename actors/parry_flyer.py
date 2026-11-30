"""화면 양옆에서 진입해 패링 탄을 제공하고 시간제로 퇴장하는 적."""

import math
import pico2d
from core import game_world
from projectiles.bullet import Bullet


class ParryFlyer:
    WIDTH, HEIGHT = 56, 40
    ENTRY_TIME = EXIT_TIME = .7
    STAY_TIME = 12.0
    FIRST_SHOT = 1.0
    FIRE_INTERVAL = 1.4
    SCREEN_MARGIN = 100
    BOB_AMPLITUDE = 36
    team = 'enemy'

    def __init__(self, player, camera, ground_y, side='right'):
        self.player, self.camera = player, camera
        self.side = side
        self.base_y = ground_y + 120
        self.screen_x = self.outside_x
        self.x, self.y = camera.x + self.screen_x, self.base_y
        self.hp = 1  # 충돌 대상으로 유지하되 총격으로 줄어들지 않는다.
        self.state, self.state_time = 'enter', 0.0
        self.active = True
        self.fire_timer = self.FIRST_SHOT
        self.shots = 0
        self.hit_time = 1.0

    @property
    def outside_x(self):
        return -self.WIDTH if self.side == 'left' else self.camera.view_width + self.WIDTH

    @property
    def anchor_x(self):
        return self.SCREEN_MARGIN if self.side == 'left' else self.camera.view_width - self.SCREEN_MARGIN

    def get_bb(self):
        return (self.x - self.WIDTH / 2, self.y - self.HEIGHT / 2,
                self.x + self.WIDTH / 2, self.y + self.HEIGHT / 2)

    def take_damage(self, amount):
        if amount > 0:
            self.hit_time = 0.0

    def fire(self):
        reward = (None, 'doodle', None, 'eraser')[self.shots % 4]
        dx, dy = self.player.x - self.x, self.player.y - self.y
        shot = Bullet(self.x, self.y, dx, 'enemy', self.player.world_width,
                      parry_reward=reward, direction_y=dy)
        shot.speed = 180 if reward else 230
        game_world.add_object(shot, game_world.PROJECTILES)
        self.shots += 1

    def update(self, dt):
        if not self.active or self.player.hp <= 0:
            return
        # 플레이어가 먼저 갱신된 위치로 카메라를 맞춰 물리와 화면 앵커를 일치시킨다.
        self.camera.follow(self.player.x)
        remaining = max(0, dt)
        while remaining > 0 and self.active:
            duration = {'enter': self.ENTRY_TIME, 'hover': self.STAY_TIME, 'exit': self.EXIT_TIME}[self.state]
            step = min(remaining, max(0, duration - self.state_time))
            self.state_time += step
            self.hit_time += step
            if self.state == 'hover':
                self.screen_x = self.anchor_x
                self.y = self.base_y + self.BOB_AMPLITUDE * math.sin(self.state_time * 2)
            else:
                t = min(1, self.state_time / duration)
                t = t * t * (3 - 2 * t)
                a, b = ((self.outside_x, self.anchor_x) if self.state == 'enter'
                        else (self.anchor_x, self.outside_x))
                self.screen_x = a + (b - a) * t
            self.x = self.camera.x + self.screen_x
            if self.state == 'hover':
                self.fire_timer -= step
                while self.fire_timer <= 1e-9:
                    self.fire()
                    self.fire_timer += self.FIRE_INTERVAL
            remaining -= step
            if self.state_time >= duration - 1e-9:
                self.state_time = 0.0
                if self.state == 'enter':
                    self.state = 'hover'
                elif self.state == 'hover':
                    self.state = 'exit'
                else:
                    self.active = False
                    game_world.remove_object(self)

    def draw(self):
        left, bottom, right, top = game_world.screen_bb(self.get_bb())
        color = (115, 155, 170) if self.hit_time < .04 else (70, 125, 155)
        pico2d.draw_rectangle(left, bottom, right, top, *color, filled=True)
        pico2d.draw_rectangle(left + 12, top - 16, right - 12, top - 7, 210, 235, 225, filled=True)
        pico2d.draw_line(left - 8, bottom + 8, left, bottom + 14, 45, 80, 100)
        pico2d.draw_line(right, bottom + 14, right + 8, bottom + 8, 45, 80, 100)


class ParryFlyerSpawner:
    FIRST_DELAY = 5.0
    COOLDOWN = 8.0

    def __init__(self, player, camera, ground_y):
        self.player, self.camera, self.ground_y = player, camera, ground_y
        self.timer = self.FIRST_DELAY
        self.flyer = None
        self.next_side = 'right'

    def update(self, dt):
        if self.player.hp <= 0:
            return
        if self.flyer is not None:
            if self.flyer.active:
                return
            self.flyer = None
            self.timer = self.COOLDOWN
        self.timer -= max(0, dt)
        if self.timer > 1e-9:
            return
        self.flyer = ParryFlyer(self.player, self.camera, self.ground_y, self.next_side)
        self.next_side = 'left' if self.next_side == 'right' else 'right'
        game_world.add_object(self.flyer, game_world.ACTORS)
