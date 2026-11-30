"""UFO 보스의 공용 체력과 두 페이즈. 외형은 임시 도형이다."""

import pico2d
from core import game_world
from actors.ufo_phases import UFOPhase1, UFOPhase2


class LaserEffects:
    def draw_effect(self, name, elapsed, x, y, width, height, angle=0):
        pico2d.draw_rectangle(*game_world.screen_bb((x - width / 2, y - height / 2,
                                x + width / 2, y + height / 2)), 40, 190, 220, filled=True)
        pico2d.draw_line(game_world.screen_x(x - width / 2), game_world.screen_y(y),
                         game_world.screen_x(x + width / 2), game_world.screen_y(y), 210, 255, 255)


class Boss3:
    MAX_HP = 200
    WIDTH, HEIGHT = 216, 168
    PHASE_CHANGE_TIME = 2.5
    team = 'enemy'

    def __init__(self, player):
        self.player = player
        self.hp = self.MAX_HP
        self.phase = 1
        self.change_time = None
        self.engine = self.make_phase1()
        self.hit_time = 1.0

    def make_phase1(self):
        engine = UFOPhase1(self.player.ground_y)
        engine.sprite = LaserEffects()
        return engine

    def make_phase2(self):
        engine = UFOPhase2(self.player)
        engine.enabled = True
        return engine

    @property
    def x(self):
        return self.engine.x

    @property
    def y(self):
        return self.engine.y

    @property
    def is_visible(self):
        left, bottom, right, top = self.get_bb()
        return self.hp > 0 and right > 0 and left < 960 and top > game_world.camera_y and bottom < game_world.camera_y + 540

    @property
    def bullet_vulnerable(self):
        return self.change_time is None and self.is_visible

    @property
    def contact_damage_enabled(self):
        return self.hp > 0 and self.change_time is None and getattr(self.engine, 'contact_damage_enabled', True)

    @property
    def attack_name(self):
        if self.change_time is not None:
            return '2페이즈 전환 · 세로 전장 개방'
        return self.engine.attack_name

    def get_bb(self):
        return self.engine.get_bb()

    def take_damage(self, amount):
        if amount <= 0 or not self.bullet_vulnerable:
            return
        self.hit_time = 0.0
        # 한 발로 전환 구간을 건너뛰지 않도록 1페이즈 체력은 절반에서 멈춘다.
        self.hp = max(self.MAX_HP / 2 if self.phase == 1 else 0, self.hp - amount)
        if self.phase == 1 and self.hp <= self.MAX_HP / 2:
            self.change_time = 0.0
            self.change_start = self.x, self.y
            self.player.clear_input()
            for obj in game_world.objects(game_world.PROJECTILES):
                obj.active = False
                game_world.remove_object(obj)
            self.player.world_height = 1080
        elif self.hp <= 0:
            game_world.remove_object(self)

    def update(self, dt):
        if self.hp <= 0 or self.player.hp <= 0:
            return
        dt = max(0, dt)
        self.hit_time += dt
        if self.change_time is not None:
            self.change_time += dt
            t = min(1, self.change_time / self.PHASE_CHANGE_TIME)
            t = t * t * (3 - 2 * t)
            self.engine.x = self.change_start[0] + (700 - self.change_start[0]) * t
            self.engine.y = self.change_start[1] + (970 - self.change_start[1]) * t
            if self.change_time >= self.PHASE_CHANGE_TIME:
                self.phase = 2
                self.engine = self.make_phase2()
                self.change_time = None
            return
        self.engine.update(dt)

    def draw(self):
        if hasattr(self.engine, 'draw_telegraph'):
            self.engine.draw_telegraph()
        if not self.is_visible:
            return
        left, bottom, right, top = game_world.screen_bb(self.get_bb())
        color = (110, 185, 185) if self.hit_time < .05 else (65, 145, 165)
        middle = (bottom + top) / 2
        pico2d.draw_rectangle(left + 36, middle, right - 36, top, 100, 180, 205, filled=True)
        pico2d.draw_rectangle(left, bottom + 12, right, middle + 8, *color, filled=True)
        for x in (left + 30, (left + right) / 2, right - 30):
            pico2d.draw_rectangle(x - 8, bottom + 20, x + 8, bottom + 30, 230, 230, 130, filled=True)
