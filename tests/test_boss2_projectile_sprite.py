import unittest
from unittest.mock import Mock, patch
import pico2d
from core import game_world
from actors.player import Player
from actors.boss2 import Boss2
from actors.ufo_phases import UFOPhase2
from projectiles.boss2_patterns import JellyBullet
from graphics.boss2_projectile_sprite import SPRITES, DATA


class Boss2ProjectileSpriteTests(unittest.TestCase):
    def tearDown(self):
        game_world.clear()

    def test_jelly_art_is_boss2_only_and_keeps_collision_sizes(self):
        player = Player(120, 144, 960, 1080)
        boss = Boss2(player)
        shots = boss.fire_radial()
        self.assertTrue(all(isinstance(shot, JellyBullet) for shot in shots))
        self.assertEqual(sum(shot.parry_reward == 'doodle' for shot in shots), 1)
        self.assertEqual({(shot.WIDTH, shot.HEIGHT) for shot in shots if not shot.parry_reward}, {(14, 14)})
        missile = boss.fire_homing()
        self.assertEqual((missile.WIDTH, missile.HEIGHT), (20, 12))
        self.assertEqual(missile.projectile_art, 'boss2')
        ufo = UFOPhase2(player)
        self.assertTrue(all(not isinstance(shot, JellyBullet) for shot in ufo.fire_radial()))
        self.assertEqual(ufo.fire_homing().projectile_art, 'ufo')

    def test_all_four_frames_draw_with_tight_clips_and_missile_rotation(self):
        with patch.object(SPRITES, 'image', Mock(spec=pico2d.Image)) as image:
            game_world.camera_y = 540
            for name in DATA['frames']:
                SPRITES.draw(name, 700, 800, 1.0)
                args = image.clip_composite_draw.call_args.args
                self.assertEqual(args[:4], tuple(DATA['frames'][name]['render_rect_pico2d']))
                self.assertEqual(args[4], 1.0 if name.startswith('homing') else 0)
                self.assertLess(args[-1], 30)
