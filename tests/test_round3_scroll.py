import unittest
from types import SimpleNamespace
from unittest.mock import patch
import pico2d
from core import game_world, game_framework
from modes import round2_boss_mode as boss2, round3_scroll_mode as scroll, round3_boss_mode as ufo
from projectiles.bullet import Bullet


class Round3ScrollTests(unittest.TestCase):
    def setUp(self):
        game_framework.current_mode = game_framework.next_mode = None
        game_framework.next_arguments = {}

    def tearDown(self):
        boss2.exit()
        scroll.exit()
        ufo.exit()
        game_framework.current_mode = game_framework.next_mode = None
        game_framework.next_arguments = {}

    def key(self, key):
        scroll.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=key)])

    def test_boss2_to_blank_scroll_to_ufo_preserves_complete_player_state(self):
        boss2.enter()
        game_framework.current_mode = boss2
        boss2.update(boss2.reveal.DURATION)
        boss2.player.y = 800
        boss2.update(0)
        player = boss2.player
        player.hp, player.doodle_count, player.eraser_count = 2, 7, 6
        player.inventory = {'shield': 1, 'rapid': 2, 'bomb': 3}
        player.shield_active, player.rapid_ammo = True, 17
        expected = player.export_state()
        game_world.add_object(Bullet(500, 500, -1, 'enemy', 960), game_world.PROJECTILES)
        boss2.enemy.take_damage(100)
        boss2.update(boss2.ROUND_CLEAR_DELAY - .01)
        self.assertIsNone(game_framework.next_mode)
        with patch.object(game_framework, 'change_mode', wraps=game_framework.change_mode) as change:
            boss2.update(.02)
            boss2.update(1)
            change.assert_called_once()
        self.assertIs(game_framework.next_mode, scroll)
        game_framework.apply_mode_change()
        self.assertEqual(scroll.player.export_state(), expected)
        self.assertEqual(game_world.camera_y, 0)
        self.assertEqual(game_world.objects(game_world.ACTORS), (scroll.player,))
        for layer in (game_world.TERRAIN, game_world.PROJECTILES, game_world.PICKUPS, game_world.EFFECTS):
            self.assertFalse(game_world.objects(layer))
        scroll.player.x = scroll.WORLD_WIDTH - scroll.player.WIDTH / 2
        with patch.object(game_framework, 'change_mode', wraps=game_framework.change_mode) as change:
            scroll.update(.01)
            scroll.update(1)
            change.assert_called_once()
        self.assertEqual(game_world.camera_x, scroll.WORLD_WIDTH - scroll.WINDOW_WIDTH)
        self.assertIs(game_framework.next_mode, ufo)
        game_framework.apply_mode_change()
        self.assertEqual(ufo.player.export_state(), expected)
        self.assertEqual(ufo.enemy.phase, 1)
        self.assertEqual((game_world.camera_x, game_world.camera_y), (0, 0))

    def test_blank_scroll_blocks_sd_allows_numbers_and_restarts(self):
        scroll.enter()
        for key in (pico2d.SDLK_s, pico2d.SDLK_d):
            self.key(key)
        self.assertEqual((scroll.player.doodle_count, scroll.player.eraser_count), (10, 10))
        scroll.player.inventory['shield'] = 1
        self.key(pico2d.SDLK_1)
        self.assertTrue(scroll.player.shield_active)
        scroll.player.x = 1200
        scroll.update(0)
        self.assertGreater(game_world.camera_x, 0)
        self.key(pico2d.SDLK_r)
        self.assertEqual(game_world.camera_x, 0)
        self.assertFalse(scroll.player.shield_active)
        self.assertEqual(sum(scroll.player.inventory.values()), 0)

    def test_death_in_boss2_clear_wait_or_at_scroll_end_blocks_transition(self):
        boss2.enter()
        boss2.update(boss2.reveal.DURATION)
        boss2.enemy.hp = 0
        boss2.player.hp = 0
        boss2.update(2)
        self.assertTrue(boss2.game_over)
        self.assertIsNone(game_framework.next_mode)
        scroll.enter()
        scroll.player.x, scroll.player.hp = 1902, 0
        scroll.update(.01)
        self.assertTrue(scroll.game_over)
        self.assertIsNone(game_framework.next_mode)

    def test_f5_remains_ufo_and_f6_opens_blank_scroll(self):
        import main
        with patch('pico2d.open_canvas'), patch('pico2d.close_canvas'), patch('core.audio.initialize'), patch.object(game_framework, 'run') as run:
            main.main()
        shortcuts = run.call_args.args[1]
        self.assertIs(shortcuts[pico2d.SDLK_F5], ufo)
        self.assertIs(shortcuts[pico2d.SDLK_F6], scroll)
