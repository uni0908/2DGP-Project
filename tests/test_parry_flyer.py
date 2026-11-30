import unittest
from types import SimpleNamespace
from unittest.mock import patch
import pico2d
from core import game_world, game_framework
from core.camera import Camera
from actors.player import Player
from actors.parry_flyer import ParryFlyer, ParryFlyerSpawner
from projectiles.bullet import Bullet
from modes import scroll_mode, round2_scroll_mode


class ParryFlyerTests(unittest.TestCase):
    def setUp(self):
        game_world.clear()
        self.player = Player(384, 144, 3600)
        self.camera = Camera(960, 3600)
        game_world.add_object(self.player, game_world.ACTORS)

    def tearDown(self):
        game_world.clear()

    def flyer(self, side='right'):
        enemy = ParryFlyer(self.player, self.camera, 144, side)
        game_world.add_object(enemy, game_world.ACTORS)
        return enemy

    def test_entry_hover_camera_edges_and_exit_without_extra_shots(self):
        for side in ('left', 'right'):
            with self.subTest(side=side):
                enemy = self.flyer(side)
                start = enemy.screen_x
                enemy.update(.35)
                self.assertAlmostEqual(enemy.screen_x, (start + enemy.anchor_x) / 2)
                self.assertEqual(enemy.shots, 0)
                enemy.update(.35)
                self.assertEqual(enemy.state, 'hover')
                for x in (1200, 3582, 18):
                    self.player.x = x
                    enemy.update(.2)
                    self.assertEqual(enemy.x - self.camera.x, enemy.anchor_x)
                    self.assertLessEqual(abs(enemy.y - enemy.base_y), enemy.BOB_AMPLITUDE)
                enemy.update(enemy.STAY_TIME - enemy.state_time)
                self.assertEqual(enemy.state, 'exit')
                shots = enemy.shots
                enemy.update(enemy.EXIT_TIME)
                self.assertFalse(enemy.active)
                self.assertEqual(enemy.shots, shots)
                self.assertNotIn(enemy, game_world.objects(game_world.ACTORS))
                game_world.clear()

    def test_shot_sequence_aims_at_player_and_rewards_parries_once(self):
        enemy = self.flyer()
        for expected in (None, 'doodle', None, 'eraser'):
            enemy.fire()
            shot = game_world.objects(game_world.PROJECTILES)[-1]
            self.assertEqual(shot.parry_reward, expected)
            self.assertLess(shot.velocity_x, 0)
            self.assertLess(shot.velocity_y, 0)
            if expected:
                self.player.grounded = False
                self.player.parry_timer = self.player.PARRY_WINDOW
                shot.x, shot.y = self.player.x, self.player.y
                before = self.player.doodle_count, self.player.eraser_count
                self.assertTrue(self.player.try_parry(shot))
                self.assertFalse(self.player.try_parry(shot))
                after = (before[0] + (expected == 'doodle'), before[1] + (expected == 'eraser'))
                self.assertEqual((self.player.doodle_count, self.player.eraser_count), after)

    def test_player_shots_are_consumed_without_killing_or_extending_stay(self):
        enemy = self.flyer()
        enemy.update(enemy.ENTRY_TIME + .2)
        elapsed = enemy.state_time
        for _ in range(5):
            shot = Bullet(enemy.x - 100, enemy.y, 1, 'player', 3600)
            shot.update(.2)
            self.assertFalse(shot.active)
        self.assertEqual(enemy.hp, 1)
        self.assertEqual(enemy.state_time, elapsed)
        self.assertIn(enemy, game_world.objects(game_world.ACTORS))
        self.player.x, self.player.y = enemy.x, enemy.y
        game_world.update(0)
        self.assertEqual(self.player.hp, 4)
        game_world.update(0)
        self.assertEqual(self.player.hp, 4)

    def test_spawner_alternates_with_one_alive_and_resets_cooldown_after_exit(self):
        spawner = ParryFlyerSpawner(self.player, self.camera, 144)
        spawner.update(spawner.FIRST_DELAY - .01)
        self.assertIsNone(spawner.flyer)
        spawner.update(.01)
        first = spawner.flyer
        self.assertEqual(first.side, 'right')
        spawner.update(100)
        self.assertIs(spawner.flyer, first)
        first.update(first.ENTRY_TIME + first.STAY_TIME + first.EXIT_TIME)
        spawner.update(.01)
        self.assertIsNone(spawner.flyer)
        spawner.update(spawner.COOLDOWN - .01)
        self.assertEqual(spawner.flyer.side, 'left')
        self.assertEqual(sum(isinstance(obj, ParryFlyer) for obj in game_world.objects(game_world.ACTORS)), 1)

    def test_primitive_renders_and_death_freezes_enemy(self):
        enemy = self.flyer()
        with patch('pico2d.load_image') as load:
            enemy.draw()
            load.return_value.clip_composite_draw.assert_called_once()
        self.player.hp = 0
        enemy.update(100)
        self.assertEqual(enemy.state_time, 0)

    def test_shooter_faces_target_and_fires_from_frame_two_muzzle(self):
        enemy = self.flyer()
        enemy.update(enemy.ENTRY_TIME)
        for direction in (-1, 1):
            self.player.x = enemy.x + direction * 100
            enemy.fire()
            shot = game_world.objects(game_world.PROJECTILES)[-1]
            self.assertEqual(enemy.sprite.frame(enemy)['index'], 2)
            self.assertAlmostEqual(shot.x, enemy.x + direction * 29)
            self.assertAlmostEqual(shot.y, enemy.y + .25)
            with patch('pico2d.load_image') as load:
                enemy.sprite.image = None
                enemy.draw()
                args = load.return_value.clip_composite_draw.call_args.args
                self.assertEqual(args[5], 'h' if direction < 0 else '')
        enemy.shot_pose_time = .6
        enemy.fire_timer = .8
        self.assertEqual(enemy.sprite.frame(enemy)['index'], 0)


