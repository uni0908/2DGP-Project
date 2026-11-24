"""세로 카메라의 경계·렌더링과 월드 물리 좌표 분리 검사."""

import unittest
from unittest.mock import Mock, patch

import pico2d
from core import game_world
from core.camera import VerticalCamera
from actors.player import Player
from items.doodle import Doodle
from projectiles.sweep_laser import SweepLaser


class VerticalCameraTests(unittest.TestCase):
    def tearDown(self):
        game_world.clear()

    def test_follows_up_down_and_clamps_to_world(self):
        camera = VerticalCamera(540, 1080)
        for target, expected in ((172, 0), (600, 384), (2000, 540), (100, 0)):
            camera.follow(target)
            self.assertEqual(camera.y, expected)

    def test_screen_coordinates_and_clear_reset_both_axes(self):
        game_world.camera_x, game_world.camera_y = 20, 300
        self.assertEqual(game_world.screen_bb((50, 600, 80, 700)), (30, 300, 60, 400))
        game_world.clear()
        self.assertEqual((game_world.camera_x, game_world.camera_y), (0, 0))

    def test_player_drawing_scrolls_but_muzzle_and_feet_stay_in_world(self):
        player = Player(120, 144, 960, world_height=1080)
        player.y = 700
        player.sprite.image, player.sprite.effect_image = Mock(), Mock()
        player.sprite.draw(player)
        original = player.sprite.image.clip_composite_draw.call_args.args
        muzzle = player.sprite.muzzle(player)
        game_world.camera_y = 300
        player.sprite.draw(player)
        scrolled = player.sprite.image.clip_composite_draw.call_args.args
        self.assertEqual(original[7] - scrolled[7], 300)
        self.assertEqual(player.sprite.muzzle(player), muzzle)
        self.assertEqual(player.y, 700)

    def test_high_world_shot_does_not_expire_at_old_screen_top(self):
        player = Player(120, 144, 960, world_height=1080)
        player.y, player.grounded = 700, False
        player.pressed_keys.update((pico2d.SDLK_a, pico2d.SDLK_UP))
        player.update(.01)
        shot = game_world.objects(game_world.PROJECTILES)[0]
        self.assertGreater(shot.y, 540)
        shot.update(.1)
        self.assertTrue(shot.active)
        self.assertEqual(shot.world_height, 1080)

    def test_optional_ceiling_limits_vertical_arena_player(self):
        player = Player(120, 144, 960, world_height=1080)
        player.y, player.grounded, player.velocity_y = 1050, False, 820
        player.update(.05)
        self.assertLessEqual(player.get_bb()[3], 1080)
        self.assertLessEqual(player.velocity_y, 0)

    def test_doodle_image_uses_camera_height(self):
        doodle = Doodle(300, 700)
        game_world.camera_y = 300
        with patch.object(Doodle, 'image', Mock()):
            doodle.draw()
            self.assertEqual(Doodle.image.draw.call_args.args[:2], (300, 400))

    def test_laser_placeholder_drawing_uses_vertical_offset(self):
        laser = SweepLaser(960, 1080, 144)
        laser.y = 700
        game_world.camera_y = 300
        with patch('pico2d.draw_rectangle') as draw, patch('pico2d.draw_line'):
            laser.draw()
        self.assertEqual(draw.call_args.args[:4], (48, 392, 960, 408))
