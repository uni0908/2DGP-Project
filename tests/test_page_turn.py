import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
import pico2d
from core import game_framework
from graphics.page_turn import PageTurn


class PageTurnTests(unittest.TestCase):
    def tearDown(self):
        game_framework.page_turn = None
        game_framework.current_mode = game_framework.next_mode = None
        game_framework.next_arguments = {}

    def test_switch_once_only_when_paper_covers_every_row(self):
        turn = PageTurn()
        self.assertFalse(turn.update(.39))
        self.assertTrue(turn.update(.01))
        for y in range(540):
            left, right = turn.row_bounds(y)
            self.assertAlmostEqual(left, 0, delta=1e-6)
            self.assertEqual(right, 960)
        self.assertFalse(turn.update(.4))
        self.assertTrue(turn.finished)
        self.assertEqual(turn.row_bounds(270), (0, 0))

    def test_primitive_draw_and_single_presentation_order(self):
        turn = PageTurn()
        turn.image = Mock()
        turn.update(.2)
        with patch('pico2d.draw_rectangle'):
            turn.draw()
        self.assertGreater(turn.image.clip_draw.call_count, 0)
        turn.draw = Mock()
        game_framework.page_turn = turn
        with patch('pico2d.update_canvas') as present:
            game_framework.present_frame()
            turn.draw.assert_called_once()
            present.assert_called_once()

    def test_transition_ignores_shortcuts_and_input_and_closes_safely(self):
        first, second, unwanted = Mock(), Mock(), Mock()
        first.handle_events.return_value = second.handle_events.return_value = None
        first.player = Mock()
        events = [[], [SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_F2)],
                  [SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_F3)],
                  *([[]] * 15), [SimpleNamespace(type=pico2d.SDL_QUIT)]]
        with patch('pico2d.get_events', side_effect=events), patch('pico2d.delay'), patch.object(game_framework, 'perf_counter', side_effect=[i * .05 for i in range(30)]):
            game_framework.run(first, {pico2d.SDLK_F2: second, pico2d.SDLK_F3: unwanted})
        first.player.clear_input.assert_called_once()
        self.assertEqual(first.update.call_count, 1)
        self.assertEqual(second.update.call_count, 1)
        second.enter.assert_called_once()
        unwanted.enter.assert_not_called()
        self.assertIsNone(game_framework.page_turn)

    def test_escape_can_quit_during_turn_before_entering_next_mode(self):
        first, second = Mock(), Mock()
        events = [[SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_F2)],
                  [SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_ESCAPE)]]
        with patch('pico2d.get_events', side_effect=events), patch('pico2d.delay'), patch.object(game_framework, 'perf_counter', side_effect=[0, .05, .1]):
            game_framework.run(first, {pico2d.SDLK_F2: second})
        second.enter.assert_not_called()
        first.exit.assert_called_once()
        self.assertIsNone(game_framework.next_mode)

    def test_automatic_progression_keeps_enter_arguments_and_freezes_old_scene(self):
        first, second = Mock(), Mock()
        first.handle_events.return_value = second.handle_events.return_value = None
        state = {'hp': 3, 'inventory': {'bomb': 2}, 'rapid_ammo': 17}
        first.update.side_effect = lambda dt: game_framework.change_mode(second, player_state=state)
        events = [[]] * 20 + [[SimpleNamespace(type=pico2d.SDL_QUIT)]]
        with patch('pico2d.get_events', side_effect=events), patch('pico2d.delay'), patch.object(game_framework, 'perf_counter', side_effect=[i * .05 for i in range(30)]):
            game_framework.run(first)
        self.assertEqual(first.update.call_count, 1)
        second.enter.assert_called_once_with(player_state=state)
        self.assertGreater(second.update.call_count, 0)
