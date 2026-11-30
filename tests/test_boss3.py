import unittest
from types import SimpleNamespace
from unittest.mock import patch
import pico2d
from core import game_world
from modes import round3_boss_mode as mode
from projectiles.bullet import Bullet


class Boss3Tests(unittest.TestCase):
    def setUp(self):
        mode.enter()

    def tearDown(self):
        mode.exit()

    def phase2(self):
        mode.enemy.take_damage(100)
        mode.update(mode.enemy.PHASE_CHANGE_TIME + .02)

    def test_phase_threshold_clears_shots_preserves_inventory_and_opens_height(self):
        player, boss = mode.player, mode.enemy
        player.hp, player.doodle_count, player.eraser_count = 3, 6, 8
        game_world.add_object(Bullet(400, 300, -1, 'enemy', 960), game_world.PROJECTILES)
        boss.take_damage(500)
        self.assertEqual(boss.hp, 100)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.assertFalse(boss.bullet_vulnerable)
        self.assertFalse(boss.contact_damage_enabled)
        before = player.x, player.y
        mode.update(1)
        self.assertEqual((player.x, player.y), before)
        mode.update(1.6)
        self.assertEqual(boss.phase, 2)
        self.assertEqual(player.world_height, 1080)
        self.assertEqual((player.hp, player.doodle_count, player.eraser_count), (3, 6, 8))
        self.assertFalse(boss.bullet_vulnerable)
        player.y = 800
        mode.update(0)
        boss.take_damage(1)
        self.assertEqual(boss.hp, 99)

    def test_phase_change_ignores_attack_input_and_restarts_cleanly(self):
        mode.enemy.take_damage(100)
        mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_s)])
        self.assertEqual(mode.player.doodle_count, 10)
        mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_r)])
        self.assertEqual((mode.enemy.phase, mode.enemy.hp, mode.player.world_height), (1, 200, 540))
        self.assertEqual(game_world.camera_y, 0)

    def test_primitive_ufo_and_laser_effect_render(self):
        mode.enemy.update(.01)
        with patch.object(mode.player, 'draw'), patch('pico2d.draw_rectangle'), patch('pico2d.draw_line'):
            game_world.draw()

    def test_death_stops_combat(self):
        self.phase2()
        mode.player.y = 800
        mode.update(0)
        mode.enemy.take_damage(100)
        before = mode.player.x, mode.player.y
        mode.update(1)
        self.assertEqual(mode.enemy.hp, 0)
        self.assertEqual((mode.player.x, mode.player.y), before)
