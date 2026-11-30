"""세로 전장의 보스2. 현재 모습은 동작 확인용 도형이다."""

import pico2d
from core import game_world
from projectiles.boss2_patterns import radial_burst, ArenaHomingMissile


class Boss2:
    WIDTH, HEIGHT = 112, 112
    MAX_HP = 100
    FIRST_SHOT_DELAY = 1.0
    SHOT_WARNING = .65
    RADIAL_INTERVAL = 1.4
    HOMING_INTERVAL = 1.2
    SHOTS_PER_PATTERN = 2
    PATTERN_RECOVERY = 1.0
    MAX_HOMING = 4
    team = 'enemy'

    def __init__(self, player, world_width=960, world_height=1080):
        self.player = player
        self.world_width, self.world_height = world_width, world_height
        self.x, self.y = 700.0, world_height - 110.0
        self.hp = self.MAX_HP
        self.enabled = False
        self.state = 'radial'
        self.elapsed = 0.0
        self.state_time = 0.0
        self.fire_timer = self.FIRST_SHOT_DELAY
        self.shots = 0
        self.wave_index = 0

    @property
    def attack_name(self):
        return {'radial': '방사형 탄막', 'homing': '유도탄'}.get(self.state, '이동')

    @property
    def shot_warning(self):
        return (self.enabled and self.shots < self.SHOTS_PER_PATTERN
                and self.state in ('radial', 'homing') and 0 < self.fire_timer <= self.SHOT_WARNING)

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
        if not self.enabled or self.hp <= 0 or self.player.hp <= 0:
            return
        remaining = max(0, dt)
        while remaining > 0:
            step = min(remaining, 1 / 120)
            self.elapsed += step
            self.state_time += step
            self.update_attack(step)
            remaining -= step

    def begin_attack(self, name):
        self.state, self.state_time = name, 0.0
        self.fire_timer, self.shots = .8, 0

    def fire_radial(self):
        bullets = radial_burst(self.x, self.y, self.player, self.world_width, self.world_height,
                               self.wave_index)
        self.wave_index += 1
        return bullets

    def fire_homing(self):
        active = sum(isinstance(obj, ArenaHomingMissile) and obj.active
                     for obj in game_world.objects(game_world.PROJECTILES))
        if active >= self.MAX_HOMING:
            return None
        missile = ArenaHomingMissile(self.x, self.y, self.player, self.world_width, self.world_height,
                                     reward='eraser' if self.shots % 2 else None)
        game_world.add_object(missile, game_world.PROJECTILES)
        return missile

    def update_attack(self, dt):
        self.fire_timer -= dt
        if self.fire_timer > 1e-9:
            return
        if self.shots >= self.SHOTS_PER_PATTERN:
            self.begin_attack('homing' if self.state == 'radial' else 'radial')
            return
        if self.state == 'radial':
            self.fire_radial()
            interval = self.RADIAL_INTERVAL
        else:
            self.fire_homing()
            interval = self.HOMING_INTERVAL
        self.shots += 1
        self.fire_timer = interval if self.shots < self.SHOTS_PER_PATTERN else self.PATTERN_RECOVERY

    def draw(self):
        if not self.is_visible:
            return
        left, bottom, right, top = game_world.screen_bb(self.get_bb())
        pico2d.draw_rectangle(left, bottom, right, top, 110, 85, 155, filled=True)
        pico2d.draw_rectangle(left, bottom, right, top, 55, 40, 90)
        for eye in (left + 24, right - 36):
            pico2d.draw_rectangle(eye, top - 38, eye + 12, top - 22, 230, 225, 180, filled=True)
