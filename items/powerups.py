"""보관형 일반 아이템의 획득·사용과 직선 폭탄."""

import pico2d
from core import game_world
from items.doodle import overlaps
from projectiles.bullet import Bullet

KINDS = ('shield', 'rapid', 'bomb')
COLORS = {'shield': (65, 155, 210), 'rapid': (225, 155, 35), 'bomb': (160, 90, 165)}
RAPID_SHOTS = 30
RAPID_INTERVAL = .075


class PlayerBomb(Bullet):
    WIDTH, HEIGHT = 24, 16
    DAMAGE = 10

    def __init__(self, player):
        super().__init__(player.x + player.facing * (player.WIDTH / 2 + self.WIDTH / 2),
                         player.y, player.facing, 'player', player.world_width,
                         world_height=player.world_height or 540)
        self.speed = 500

    def draw(self):
        pico2d.draw_rectangle(*game_world.screen_bb(self.get_bb()), *COLORS['bomb'], filled=True)


def use_item(player, kind):
    if player.hp <= 0 or player.inventory[kind] <= 0:
        return False
    if kind == 'shield':
        if player.shield_active:
            return False
        player.shield_active = True
    elif kind == 'rapid':
        if player.rapid_ammo > 0:
            return False
        player.rapid_ammo = RAPID_SHOTS
        player.fire_timer = min(player.fire_timer, RAPID_INTERVAL)
    else:
        game_world.add_object(PlayerBomb(player), game_world.PROJECTILES)
    player.inventory[kind] -= 1
    return True


class ItemPickup:
    WIDTH = HEIGHT = 32

    def __init__(self, x, ground_y, kind, player):
        self.x, self.y = x, ground_y + self.HEIGHT / 2
        self.kind, self.player = kind, player
        self.active = True

    def get_bb(self):
        return self.x - 16, self.y - 16, self.x + 16, self.y + 16

    def update(self, dt):
        if self.active and self.player.hp > 0 and overlaps(self.get_bb(), self.player.get_bb()):
            self.player.inventory[self.kind] += 1
            self.active = False
            game_world.remove_object(self)

    def draw(self):
        left, bottom, right, top = game_world.screen_bb(self.get_bb())
        pico2d.draw_rectangle(left, bottom, right, top, *COLORS[self.kind], filled=True)
        # 기호: 방어막은 사각 테두리, 연사는 두 줄, 폭탄은 십자.
        if self.kind == 'shield':
            pico2d.draw_rectangle(left + 7, bottom + 6, right - 7, top - 6, 235, 245, 250)
        elif self.kind == 'rapid':
            for y in (bottom + 11, bottom + 21):
                pico2d.draw_line(left + 6, y, right - 6, y, 255, 245, 210)
        else:
            pico2d.draw_line(left + 8, bottom + 8, right - 8, top - 8, 255, 240, 255)
            pico2d.draw_line(left + 8, top - 8, right - 8, bottom + 8, 255, 240, 255)


def place_pickups(player, positions, ground_y):
    for index, x in enumerate(positions):
        game_world.add_object(ItemPickup(x, ground_y, KINDS[index % 3], player), game_world.PICKUPS)


def draw_inventory(player, font):
    text = (f'[1] 방어막 {player.inventory["shield"]}' + (' ON' if player.shield_active else '')
            + f'   [2] 연사 {player.inventory["rapid"]} (잔탄 {player.rapid_ammo})'
            + f'   [3] 폭탄 {player.inventory["bomb"]}')
    font.draw(20, 100, text, (65, 60, 100))
