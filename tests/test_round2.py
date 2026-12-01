"""2라운드 맵 연결·세로 전장·자원 유지와 임시 발판 등반 검사."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pico2d
from core import game_framework, game_world
from modes import round2_scroll_mode as scroll, round2_boss_mode as boss
from modes import play_mode
from items.platform import Platform
from items.doodle import Doodle
from items.eraser import Eraser
from actors.boss2 import Boss2


class Round2Tests(unittest.TestCase):
    def setUp(self):
        game_framework.current_mode = game_framework.next_mode = None
        game_framework.next_arguments = {}

    def tearDown(self):
        scroll.exit()
        boss.exit()
        play_mode.exit()
        game_framework.current_mode = game_framework.next_mode = None
        game_framework.next_arguments = {}

    def key(self, mode, key, pressed=True):
        mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN if pressed else pico2d.SDL_KEYUP,
                                            key=key)])

    def ready_boss(self):
        boss.enter()
        boss.update(boss.reveal.DURATION)
        boss.enemy.enabled = False  # 지형·아이템 검사는 보스 공격과 분리한다.

    def test_scroll_is_empty_1920_world_and_items_are_not_used(self):
        scroll.enter()
        self.assertEqual(scroll.player.world_width, 1920)
        self.assertEqual(game_world.objects(game_world.ACTORS), (scroll.player,))
        for key in (pico2d.SDLK_s, pico2d.SDLK_d):
            self.key(scroll, key)
        self.assertFalse(game_world.objects(game_world.TERRAIN))
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.assertEqual((scroll.player.doodle_count, scroll.player.eraser_count), (10, 10))

    def test_two_flat_arena_copies_keep_original_scale_and_camera_alignment(self):
        scroll.enter()
        scroll.player.x = 1100
        scroll.update(0)
        images = tuple(Mock() for _ in range(3))
        with patch.object(scroll.background, 'images', images), patch.object(scroll, 'font', Mock()), \
                patch.object(scroll.health_bar, 'resource_font', Mock()), \
                patch.object(scroll.health_bar, 'draw'), patch.object(game_world, 'draw'), \
                patch('pico2d.clear_canvas'), patch('pico2d.update_canvas'):
            scroll.draw()
        for image in images:
            calls = image.clip_draw.call_args_list
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0].args[:4], (0, 0, 960, 540))
            self.assertEqual(calls[1].args[4] - calls[0].args[4], 960)
            self.assertEqual(calls[0].args[4:6], (-236, 270))

    def test_scroll_end_enters_vertical_arena_preserving_health_inventory(self):
        scroll.enter({'hp': 3, 'doodle_count': 4, 'eraser_count': 7})
        game_framework.current_mode = scroll
        scroll.player.x = 1902
        scroll.update(.01)
        self.assertIs(game_framework.next_mode, boss)
        game_framework.apply_mode_change()
        self.assertEqual((boss.player.hp, boss.player.doodle_count, boss.player.eraser_count), (3, 4, 7))
        self.assertEqual((boss.player.world_width, boss.player.world_height), (960, 1080))
        self.assertEqual((game_world.camera_x, game_world.camera_y), (0, 0))
        self.assertEqual(sum(isinstance(obj, Platform) for obj in game_world.objects(game_world.TERRAIN)), 0)
        self.assertTrue(any(isinstance(obj, Boss2) for obj in game_world.objects(game_world.ACTORS)))
        self.assertFalse(boss.reveal.finished)

    def test_vertical_camera_tracks_player_and_resets_when_leaving(self):
        self.ready_boss()
        boss.player.y = 800
        boss.update(0)
        self.assertEqual(game_world.camera_y, 540)
        boss.player.y = 400
        boss.update(0)
        self.assertEqual(game_world.camera_y, 184)
        boss.exit()
        scroll.enter()
        self.assertEqual((game_world.camera_x, game_world.camera_y), (0, 0))

    def test_vertical_arena_allows_doodle_use_and_eraser_recovery(self):
        self.ready_boss()
        self.key(boss, pico2d.SDLK_s)
        self.assertEqual(boss.player.doodle_count, 9)
        self.assertEqual(sum(isinstance(obj, Doodle) for obj in game_world.objects(game_world.TERRAIN)), 1)
        self.key(boss, pico2d.SDLK_d)
        boss.update(.2)
        self.assertEqual((boss.player.doodle_count, boss.player.eraser_count), (10, 9))
        self.assertEqual(len(game_world.objects(game_world.TERRAIN)), 0)

    def test_actual_jumps_and_own_doodles_allow_climbing_and_returning(self):
        self.ready_boss()
        for _ in range(5):
            self.key(boss, pico2d.SDLK_SPACE)
            boss.update(.4)
            self.key(boss, pico2d.SDLK_DOWN)
            self.key(boss, pico2d.SDLK_s)
            self.key(boss, pico2d.SDLK_s, False)
            self.key(boss, pico2d.SDLK_DOWN, False)
            boss.update(.3)
            self.key(boss, pico2d.SDLK_SPACE, False)
            self.assertTrue(boss.player.grounded)
        self.assertGreater(boss.player.get_bb()[1], 900)
        self.assertEqual(game_world.camera_y, 540)
        self.assertEqual(boss.player.doodle_count, 5)
        for _ in range(5):
            self.key(boss, pico2d.SDLK_DOWN)
            self.key(boss, pico2d.SDLK_d)
            boss.update(.6)
            self.key(boss, pico2d.SDLK_d, False)
            self.key(boss, pico2d.SDLK_DOWN, False)
        self.assertAlmostEqual(boss.player.get_bb()[1], boss.GROUND_Y)
        self.assertEqual(boss.player.doodle_count, 10)

    def test_airborne_eraser_renders_with_vertical_camera(self):
        for downward in (False, True):
            with self.subTest(downward=downward):
                self.ready_boss()
                boss.player.y = 800
                boss.player.grounded = False
                boss.update(0)
                if downward:
                    self.key(boss, pico2d.SDLK_DOWN)
                self.key(boss, pico2d.SDLK_d)
                boss.update(.01)
                eraser, = [obj for obj in game_world.objects(game_world.PROJECTILES)
                           if isinstance(obj, Eraser)]
                self.assertEqual(eraser.downward, downward)
                with patch('items.eraser.pico2d.draw_rectangle') as draw:
                    eraser.draw()
                x, y = eraser.x, eraser.y - game_world.camera_y
                draw.assert_called_once_with(x - 10, y - 6, x + 10, y + 6,
                                             220, 100, 140, filled=True)

    def test_restart_resets_vertical_camera_without_fixed_platforms(self):
        self.ready_boss()
        boss.player.y = 800
        boss.update(0)
        self.key(boss, pico2d.SDLK_r)
        self.assertEqual(game_world.camera_y, 0)
        self.assertEqual(boss.player.get_bb()[1], 144)
        self.assertEqual(len(game_world.objects(game_world.TERRAIN)), 0)

    def test_game_over_does_not_enter_boss_and_restart_clears_it(self):
        scroll.enter()
        scroll.player.x, scroll.player.hp = 1902, 0
        scroll.update(.01)
        self.assertTrue(scroll.game_over)
        self.assertIsNone(game_framework.next_mode)
        self.key(scroll, pico2d.SDLK_r)
        self.assertFalse(scroll.game_over)
        self.assertEqual(scroll.player.hp, 5)

    def test_boss1_clear_waits_for_death_then_carries_state_through_round2(self):
        play_mode.enter({'hp': 2, 'doodle_count': 6, 'eraser_count': 8})
        game_framework.current_mode = play_mode
        play_mode.enemy.take_damage(play_mode.enemy.hp)
        play_mode.update(.4)
        self.assertIsNone(game_framework.next_mode)
        play_mode.update(.39)
        self.assertIsNone(game_framework.next_mode)
        play_mode.update(.02)
        self.assertIs(game_framework.next_mode, scroll)
        game_framework.apply_mode_change()
        self.assertEqual((scroll.player.hp, scroll.player.doodle_count, scroll.player.eraser_count), (2, 6, 8))
        scroll.player.x = 1902
        scroll.update(.01)
        game_framework.apply_mode_change()
        self.assertIs(game_framework.current_mode, boss)
        self.assertEqual((boss.player.hp, boss.player.doodle_count, boss.player.eraser_count), (2, 6, 8))

    def test_player_death_during_boss_clear_does_not_start_round2(self):
        play_mode.enter()
        play_mode.enemy.take_damage(play_mode.enemy.hp)
        play_mode.player.hp = 0
        play_mode.update(.01)
        self.assertTrue(play_mode.game_over)
        self.assertIsNone(game_framework.next_mode)

    def test_boss_clear_requests_transition_once_and_restart_resets_timer(self):
        play_mode.enter()
        play_mode.enemy.take_damage(play_mode.enemy.hp)
        with patch.object(game_framework, 'change_mode') as transition:
            play_mode.update(.81)
            play_mode.update(1)
            transition.assert_called_once()
        play_mode.enter()
        self.assertEqual(play_mode.clear_timer, 0)
        self.assertFalse(play_mode.transition_requested)
