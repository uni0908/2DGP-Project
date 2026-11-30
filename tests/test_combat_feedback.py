import unittest
from core import combat_feedback, game_world


class CombatFeedbackTests(unittest.TestCase):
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
