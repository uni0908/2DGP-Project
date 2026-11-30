"""세로 전장의 보스2와 해파리 동작 연결."""

import math

import pico2d
from core import game_world
from projectiles.boss2_patterns import radial_burst, ArenaHomingMissile


class Boss2:
    WIDTH, HEIGHT = 112, 112
    MAX_HP = 100
    FIRST_SHOT_DELAY = 2.0
    SHOT_WARNING = .65
    RADIAL_INTERVAL = 2.2
    HOMING_INTERVAL = 2.0
    SHOTS_PER_PATTERN = 2
    PATTERN_RECOVERY = 2.0
    ATTACK_PREPARATION = 1.2
    ENTRY_TIME = 1.5
    ARRIVAL_HOLD = 1.5
    MAX_HOMING = 4
    MIN_VISIBLE_TIME = 2.0
    CHARGE_TIME = .75
    RUSH_SPEED = 900.0
    VANISH_TIME = .65
    HIGH_THRESHOLD, LOW_THRESHOLD = 680, 440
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
        self.visible_time = 0.0
        self.zone = self.next_zone = 'upper'
        self.rush_count = 0
        self.rush_start = self.rush_end = (self.x, self.y)
        self.rush_direction = (0.0, -1.0)
        self.rush_distance = 0.0
        self.sprite = None
        self.last_radial_shot_time = None
        self.last_homing_shot_time = None

    @property
    def attack_name(self):
        return {'radial': '방사형 탄막', 'homing': '유도탄', 'charge': '대각선 돌진 예고',
                'rush': '대각선 돌진', 'vanish': '재등장 준비',
                'enter': '천천히 복귀', 'settle': '공격 준비'}.get(self.state, '이동')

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
            from graphics.boss2_sprite import Boss2Sprite, Boss2Death
            if self.sprite is None:
                self.sprite = Boss2Sprite()
            game_world.add_object(Boss2Death(self.sprite, self.x, self.y), game_world.EFFECTS)

    def update(self, dt):
        if not self.enabled or self.hp <= 0 or self.player.hp <= 0:
            return
        remaining = max(0, dt)
        while remaining > 0:
            step = min(remaining, 1 / 120)
            self.elapsed += step
            self.state_time += step
            self.visible_time = self.visible_time + step if self.is_visible else 0.0
            if self.state == 'charge':
                if self.state_time >= self.CHARGE_TIME:
                    self.state, self.state_time = 'rush', 0.0
                    self.x, self.y = self.rush_start
            elif self.state == 'rush':
                distance = min(self.rush_distance, self.RUSH_SPEED * self.state_time)
                self.x = self.rush_start[0] + self.rush_direction[0] * distance
                self.y = self.rush_start[1] + self.rush_direction[1] * distance
                if distance >= self.rush_distance - 1e-7:
                    self.state, self.state_time = 'vanish', 0.0
                    self.rush_count += 1
            elif self.state == 'vanish':
                if self.state_time >= self.VANISH_TIME:
                    self.reappear()
            elif self.state == 'enter':
                t = min(1.0, self.state_time / self.ENTRY_TIME)
                t = t * t * (3 - 2 * t)
                self.x = self.entry_start[0] + (self.entry_target[0] - self.entry_start[0]) * t
                self.y = self.entry_start[1] + (self.entry_target[1] - self.entry_start[1]) * t
                if self.state_time >= self.ENTRY_TIME:
                    self.x, self.y = self.entry_target
                    self.state, self.state_time = 'settle', 0.0
            elif self.state == 'settle':
                if self.state_time >= self.ARRIVAL_HOLD:
                    self.begin_attack('radial')
            else:
                self.update_attack(step)
            remaining -= step

    def begin_attack(self, name):
        self.state, self.state_time = name, 0.0
        self.fire_timer, self.shots = self.ATTACK_PREPARATION, 0

    def fire_radial(self):
        self.last_radial_shot_time = self.elapsed
        bullets = radial_burst(self.x, self.y, self.player, self.world_width, self.world_height,
                               self.wave_index)
        self.wave_index += 1
        return bullets

    def fire_homing(self):
        active = sum(isinstance(obj, ArenaHomingMissile) and obj.active
                     for obj in game_world.objects(game_world.PROJECTILES))
        if active >= self.MAX_HOMING:
            return None
        self.last_homing_shot_time = self.elapsed
        missile = ArenaHomingMissile(self.x, self.y, self.player, self.world_width, self.world_height,
                                     reward='eraser' if self.shots % 2 else None)
        game_world.add_object(missile, game_world.PROJECTILES)
        return missile

    def update_attack(self, dt):
        self.fire_timer -= dt
        if self.fire_timer > 1e-9:
            return
        if self.shots >= self.SHOTS_PER_PATTERN:
            if self.state == 'radial':
                self.begin_attack('homing')
            elif not self.start_charge():
                self.begin_attack('radial')
            return
        if self.state == 'radial':
            self.fire_radial()
            interval = self.RADIAL_INTERVAL
        else:
            self.fire_homing()
            interval = self.HOMING_INTERVAL
        self.shots += 1
        self.fire_timer = interval if self.shots < self.SHOTS_PER_PATTERN else self.PATTERN_RECOVERY

    def preferred_zone(self):
        if self.player.y >= self.HIGH_THRESHOLD:
            return 'lower'
        if self.player.y <= self.LOW_THRESHOLD:
            return 'upper'
        return self.zone

    def start_charge(self):
        if not self.enabled or not self.is_visible or self.visible_time < self.MIN_VISIBLE_TIME:
            return False
        self.next_zone = self.preferred_zone()
        dx = (-1 if self.player.x < self.world_width / 2 else 1) / math.sqrt(2)
        dy = (-1 if self.next_zone == 'lower' else 1) / math.sqrt(2)
        self.rush_direction = dx, dy
        near, far = -float('inf'), float('inf')
        for point, direction, low, high in (
                (self.player.x, dx, -self.WIDTH, self.world_width + self.WIDTH),
                (self.player.y, dy, game_world.camera_y - self.HEIGHT,
                 game_world.camera_y + 540 + self.HEIGHT)):
            first, last = sorted(((low - point) / direction, (high - point) / direction))
            near, far = max(near, first), min(far, last)
        self.rush_start = self.player.x + dx * near, self.player.y + dy * near
        self.rush_end = self.player.x + dx * far, self.player.y + dy * far
        self.rush_distance = far - near
        self.state, self.state_time = 'charge', 0.0
        return True

    def reappear(self):
        self.zone = self.next_zone
        if self.rush_count % 2 == 0:
            self.x = 700 if self.player.x < self.world_width / 2 else 260
            self.y = self.world_height - 110 if self.zone == 'upper' else self.player.ground_y + 110
        else:
            self.x = 760 if self.player.x < self.world_width / 2 else 200
            self.y = max(self.player.ground_y + 80,
                         min(self.world_height - 80, game_world.camera_y + 340))
        self.entry_target = self.x, self.y
        # 옆쪽 화면 밖에서 진입하고, 멈춘 뒤에도 반격할 시간을 준다.
        self.entry_start = (-self.WIDTH if self.x < self.world_width / 2
                            else self.world_width + self.WIDTH, self.y)
        self.x, self.y = self.entry_start
        self.visible_time = 0.0
        self.state, self.state_time = 'enter', 0.0

    def draw(self):
        if self.state == 'charge':
            dx, dy = self.rush_direction
            half_width = (self.WIDTH * abs(dy) + self.HEIGHT * abs(dx)) / 2
            for offset in (-half_width, 0, half_width):
                x1, y1 = self.rush_start[0] - dy * offset, self.rush_start[1] + dx * offset
                x2, y2 = self.rush_end[0] - dy * offset, self.rush_end[1] + dx * offset
                pico2d.draw_line(game_world.screen_x(x1), game_world.screen_y(y1),
                                 game_world.screen_x(x2), game_world.screen_y(y2), 220, 125, 40)
        if not self.is_visible:
            return
        if self.sprite is None:
            from graphics.boss2_sprite import Boss2Sprite
            self.sprite = Boss2Sprite()
        radial_elapsed = (self.elapsed - self.last_radial_shot_time
                          if self.last_radial_shot_time is not None and self.state == 'radial'
                          else None)
        homing_elapsed = (self.elapsed - self.last_homing_shot_time
                          if self.last_homing_shot_time is not None and self.state == 'homing'
                          else None)
        self.sprite.draw(self.x, self.y, self.elapsed, radial_elapsed=radial_elapsed,
                         homing_elapsed=homing_elapsed, state=self.state,
                         state_time=self.state_time,
                         direction=((self.entry_target[0] - self.entry_start[0], 0)
                                    if self.state == 'settle' else self.rush_direction))