class ParryFlyerModeTests(unittest.TestCase):
    def tearDown(self):
        scroll_mode.exit()
        round2_scroll_mode.exit()
        game_framework.next_mode = None
        game_framework.next_arguments = {}

    def test_both_scroll_modes_spawn_and_restart_without_allowing_item_use(self):
        for mode in (scroll_mode, round2_scroll_mode):
            with self.subTest(mode=mode.__name__):
                mode.enter()
                mode.update(5.02)
                self.assertIsNotNone(mode.parry_spawner.flyer)
                for key in (pico2d.SDLK_s, pico2d.SDLK_d):
                    mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=key)])
                self.assertEqual((mode.player.doodle_count, mode.player.eraser_count), (10, 10))
                mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_r)])
                self.assertIsNone(mode.parry_spawner.flyer)
                self.assertEqual(mode.parry_spawner.timer, mode.parry_spawner.FIRST_DELAY)
                mode.exit()

    def test_active_flyer_does_not_block_boss_entry_and_rewards_carry_over(self):
        mode = round2_scroll_mode
        mode.enter()
        mode.update(5.01)
        enemy = mode.parry_spawner.flyer
        enemy.shots = 1
        enemy.fire()
        shot = game_world.objects(game_world.PROJECTILES)[-1]
        mode.player.grounded = False
        mode.player.parry_timer = .16
        shot.x, shot.y = mode.player.x, mode.player.y
        self.assertTrue(mode.player.try_parry(shot))
        mode.player.x = mode.WORLD_WIDTH - mode.player.WIDTH / 2
        mode.update(.01)
        self.assertTrue(enemy.active)
        self.assertIs(game_framework.next_mode, mode.round2_boss_mode)
        self.assertEqual(game_framework.next_arguments['player_state']['doodle_count'], 11)
