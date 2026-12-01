import unittest
from types import SimpleNamespace
import pico2d
from actors.player import Player
from projectiles.bullet import Bullet
from core import combat_feedback, game_world


class CombatFeedbackTests(unittest.TestCase):
    def test_only_successful_parry_freezes_once(self):
        game_world.clear()
        player = Player(200, 144, 960)
        player.grounded = False
        player.handle_event(SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_SPACE))
        self.assertEqual(combat_feedback.stop_remaining, 0)
        bullet = Bullet(player.x, player.y, -1, 'enemy', 960, parry_reward='doodle')
        self.assertTrue(player.try_parry(bullet))
        self.assertEqual(combat_feedback.stop_remaining, .07)
        combat_feedback.advance(.02)
        self.assertFalse(player.try_parry(bullet))
        self.assertAlmostEqual(combat_feedback.stop_remaining, .05)

    def tearDown(self):
        game_world.clear()

    def test_hit_stop_consumes_real_time_and_preserves_remainder(self):
        combat_feedback.reset()
        combat_feedback.hit_stop(.065)
        self.assertEqual(combat_feedback.advance(.04), 0)
        self.assertAlmostEqual(combat_feedback.advance(.04), .015)
        self.assertAlmostEqual(combat_feedback.advance(.04), .04)

    def test_shake_changes_only_render_coordinates_and_clears(self):
        game_world.clear()
        game_world.camera_x, game_world.camera_y = 200, 300
        combat_feedback.shake(.75, 9)
        combat_feedback.advance(.03)
        self.assertNotEqual((game_world.screen_x(400), game_world.screen_y(500)), (200, 200))
        self.assertEqual((game_world.camera_x, game_world.camera_y), (200, 300))
        combat_feedback.advance(1)
        self.assertEqual((game_world.screen_x(400), game_world.screen_y(500)), (200, 200))
        combat_feedback.shake()
        combat_feedback.hit_stop(.1)
        game_world.clear()
        self.assertEqual(combat_feedback.offset(), (0, 0))
        self.assertEqual(combat_feedback.advance(.03), .03)
