import unittest

import pico2d
from actors.player import Player
from core import game_world
from graphics.player_effects import PencilSpark
from projectiles.bullet import Bullet


class PlayerEffectsTests(unittest.TestCase):
    def setUp(self):
        game_world.clear()
        self.player = Player(200, 144, 3600)

    def tearDown(self):
        game_world.clear()

    def test_only_actual_damage_emits_hit_effect(self):
        self.player.take_damage(1)
        self.player.take_damage(1)
        self.assertEqual(len(game_world.objects(game_world.EFFECTS)), 1)
        self.player.invincibility_timer = 0
        self.player.shield_active = True
        self.player.take_damage(1)
        self.assertEqual(len(game_world.objects(game_world.EFFECTS)), 1)

    def test_shooting_and_successful_parry_emit_and_expire(self):
        self.player.pressed_keys.add(pico2d.SDLK_a)
        self.player.update(.01)
        self.player.clear_input()
        self.player.grounded = False
        self.player.parry_timer = self.player.PARRY_WINDOW
        bullet = Bullet(self.player.x, self.player.y, -1, 'enemy', 3600,
                        parry_reward='doodle')
        self.assertTrue(self.player.try_parry(bullet))
        self.assertFalse(self.player.try_parry(bullet))
        effects = game_world.objects(game_world.EFFECTS)
        self.assertEqual(len(effects), 2)
        self.assertTrue(all(isinstance(effect, PencilSpark) for effect in effects))
        for effect in effects:
            effect.update(.21)
        self.assertFalse(game_world.objects(game_world.EFFECTS))
