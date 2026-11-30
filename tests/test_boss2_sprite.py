import unittest
import math
from unittest.mock import Mock
from core import game_world
from graphics.boss2_sprite import Boss2Sprite, Boss2Death, DATA, SCALE
from actors.boss2 import Boss2
from actors.player import Player


class Boss2SpriteTests(unittest.TestCase):
    def tearDown(self):
        game_world.clear()

    def test_each_radial_wave_starts_once_and_returns_to_idle_at_fixed_scale(self):
        boss = Boss2(Player(120, 144, 960, 1080))
        sprite = Boss2Sprite()
        sprite.image = Mock()
        boss.elapsed = 10
        boss.fire_radial()
        self.assertEqual(boss.last_radial_shot_time, 10)
        game_world.camera_y = 540
        for time, animation, index in ((0, 'radial_attack', 0), (.25, 'radial_attack', 3),
                                        (.7, 'idle', 5)):
            sprite.draw(700, 970, time, radial_elapsed=time)
            args = sprite.image.clip_draw.call_args.args
            self.assertEqual(args[:4], tuple(DATA['animations'][animation]['frames'][index]['rect_pico2d']))
            self.assertEqual(args[4:6], (700, 430))
            self.assertEqual(args[6:], (512 * SCALE, 512 * SCALE))
        boss.elapsed = 12.2
        boss.fire_radial()
        self.assertEqual(boss.last_radial_shot_time, 12.2)

    def test_homing_animates_only_real_shots_and_returns_to_idle(self):
        boss = Boss2(Player(120, 144, 960, 1080))
        sprite = Boss2Sprite()
        sprite.image = Mock()
        for index in range(boss.MAX_HOMING):
            boss.elapsed = index * 2
            self.assertIsNotNone(boss.fire_homing())
            self.assertEqual(boss.last_homing_shot_time, boss.elapsed)
        last_shot = boss.last_homing_shot_time
        boss.elapsed += 2
        self.assertIsNone(boss.fire_homing())
        self.assertEqual(boss.last_homing_shot_time, last_shot)
        for time, animation, index in ((0, 'homing_attack', 0), (.25, 'homing_attack', 4),
                                        (.5, 'idle', 4)):
            sprite.draw(700, 970, time, homing_elapsed=time)
            args = sprite.image.clip_draw.call_args.args
            self.assertEqual(args[:4], tuple(DATA['animations'][animation]['frames'][index]['rect_pico2d']))
            self.assertEqual(args[6:], (512 * SCALE, 512 * SCALE))

    def test_remaining_states_use_sheet_rows_and_clamp_or_loop_correctly(self):
        sprite = Boss2Sprite()
        sprite.image = Mock()
        for state, time, name, index in (('charge', .75, 'dash_prepare', 7),
                                        ('rush', .45, 'diagonal_dash', 1),
                                        ('settle', .2, 'brake', 3),
                                        ('settle', .5, 'idle', 0),
                                        ('death', 2, 'death', 7)):
            sprite.draw(700, 970, 1, state=state, state_time=time)
            self.assertEqual(sprite.image.clip_draw.call_args.args[:4],
                             tuple(DATA['animations'][name]['frames'][index]['rect_pico2d']))

    def test_dash_rotates_around_same_pivot_in_all_four_directions(self):
        sprite = Boss2Sprite()
        sprite.image = Mock()
        game_world.camera_y = 540
        for direction in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            sprite.image.reset_mock()
            sprite.draw(700, 970, 1, state='rush', direction=direction)
            angle = (math.atan2(direction[1], direction[0]) - 3 * math.pi / 4 + math.pi) % math.tau - math.pi
            if abs(angle) < 1e-9:
                args = sprite.image.clip_draw.call_args.args
                self.assertEqual(args[4:6], (700, 430))
            else:
                args = sprite.image.clip_composite_draw.call_args.args
                self.assertAlmostEqual(args[4], angle)
                self.assertEqual(args[6:8], (700, 430))

    def test_death_plays_once_without_contact_or_more_attacks(self):
        boss = Boss2(Player(120, 144, 960, 1080))
        game_world.add_object(boss, game_world.ACTORS)
        boss.enabled = True
        game_world.camera_y = 540
        boss.take_damage(100)
        boss.take_damage(100)
        effect, = game_world.objects(game_world.EFFECTS)
        self.assertIsInstance(effect, Boss2Death)
        self.assertNotIn(boss, game_world.objects(game_world.ACTORS))
        self.assertFalse(boss.contact_damage_enabled)
        boss.update(10)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        effect.update(.3)
        self.assertIn(effect, game_world.objects(game_world.EFFECTS))
        effect.update(.4)
        self.assertNotIn(effect, game_world.objects(game_world.EFFECTS))

    def test_return_brake_never_adds_rotation_from_entry_or_previous_dash(self):
        sprite = Boss2Sprite()
        sprite.image = Mock()
        for direction in ((1, 0), (-1, 0), (-1, -1), (1, -1)):
            for time in (0, .2, .49, .5):
                sprite.image.reset_mock()
                sprite.draw(700, 970, 1, state='settle', state_time=time, direction=direction)
                sprite.image.clip_composite_draw.assert_not_called()
                sprite.image.clip_draw.assert_called_once()
