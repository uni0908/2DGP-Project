"""세로 전장의 보스2. 현재 모습은 동작 확인용 도형이다."""

import pico2d
from core import game_world


class Boss2:
    WIDTH, HEIGHT = 112, 112
    MAX_HP = 100
    team = 'enemy'

    def __init__(self, player, world_width=960, world_height=1080):
        self.player = player
        self.world_width, self.world_height = world_width, world_height
        self.x, self.y = 700.0, world_height - 110.0
        self.hp = self.MAX_HP
        self.enabled = False
        self.state = 'idle'
        self.elapsed = 0.0

    def get_bb(self):
        return (self.x - self.WIDTH / 2, self.y - self.HEIGHT / 2,
                self.x + self.WIDTH / 2, self.y + self.HEIGHT / 2)

    @property
    def is_visible(self):
        left, bottom, right, top = self.get_bb()
        return (self.hp > 0 and self.state != 'vanish'
                and right > game_world.camera_x and left < game_world.camera_x + 960
                and top > game_world.camera_y and bottom < game_world.camera_y + 540)

    @property
    def bullet_vulnerable(self):
        return self.enabled and self.is_visible

    @property
    def contact_damage_enabled(self):
        return self.enabled and self.hp > 0 and self.state != 'vanish'

    def take_damage(self, amount):
        if not self.bullet_vulnerable or amount <= 0:
            return
        self.hp = max(0, self.hp - amount)
        if self.hp == 0:
            game_world.remove_object(self)

    def update(self, dt):
        if self.enabled and self.hp > 0 and self.player.hp > 0:
            self.elapsed += max(0, dt)

    def draw(self):
        if not self.is_visible:
            return
        left, bottom, right, top = game_world.screen_bb(self.get_bb())
        pico2d.draw_rectangle(left, bottom, right, top, 110, 85, 155, filled=True)
        pico2d.draw_rectangle(left, bottom, right, top, 55, 40, 90)
        for eye in (left + 24, right - 36):
            pico2d.draw_rectangle(eye, top - 38, eye + 12, top - 22, 230, 225, 180, filled=True)
