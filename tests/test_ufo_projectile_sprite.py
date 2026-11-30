import unittest
from unittest.mock import Mock, patch
import pico2d
from core import game_world
from actors.player import Player
from actors.boss3 import Boss3
from actors.ufo_phases import UFOPhase2
from projectiles.ufo_patterns import UFOBullet, WaveLaser, FanBeam
from graphics.ufo_projectile_sprite import SPRITES, DATA


class UFOProjectileSpriteTests(unittest.TestCase):
    def tearDown(self):
        game_world.clear()

    def test_phase1_and_phase2_use_ufo_art_for_all_parry_colors(self):
        boss = Boss3(Player(120, 144, 960, 1080))
        with patch.object(SPRITES, 'image', Mock(spec=pico2d.Image)) as image:
            for reward, name in ((None, 'laser_normal'), ('doodle', 'laser_parry_doodle'), ('eraser', 'laser_parry_eraser')):
                boss.engine.fire_normal_bullet(reward)
                shot = game_world.objects(game_world.PROJECTILES)[-1]
                shot.draw()
                self.assertEqual(image.clip_composite_draw.call_args.args[:4],
                                 tuple(DATA['frames'][name]['render_rect_pico2d']))
                boss.engine.fire_homing_missile(reward).draw()
                homing_name = {'doodle': 'wave_parry_doodle', 'eraser': 'homing_parry_eraser'}.get(reward, 'homing_normal')
                self.assertEqual(image.clip_composite_draw.call_args.args[:4],
                                 tuple(DATA['frames'][homing_name]['render_rect_pico2d']))
        engine = UFOPhase2(boss.player)
        self.assertTrue(all(isinstance(shot, UFOBullet) for shot in engine.fire_radial()))
        self.assertEqual(engine.fire_homing().projectile_art, 'ufo')

    def test_wave_laser_strip_and_fan_restore_opacity_without_changing_damage(self):
        with patch.object(SPRITES, 'image', Mock(spec=pico2d.Image)) as image, patch('pico2d.draw_line'):
            shot = WaveLaser(400, 300, reward='doodle')
            shot.draw()
            self.assertEqual(image.clip_composite_draw.call_args.args[:4],
                             tuple(DATA['frames']['wave_parry_doodle']['render_rect_pico2d']))
            SPRITES.draw_laser(500, 300, 241, 16)
            self.assertEqual(image.clip_draw.call_count, 3)
            beam = FanBeam(480, 800)
            beam.elapsed = beam.WARNING / 2
            beam.draw()
            self.assertFalse(beam.damaging)
            beam.elapsed = beam.WARNING + beam.EXPAND
            beam.draw()
            self.assertTrue(beam.damaging)
            self.assertEqual(image.opacify.call_args.args, (1,))
            beam.elapsed = beam.WARNING + beam.EXPAND + beam.HOLD + .1
            beam.draw()
            self.assertFalse(beam.damaging)
            self.assertEqual(image.opacify.call_args.args, (1,))
