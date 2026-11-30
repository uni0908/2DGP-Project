"""보스2의 월드 경계까지 유지되는 방사형 탄환과 유도탄."""

import math

from core import game_world
from projectiles.bullet import Bullet
from projectiles.homing_missile import HomingMissile


class JellyBullet(Bullet):
    def draw(self):
        from graphics.boss2_projectile_sprite import SPRITES
        name = 'radial_parry_doodle' if self.parry_reward else 'radial_normal'
        SPRITES.draw(name, self.x, self.y)


def radial_burst(x, y, target, world_width, world_height, wave_index, art=None):
    phase = (wave_index % 2) * math.pi / 8
    angles = [phase + index * math.tau / 8 for index in range(8)]
    target_angle = math.atan2(target.y - y, target.x - x)
    reward_index = min(range(8), key=lambda index:
                       abs((angles[index] - target_angle + math.pi) % math.tau - math.pi))
    bullets = []
    for index, angle in enumerate(angles):
        bullet_type = JellyBullet if art == 'boss2' else Bullet
        if art == 'ufo':
            from projectiles.ufo_patterns import UFOBullet
            bullet_type = UFOBullet
        bullet = bullet_type(x, y, math.cos(angle), 'enemy', world_width,
                        parry_reward='doodle' if index == reward_index else None,
                        direction_y=math.sin(angle), world_height=world_height)
        if index != reward_index:
            bullet.WIDTH = bullet.HEIGHT = 14
        bullet.speed = 170.0
        game_world.add_object(bullet, game_world.PROJECTILES)
        bullets.append(bullet)
    return bullets


class ArenaHomingMissile(HomingMissile):
    """보스1 유도 규칙을 재사용하되 보스2 월드 경계에서 소멸한다."""

    def __init__(self, x, y, target, world_width, world_height, reward=None, art=None):
        super().__init__(x, y, target, world_width, parry_reward=reward)
        self.world_height = world_height
        self.angle = math.atan2(target.y - y, target.x - x)
        self.speed = 155.0
        self.turn_speed = math.radians(100)
        self.projectile_art = art

    def draw(self):
        if self.projectile_art == 'ufo':
            from graphics.ufo_projectile_sprite import SPRITES
            return SPRITES.draw_missile(self)
        if self.projectile_art != 'boss2':
            return super().draw()
        from graphics.boss2_projectile_sprite import SPRITES
        name = 'homing_parry_eraser' if self.parry_reward else 'homing_normal'
        SPRITES.draw(name, self.x, self.y, self.angle)

    def update(self, dt):
        self.animation_time += max(0, dt)
        remaining = max(0, dt)
        while self.active and remaining > 0:
            step = min(remaining, 1 / 120)
            self.move_step(step)
            if (self.x + self.WIDTH / 2 < 0 or self.x - self.WIDTH / 2 > self.world_width
                    or self.y + self.HEIGHT / 2 < 0 or self.y - self.HEIGHT / 2 > self.world_height):
                self.active = False
                game_world.remove_object(self)
            remaining -= step
