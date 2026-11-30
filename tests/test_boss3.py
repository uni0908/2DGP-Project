import unittest
from types import SimpleNamespace
from unittest.mock import patch
import pico2d
from core import game_world
from modes import round3_boss_mode as mode
from projectiles.bullet import Bullet
from projectiles.ufo_patterns import WaveLaser, FanBeam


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
        old_shot = Bullet(400, 300, -1, 'enemy', 960)
        game_world.add_object(old_shot, game_world.PROJECTILES)
        boss.take_damage(500)
        self.assertEqual(boss.hp, boss.MAX_HP // 2)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.assertFalse(old_shot.active)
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
        self.assertEqual(boss.hp, boss.MAX_HP // 2 - 1)

    def test_phase_change_ignores_attack_input_and_restarts_cleanly(self):
        mode.enemy.take_damage(100)
        mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_s)])
        self.assertEqual(mode.player.doodle_count, 10)
        mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_r)])
        self.assertEqual((mode.enemy.phase, mode.enemy.hp, mode.player.world_height), (1, mode.enemy.MAX_HP, 540))
        self.assertEqual(game_world.camera_y, 0)

    def test_ufo_body_and_laser_effect_render(self):
        mode.enemy.update(.01)
        with patch.object(mode.player, 'draw'), patch('pico2d.load_image') as load, patch('pico2d.draw_rectangle'), patch('pico2d.draw_line'):
            game_world.draw()
            load.return_value.clip_draw.assert_called_once()

    def test_death_stops_combat(self):
        self.phase2()
        mode.player.y = 800
        mode.update(0)
        mode.enemy.take_damage(100)
        before = mode.player.x, mode.player.y
        mode.update(1)
        self.assertEqual(mode.enemy.hp, 0)
        self.assertEqual((mode.player.x, mode.player.y), before)

    def test_clear_waits_until_flip_and_fall_finish_and_restart_clears_effect(self):
        self.phase2()
        mode.player.y = 800
        mode.update(0)
        shot = Bullet(500, 800, -1, 'enemy', 960)
        game_world.add_object(shot, game_world.PROJECTILES)
        mode.enemy.take_damage(100)
        self.assertFalse(shot.active)
        self.assertFalse(mode.enemy.death_finished)
        self.assertFalse(mode.enemy.contact_damage_enabled)
        effect = mode.enemy.death_effect
        mode.enemy.take_damage(100)
        self.assertEqual(game_world.objects(game_world.EFFECTS), (effect,))
        before = mode.player.x, mode.player.y
        mode.update(.9)
        self.assertEqual((mode.player.x, mode.player.y), before)
        self.assertFalse(mode.enemy.death_finished)
        mode.update(5)
        self.assertTrue(mode.enemy.death_finished)
        self.assertFalse(game_world.objects(game_world.EFFECTS))
        mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_r)])
        self.assertEqual((mode.enemy.phase, mode.enemy.hp), (1, mode.enemy.MAX_HP))
        self.assertIsNone(mode.enemy.death_effect)

    def test_wave_moves_forward_and_oscillates_without_following_player(self):
        shot = WaveLaser(850, 320)
        heights = []
        for _ in range(180):
            shot.update(.01)
            heights.append(shot.y)
        self.assertAlmostEqual(shot.x, 850 - shot.FORWARD_SPEED * 1.8)
        self.assertGreater(max(heights) - min(heights), 170)
        shot.update(5)
        self.assertFalse(shot.active)

    def test_wave_sweeps_hits_and_can_be_blocked_by_doodle(self):
        from items.doodle import Doodle
        doodle = Doodle(700, 380)
        game_world.add_object(doodle, game_world.TERRAIN)
        shot = WaveLaser(850, 320)
        shot.update(1)
        self.assertFalse(shot.active)
        self.assertEqual(doodle.hp, 19)

    def test_phase1_inserts_five_wave_shots_with_one_parry(self):
        engine = mode.enemy.engine
        engine.choose_next_pattern()
        engine.update(engine.WAVE_DURATION)
        shots = game_world.objects(game_world.PROJECTILES)
        self.assertEqual(len(shots), 5)
        self.assertTrue(all(isinstance(shot, WaveLaser) for shot in shots))
        self.assertEqual(sum(shot.parry_reward == 'doodle' for shot in shots), 1)

    def test_fan_warning_safe_then_expands_downward_and_expires(self):
        player = mode.player
        player.x = 600
        beam = FanBeam(480, 500)
        game_world.add_object(beam, game_world.PROJECTILES)
        beam.update(beam.WARNING - .02)
        self.assertEqual(player.hp, 5)
        beam.update(.1)
        self.assertEqual(player.hp, 5)
        self.assertGreater(beam.half_width(144), beam.half_width(490))
        beam.update(beam.EXPAND)
        self.assertEqual(player.hp, 4)
        beam.update(2)
        self.assertFalse(beam.active)
        self.assertNotIn(beam, game_world.objects(game_world.PROJECTILES))

    def test_fan_preserves_doodles_and_outside_player(self):
        from items.doodle import Doodle
        doodle = Doodle(480, 300)
        game_world.add_object(doodle, game_world.TERRAIN)
        mode.player.x = 900
        beam = FanBeam(480, 800)
        beam.update(3)
        self.assertEqual(mode.player.hp, 5)
        self.assertEqual(doodle.hp, 20)

    def test_fixed_world_route_exits_screen_and_finishes_with_fan(self):
        self.phase2()
        engine = mode.enemy.engine
        mode.player.y = 800
        mode.update(0)
        engine.visible_time = 2
        self.assertTrue(engine.start_charge())
        route = engine.route
        mode.player.x = 900
        engine.update(engine.ROUTE_READY + .01)
        for index, point in enumerate(route[1:]):
            engine.update(engine.route_leg_duration(index) - engine.state_time + .01)
            self.assertAlmostEqual(engine.x, point[0], delta=.001)
            self.assertAlmostEqual(engine.y, point[1], delta=.001)
            engine.update(engine.ROUTE_PAUSE)
        self.assertEqual(engine.route, route)
        self.assertEqual(engine.state, 'fan')
        self.assertIsInstance(engine.beam, FanBeam)
        self.assertEqual((engine.beam.x, engine.beam.y), (engine.x, engine.y - engine.HEIGHT / 2))
        engine.beam.update(4)
        engine.update(.01)
        self.assertEqual(engine.state, 'radial')

    def test_world_route_is_camera_independent_and_low_sweep_hits_floor_player(self):
        self.phase2()
        engine = mode.enemy.engine
        mode.player.y = 800
        mode.update(0)
        engine.visible_time = 2
        self.assertTrue(engine.start_charge())
        upper_route = engine.route
        game_world.camera_y = 0
        engine.y = 350
        engine.visible_time = 2
        self.assertTrue(engine.start_charge())
        self.assertEqual(engine.route, upper_route)
        engine.update(engine.ROUTE_READY + .001)
        self.assertFalse(mode.enemy.is_visible)
        engine.update(engine.route_leg_duration(0) + engine.ROUTE_PAUSE + .01)
        self.assertEqual(engine.route_index, 1)
        mode.player.x = 480
        mode.player.y = mode.player.ground_y + mode.player.HEIGHT / 2
        mode.player.grounded = True
        for _ in range(240):
            game_world.update(1 / 120)
        self.assertLess(mode.player.hp, 5)

    def test_route_requires_boss_on_screen(self):
        self.phase2()
        engine = mode.enemy.engine
        engine.visible_time = 10
        self.assertFalse(engine.start_charge())
