"""패턴 변경 중 위치 연속성과 발사 대기 검사."""

import unittest
from core import game_world
from actors.boss1 import Boss1


class Boss1TransitionTests(unittest.TestCase):
    def tearDown(self):
        game_world.clear()

    def test_pattern_change_returns_smoothly_then_waits_before_firing(self):
        boss = Boss1(960, 540, 144, shuffle_patterns=False)
        boss.start_pattern('normal')
        boss.y = boss.max_y
        old_bounds = boss.get_bb()
        boss.choose_next_pattern()
        self.assertEqual(boss.get_bb(), old_bounds)
        boss.update(boss.TRANSITION_MOVE_TIME / 2)
        self.assertAlmostEqual(boss.y, (boss.max_y + boss.min_y) / 2)
        self.assertAlmostEqual(boss.get_bb()[1], boss.y - boss.HEIGHT / 2)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        boss.update(boss.TRANSITION_MOVE_TIME / 2 + .1)
        self.assertEqual(boss.y, boss.min_y)
        self.assertEqual(boss.state_time, 0)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        boss.update(boss.TRANSITION_HOLD_TIME)
        self.assertEqual(boss.homing_shots, 1)

    def test_all_pattern_changes_preserve_position_and_take_damage(self):
        for pattern in ('normal', 'homing', 'laser', 'barrage'):
            with self.subTest(pattern=pattern):
                boss = Boss1(960, 540, 144, shuffle_patterns=False)
                boss.start_pattern(pattern)
                boss.y = boss.min_y + 50
                boss.choose_next_pattern()
                self.assertEqual(boss.y, boss.min_y + 50)
                boss.take_damage(1)
                self.assertEqual(boss.hp, 29)
                previous_y = boss.y
                for _ in range(120):
                    boss.update(.01)
                    self.assertLessEqual(abs(boss.y - previous_y), 1)
                    previous_y = boss.y
                self.assertAlmostEqual(boss.y, boss.min_y)
                game_world.clear()
