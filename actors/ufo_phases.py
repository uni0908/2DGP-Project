"""기존 보스 패턴에 UFO 고유 공격을 더하는 페이즈 행동."""

import math
import pico2d
from core import game_world
from core import audio
from actors.boss1 import Boss1
from actors.boss2 import Boss2
from projectiles.ufo_patterns import WaveLaser, FanBeam


class UFOPhase1(Boss1):
    WAVE_INTERVAL = .6
    WAVE_SHOTS = 5
    WAVE_DURATION = 3.6

    @property
    def body_height(self):
        return self.HEIGHT  # UFO는 휴식 때 수그리거나 몸 크기를 바꾸지 않는다.

    def __init__(self, ground_y):
        super().__init__(960, 540, ground_y)
        self.completed_patterns = 0
        self.wave_time = None
        self.wave_shots = 0

    @property
    def attack_name(self):
        return '회오리 광선탄' if self.wave_time is not None else super().attack_name

    def choose_next_pattern(self):
        super().choose_next_pattern()
        self.completed_patterns += 1
        if self.completed_patterns % 2 == 1:
            self.wave_time, self.wave_shots = 0.0, 0

    def update(self, dt):
        remaining = max(0, dt)
        if self.wave_time is not None:
            step = min(remaining, self.WAVE_DURATION - self.wave_time)
            self.wave_time += step
            while (self.wave_shots < self.WAVE_SHOTS
                   and self.wave_time >= self.wave_shots * self.WAVE_INTERVAL):
                height = max(self.ground_y + 110, min(430, self.y))
                shot = WaveLaser(self.x - self.WIDTH / 2 - 14, height,
                                 reward='doodle' if self.wave_shots == 2 else None)
                audio.play('laser')
                game_world.add_object(shot, game_world.PROJECTILES)
                self.wave_shots += 1
            remaining -= step
            if self.wave_time >= self.WAVE_DURATION - 1e-9:
                self.wave_time = None
        if remaining > 0 and self.wave_time is None:
            super().update(remaining)


class UFOPhase2(Boss2):
    projectile_art = 'ufo'
    WIDTH, HEIGHT = 216, 168
    ROUTE_READY = 2.0
    ROUTE_SPEED = 900.0
    ROUTE_PAUSE = .2

    def start_charge(self):
        if not self.enabled or not self.is_visible or self.visible_time < self.MIN_VISIBLE_TIME:
            return False
        # 카메라와 무관한 월드 전체 경로. 하단 횡단으로 바닥 대기를 견제한다.
        left, right = -self.WIDTH, self.world_width + self.WIDTH
        low = self.player.ground_y + self.HEIGHT / 2
        high = self.world_height - 110
        self.route = ((left, high), (right, low), (left, low),
                      (right, high), (left, high), (480, high - 120))
        self.route_start = self.x, self.y
        self.route_index = 0
        self.state, self.state_time = 'route_ready', 0.0
        return True

    @property
    def attack_name(self):
        return {'route_ready': '연속 이동 경로 예고', 'route_move': '대각선 연속 이동',
                'fan': '하향 나팔 광선'}.get(self.state, super().attack_name)

    def update(self, dt):
        if self.hp <= 0 or self.player.hp <= 0:
            return
        remaining = max(0, dt)
        while remaining > 0:
            step = min(remaining, 1 / 120)
            if self.state not in ('route_ready', 'route_move', 'fan'):
                super().update(step)
            else:
                self.elapsed += step
                self.state_time += step
                if self.state == 'route_ready':
                    t = min(1, self.state_time / 1.2)
                    t = t * t * (3 - 2 * t)
                    self.x = self.route_start[0] + (self.route[0][0] - self.route_start[0]) * t
                    self.y = self.route_start[1] + (self.route[0][1] - self.route_start[1]) * t
                    if self.state_time >= self.ROUTE_READY:
                        self.state, self.state_time = 'route_move', 0.0
                        audio.play('charge')
                elif self.state == 'route_move':
                    a, b = self.route[self.route_index:self.route_index + 2]
                    duration = self.route_leg_duration(self.route_index)
                    t = min(1, self.state_time / duration)
                    self.x, self.y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    if self.state_time >= duration + self.ROUTE_PAUSE:
                        self.route_index += 1
                        self.state_time = 0.0
                        if self.route_index == len(self.route) - 1:
                            self.beam = FanBeam(self.x, self.y - self.HEIGHT / 2, self.player.ground_y)
                            audio.play('laser')
                            game_world.add_object(self.beam, game_world.PROJECTILES)
                            self.state = 'fan'
                elif not self.beam.active:
                    self.begin_attack('radial')
            remaining -= step

    def route_leg_duration(self, index):
        a, b = self.route[index:index + 2]
        return math.hypot(b[0] - a[0], b[1] - a[1]) / self.ROUTE_SPEED

    def draw_telegraph(self):
        if self.state != 'route_ready':
            return
        for a, b in zip(self.route, self.route[1:]):
            pico2d.draw_line(game_world.screen_x(a[0]), game_world.screen_y(a[1]),
                             game_world.screen_x(b[0]), game_world.screen_y(b[1]), 165, 130, 55)
