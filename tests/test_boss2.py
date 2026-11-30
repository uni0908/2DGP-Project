"""보스2의 등장 연출·가시 피격·전투 활성화 검사."""

import unittest
import math
from types import SimpleNamespace

import pico2d
from core import game_world
from actors.player import Player
from actors.boss2 import Boss2
from projectiles.bullet import Bullet
from projectiles.boss2_patterns import ArenaHomingMissile
from modes import round2_boss_mode as mode


class Boss2Tests(unittest.TestCase):
    def setUp(self):
        game_world.clear()
        self.player = Player(120, 144, 960, 1080)
        self.boss = Boss2(self.player)
        game_world.add_object(self.player, game_world.ACTORS)
        game_world.add_object(self.boss, game_world.ACTORS)

    def tearDown(self):
        mode.exit()

    def shot(self):
        shot = Bullet(self.boss.x - 100, self.boss.y, 1, 'player', 960, world_height=1080)
        shot.update(.2)
        return shot

    def test_only_visible_active_boss_takes_bullets(self):
        self.boss.enabled = True
        self.assertTrue(self.shot().active)
        self.assertEqual(self.boss.hp, 100)
        game_world.camera_y = 540
        self.assertFalse(self.shot().active)
        self.assertEqual(self.boss.hp, 99)
        self.boss.enabled = False
        self.assertTrue(self.shot().active)
        self.assertEqual(self.boss.hp, 99)

    def test_disabled_boss_does_not_cause_contact_damage(self):
        self.player.x, self.player.y = self.boss.x, self.boss.y
        game_world.update(.01)
        self.assertEqual(self.player.hp, 5)
        self.boss.enabled = True
        game_world.update(.01)
        self.assertEqual(self.player.hp, 4)

    def test_reveal_visits_boss_then_player_with_controls_locked(self):
        mode.enter({'hp': 3, 'doodle_count': 4, 'eraser_count': 6})
        for key in (pico2d.SDLK_RIGHT, pico2d.SDLK_SPACE, pico2d.SDLK_a,
                    pico2d.SDLK_s, pico2d.SDLK_LSHIFT):
            mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=key)])
        mode.update(.45)
        self.assertEqual(game_world.camera_y, 0)
        mode.update(.9)
        self.assertAlmostEqual(game_world.camera_y, 540)
        self.assertTrue(mode.enemy.is_visible)
        self.assertFalse(mode.enemy.bullet_vulnerable)
        mode.update(.6)
        mode.update(.9)
        self.assertAlmostEqual(game_world.camera_y, 0)
        self.assertEqual(mode.player.x, 120)
        self.assertEqual((mode.player.hp, mode.player.doodle_count, mode.player.eraser_count), (3, 4, 6))
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        mode.update(.35)
        self.assertTrue(mode.reveal.finished)
        self.assertTrue(mode.enemy.enabled)
        self.assertFalse(mode.player.pressed_keys)

    def test_restart_replays_reveal_without_spending_inventory(self):
        mode.enter()
        mode.update(mode.reveal.DURATION)
        mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_r)])
        self.assertFalse(mode.reveal.finished)
        self.assertFalse(mode.enemy.enabled)
        self.assertEqual((game_world.camera_x, game_world.camera_y), (0, 0))

    def test_radial_has_eight_equal_speed_directions_and_doodle_parry(self):
        self.boss.y = 800
        bullets = self.boss.fire_radial()
        self.assertEqual(len(bullets), 8)
        self.assertEqual(sum(b.parry_reward == 'doodle' for b in bullets), 1)
        for bullet in bullets:
            self.assertAlmostEqual(math.hypot(bullet.velocity_x, bullet.velocity_y) * bullet.speed, 170)
            self.assertEqual(bullet.world_height, 1080)
            bullet.update(.1)
            self.assertTrue(bullet.active)  # 화면 위지만 월드 안에서는 유지한다.
        rotated = self.boss.fire_radial()
        self.assertNotEqual(bullets[0].velocity_y, rotated[0].velocity_y)

    def test_radial_projectiles_expire_at_world_edges(self):
        self.boss.x, self.boss.y = 480, 540
        bullets = self.boss.fire_radial()
        for bullet in bullets:
            bullet.update(20)
            self.assertFalse(bullet.active)

    def test_homing_turns_toward_player_has_parry_and_population_limit(self):
        self.boss.shots = 1
        missile = self.boss.fire_homing()
        self.assertIsInstance(missile, ArenaHomingMissile)
        self.assertEqual(missile.parry_reward, 'eraser')
        initial_angle = missile.angle
        self.player.x, self.player.y = 900, 700
        missile.update(.1)
        self.assertNotEqual(missile.angle, initial_angle)
        self.assertLessEqual(abs(missile.angle - initial_angle), missile.turn_speed * .1 + .0001)
        for _ in range(10):
            self.boss.fire_homing()
        self.assertEqual(sum(isinstance(obj, ArenaHomingMissile)
                             for obj in game_world.objects(game_world.PROJECTILES)), 4)

    def test_offscreen_boss_attacks_only_after_intro(self):
        mode.enter()
        mode.update(mode.reveal.DURATION - .01)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        mode.update(.01)
        mode.update(.36)
        self.assertTrue(mode.enemy.shot_warning)
        mode.update(.65)
        self.assertEqual(len(game_world.objects(game_world.PROJECTILES)), 8)
        self.assertFalse(mode.enemy.is_visible)
        self.assertFalse(mode.enemy.bullet_vulnerable)

    def test_homing_leaves_world_and_doodle_blocks_it(self):
        missile = self.boss.fire_homing()
        missile.x, missile.y, missile.angle = 970, 700, 0
        missile.target = None
        missile.update(.1)
        self.assertFalse(missile.active)
        from items.doodle import Doodle
        doodle = Doodle(500, 700)
        game_world.add_object(doodle, game_world.TERRAIN)
        missile = self.boss.fire_homing()
        missile.x, missile.y, missile.angle, missile.target = 600, 700, math.pi, None
        missile.update(1)
        self.assertFalse(missile.active)
        self.assertEqual(doodle.hp, 19)
