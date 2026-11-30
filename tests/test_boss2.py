"""보스2의 등장 연출·가시 피격·전투 활성화 검사."""

import unittest
import math
from types import SimpleNamespace

import pico2d
from core import game_world, game_framework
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
        game_framework.next_mode = None
        game_framework.next_arguments = {}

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
        mode.update(mode.enemy.FIRST_SHOT_DELAY - .64)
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

    def prepare_charge(self):
        self.boss.enabled = True
        self.player.x, self.player.y = 120, 800
        game_world.camera_y = 540
        self.boss.visible_time = self.boss.MIN_VISIBLE_TIME
        self.assertTrue(self.boss.start_charge())

    def finish_rush(self):
        self.boss.update(self.boss.CHARGE_TIME + .01)
        self.assertEqual(self.boss.state, 'rush')
        self.boss.update(self.boss.rush_distance / self.boss.RUSH_SPEED + .02)
        self.assertEqual(self.boss.state, 'vanish')
        self.boss.update(self.boss.VANISH_TIME + .01)
        self.assertEqual(self.boss.state, 'enter')
        self.assertFalse(self.boss.is_visible)
        self.boss.update(self.boss.ENTRY_TIME / 2)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.boss.update(self.boss.ENTRY_TIME / 2 + .02)
        self.assertEqual(self.boss.state, 'settle')
        self.boss.update(self.boss.ARRIVAL_HOLD + .02)

    def test_charge_requires_visible_counterattack_window(self):
        self.boss.enabled = True
        self.boss.visible_time = 10
        self.assertFalse(self.boss.start_charge())
        game_world.camera_y = 540
        self.boss.visible_time = 1.9
        self.assertFalse(self.boss.start_charge())
        self.boss.visible_time = 2
        self.assertTrue(self.boss.start_charge())

    def test_return_moves_in_then_waits_before_firing(self):
        self.boss.enabled, self.boss.rush_count = True, 1
        game_world.camera_y = 540
        self.boss.reappear()
        start_x = self.boss.x
        target_x = self.boss.entry_target[0]
        self.assertFalse(self.boss.is_visible)
        self.boss.update(self.boss.ENTRY_TIME / 2)
        self.assertAlmostEqual(self.boss.x, (start_x + target_x) / 2, delta=.001)
        self.assertTrue(self.boss.is_visible)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.boss.update(self.boss.ENTRY_TIME / 2 + .02)
        self.assertEqual(self.boss.state, 'settle')
        position = self.boss.x, self.boss.y
        self.boss.update(self.boss.ARRIVAL_HOLD - .1)
        self.assertEqual((self.boss.x, self.boss.y), position)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.boss.update(.2 + self.boss.ATTACK_PREPARATION)
        self.assertEqual(len(game_world.objects(game_world.PROJECTILES)), 8)

    def test_rush_path_is_locked_diagonal_and_straight(self):
        self.prepare_charge()
        start, end = self.boss.rush_start, self.boss.rush_end
        self.assertEqual(self.boss.next_zone, 'lower')
        self.player.x, self.player.y = 900, 950
        self.boss.update(self.boss.CHARGE_TIME + .01)
        self.boss.update(.2)
        self.assertEqual((self.boss.rush_start, self.boss.rush_end), (start, end))
        dx, dy = self.boss.x - start[0], self.boss.y - start[1]
        self.assertAlmostEqual(abs(dx), abs(dy))
        self.assertAlmostEqual(dx * (end[1] - start[1]) - dy * (end[0] - start[0]), 0, delta=.0001)

    def test_alternate_rush_returns_onscreen_then_parks_below(self):
        self.prepare_charge()
        self.finish_rush()
        self.assertEqual(self.boss.rush_count, 1)
        self.assertTrue(self.boss.is_visible)
        self.boss.visible_time = 2
        self.assertTrue(self.boss.start_charge())
        self.finish_rush()
        self.assertEqual(self.boss.rush_count, 2)
        self.assertFalse(self.boss.is_visible)
        self.assertEqual(self.boss.y, 254)
        self.assertEqual(self.boss.state, 'radial')
        self.boss.update(self.boss.ATTACK_PREPARATION + .01)
        self.assertEqual(len(game_world.objects(game_world.PROJECTILES)), 8)

    def test_height_zones_have_gap_and_lower_player_selects_upper_exit(self):
        self.boss.zone = 'lower'
        self.player.y = 550
        self.assertEqual(self.boss.preferred_zone(), 'lower')
        self.player.y = 300
        self.assertEqual(self.boss.preferred_zone(), 'upper')
        self.player.y = 800
        self.assertEqual(self.boss.preferred_zone(), 'lower')
        self.boss.y, self.boss.enabled, self.boss.visible_time = 254, True, 2
        self.player.y, game_world.camera_y = 300, 84
        self.assertTrue(self.boss.start_charge())
        self.assertEqual(self.boss.next_zone, 'upper')
        self.assertGreater(self.boss.rush_direction[1], 0)

    def test_vanish_has_no_contact_or_bullet_damage(self):
        self.boss.enabled, self.boss.state = True, 'vanish'
        self.player.x, self.player.y = self.boss.x, self.boss.y
        game_world.camera_y = 540
        self.assertFalse(self.boss.bullet_vulnerable)
        self.boss.take_damage(1)
        game_world.update(.01)
        self.assertEqual((self.boss.hp, self.player.hp), (100, 5))

    def test_offscreen_pattern_sequence_never_starts_rush(self):
        self.boss.enabled = True
        self.boss.begin_attack('homing')
        self.boss.shots, self.boss.fire_timer, self.boss.visible_time = 2, 0, 10
        self.boss.update(.01)
        self.assertEqual(self.boss.state, 'radial')

    def test_visible_pattern_sequence_naturally_reaches_charge(self):
        self.boss.enabled = True
        game_world.camera_y = 540
        self.player.y = 800
        self.boss.update(self.boss.FIRST_SHOT_DELAY + self.boss.RADIAL_INTERVAL
                         + 2 * self.boss.PATTERN_RECOVERY + self.boss.ATTACK_PREPARATION
                         + self.boss.HOMING_INTERVAL + .02)
        self.assertEqual(self.boss.state, 'charge')

    def test_boss_death_stops_all_new_attacks_and_contact(self):
        self.prepare_charge()
        self.boss.take_damage(100)
        self.boss.update(20)
        self.assertNotIn(self.boss, game_world.objects(game_world.ACTORS))
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.assertFalse(self.boss.contact_damage_enabled)

    def test_lower_player_can_leave_boss_parked_above(self):
        self.player.y, game_world.camera_y = 300, 84
        self.boss.enabled, self.boss.rush_count, self.boss.next_zone = True, 2, 'upper'
        self.boss.reappear()
        self.boss.update(self.boss.ENTRY_TIME + self.boss.ARRIVAL_HOLD + .04)
        self.assertEqual(self.boss.y, 970)
        self.assertFalse(self.boss.is_visible)
        self.boss.update(self.boss.ATTACK_PREPARATION + .01)
        self.assertEqual(self.boss.state, 'radial')

    def test_actual_rush_body_hits_player_on_locked_path(self):
        from items.platform import Platform
        self.prepare_charge()
        game_world.add_object(Platform(self.player.x, self.player.get_bb()[1]), game_world.TERRAIN)
        for _ in range(240):
            game_world.update(1 / 120)
        self.assertEqual(self.player.hp, 4)

    def test_victory_stops_player_physics_and_held_fire(self):
        mode.enter()
        mode.update(mode.reveal.DURATION)
        mode.player.x, mode.player.y = 320, 800
        mode.update(0)
        mode.player.pressed_keys.update((pico2d.SDLK_RIGHT, pico2d.SDLK_a))
        mode.enemy.take_damage(mode.enemy.hp)
        mode.update(1)
        self.assertEqual((mode.player.x, mode.player.y), (320, 800))
        self.assertFalse(mode.player.pressed_keys)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
