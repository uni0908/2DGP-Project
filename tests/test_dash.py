"""대시의 거리·착지·사격·피격과 큰 시간 간격을 검사한다."""

import unittest
from types import SimpleNamespace

import pico2d
from core import game_world
from actors.player import Player
from items.doodle import Doodle
from projectiles.bullet import Bullet
from graphics.player_sprite import PlayerSprite
from modes import scroll_mode, play_mode


class DashTests(unittest.TestCase):
    def setUp(self):
        game_world.clear()
        self.player = Player(400, 144, 3600)
        game_world.add_object(self.player, game_world.ACTORS)

    def tearDown(self):
        game_world.clear()

    def key(self, key, pressed=True):
        self.player.handle_event(SimpleNamespace(type=pico2d.SDL_KEYDOWN if pressed else pico2d.SDL_KEYUP,
                                                key=key))

    def test_exact_dash_distance_both_directions_and_large_dt(self):
        for direction in (-1, 1):
            with self.subTest(direction=direction):
                self.player.x, self.player.facing = 400, direction
                self.key(pico2d.SDLK_LSHIFT, False)
                self.key(pico2d.SDLK_LSHIFT)
                self.player.update(.3)
                self.assertAlmostEqual(self.player.x, 400 + direction * 140)
                self.assertFalse(self.player.dashing)
                self.assertEqual(self.player.get_bb()[1], 144)

    def test_repeat_key_does_not_restart_and_opposite_input_does_not_turn_dash(self):
        self.key(pico2d.SDLK_LSHIFT)
        self.player.update(.05)
        self.key(pico2d.SDLK_LEFT)
        self.key(pico2d.SDLK_LSHIFT)
        self.assertAlmostEqual(self.player.dash_timer, .1)
        self.assertEqual(self.player.facing, 1)
        self.player.update(.1)
        self.assertAlmostEqual(self.player.x, 540)
        self.assertEqual(self.player.facing, 1)
        self.key(pico2d.SDLK_LSHIFT)
        self.assertFalse(self.player.dashing)

    def test_direction_held_when_pressing_shift_selects_dash_direction(self):
        self.key(pico2d.SDLK_LEFT)
        self.key(pico2d.SDLK_LSHIFT)
        self.assertEqual(self.player.dash_direction, -1)

    def test_only_one_air_dash_until_landing_and_gravity_continues(self):
        self.key(pico2d.SDLK_SPACE)
        self.player.update(.1)
        velocity = self.player.velocity_y
        self.key(pico2d.SDLK_LSHIFT)
        self.player.update(.15)
        self.assertAlmostEqual(self.player.velocity_y, velocity - self.player.GRAVITY * .15)
        self.key(pico2d.SDLK_LSHIFT, False)
        self.key(pico2d.SDLK_LSHIFT)
        self.assertFalse(self.player.dashing)
        self.player.update(1)
        self.assertTrue(self.player.grounded)
        self.assertFalse(self.player.air_dash_used)
        self.key(pico2d.SDLK_LSHIFT, False)
        self.key(pico2d.SDLK_LSHIFT)
        self.assertTrue(self.player.dashing)

    def test_wall_and_world_boundary_stop_dash_without_tunneling(self):
        wall = Doodle(480, 172)
        game_world.add_object(wall, game_world.TERRAIN)
        self.key(pico2d.SDLK_LSHIFT)
        self.player.update(.15)
        self.assertEqual(self.player.get_bb()[2], wall.get_bb()[0])
        self.assertFalse(self.player.dashing)
        game_world.clear()
        self.player.x = 3580
        self.key(pico2d.SDLK_LSHIFT, False)
        self.key(pico2d.SDLK_LSHIFT)
        self.player.update(.15)
        self.assertEqual(self.player.x, 3582)
        self.assertFalse(self.player.dashing)

    def test_fire_pauses_then_resumes_without_releasing_a(self):
        self.key(pico2d.SDLK_a)
        self.key(pico2d.SDLK_LSHIFT)
        self.assertEqual(PlayerSprite.state(self.player), 'run_lowered')
        self.player.update(.15)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.player.update(.01)
        self.assertEqual(len(game_world.objects(game_world.PROJECTILES)), 1)

    def test_dash_has_no_invincibility_and_focus_loss_cancels_it(self):
        self.key(pico2d.SDLK_LSHIFT)
        self.assertEqual(self.player.invincibility_timer, 0)
        bullet = Bullet(self.player.x, self.player.y, -1, 'enemy', 3600)
        bullet.update(.01)
        self.assertEqual(self.player.hp, 4)
        self.player.clear_input()
        self.assertFalse(self.player.dashing)
        x = self.player.x
        self.player.update(.1)
        self.assertEqual(self.player.x, x)

    def test_dead_player_cannot_dash_and_death_cancels_active_dash(self):
        self.key(pico2d.SDLK_LSHIFT)
        self.player.take_damage(5)
        self.assertFalse(self.player.dashing)
        self.assertFalse(self.player.start_dash())

    def test_landing_on_doodle_restores_air_dash(self):
        platform = Doodle(540, 220)
        game_world.add_object(platform, game_world.TERRAIN)
        self.player.y = 299
        self.player.grounded = False
        self.player.velocity_y = -100
        self.key(pico2d.SDLK_LSHIFT)
        self.player.update(.15)
        self.assertTrue(self.player.grounded)
        self.assertFalse(self.player.air_dash_used)
        self.assertEqual(self.player.get_bb()[1], platform.get_bb()[3])

    def test_ground_dash_off_platform_consumes_air_use_and_focus_does_not_restore_it(self):
        platform = Doodle(400, 220)
        game_world.add_object(platform, game_world.TERRAIN)
        self.player.y = platform.get_bb()[3] + self.player.HEIGHT / 2
        self.key(pico2d.SDLK_LSHIFT)
        self.player.update(.15)
        self.assertFalse(self.player.grounded)
        self.assertTrue(self.player.air_dash_used)
        self.player.clear_input()
        self.key(pico2d.SDLK_LSHIFT)
        self.assertFalse(self.player.dashing)

    def test_both_modes_forward_shift_and_focus_loss_stops_dash(self):
        for mode in (scroll_mode, play_mode):
            with self.subTest(mode=mode.__name__):
                mode.enter()
                try:
                    start = mode.player.x
                    mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN,
                                                        key=pico2d.SDLK_LSHIFT)])
                    mode.update(.05)
                    self.assertAlmostEqual(mode.player.x - start, 140 / 3)
                    mode.handle_events([SimpleNamespace(type=pico2d.SDL_WINDOWEVENT,
                                                        event=pico2d.SDL_WINDOWEVENT_FOCUS_LOST)])
                    self.assertFalse(mode.player.dashing)
                finally:
                    mode.exit()
