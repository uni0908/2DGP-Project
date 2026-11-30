import unittest
from unittest.mock import Mock
from core import game_world
from graphics.boss2_sprite import Boss2Sprite, DATA, SCALE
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
