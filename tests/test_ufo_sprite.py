import unittest
from unittest.mock import Mock, call
import pico2d
from core import game_world
from graphics.ufo_sprite import UFOSprite, DATA


class UFOSpriteTests(unittest.TestCase):
    def tearDown(self):
        game_world.clear()

    def test_phase_rows_use_same_scale_pivot_and_restore_hit_opacity(self):
        sprite = UFOSprite()
        sprite.image = Mock(spec=pico2d.Image)
        game_world.camera_y = 540
        for phase in (1, 2):
            sprite.draw(700, 970, phase, .25, hit=True, hover=False)
            frame_id = DATA['animations'][f'phase{phase}_idle']['frames'][0]
            args = sprite.image.clip_draw.call_args.args
            self.assertEqual(args[:4], tuple(DATA['frames'][frame_id]['rect_pico2d']))
            self.assertEqual(args[4:], (700, 430, 256, 256))
        self.assertEqual(sprite.image.opacify.call_args_list, [call(.8), call(1), call(.8), call(1)])

    def test_hover_is_continuous_small_display_offset_only(self):
        sprite = UFOSprite()
        sprite.image = Mock(spec=pico2d.Image)
        for elapsed, expected in ((0, 970), (.3, 972), (.6, 970), (.9, 968), (1.2, 970)):
            sprite.draw(700, 970, 1, elapsed)
            args = sprite.image.clip_draw.call_args.args
            self.assertEqual(args[4], 700)
            self.assertAlmostEqual(args[5], expected)
            self.assertEqual(args[6:], (256, 256))
