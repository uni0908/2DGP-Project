import unittest
from types import SimpleNamespace
from unittest.mock import patch, Mock
import pico2d
from core import game_world, game_framework
from actors.player import Player
from actors.boss1 import Boss1
from items.powerups import ItemPickup, PlayerBomb, RAPID_SHOTS, RAPID_INTERVAL, draw_inventory
from projectiles.bullet import Bullet
from modes import scroll_mode, play_mode, round2_scroll_mode, round2_boss_mode, round3_boss_mode


class PowerupTests(unittest.TestCase):
    def setUp(self):
        game_world.clear()
        self.player = Player(120, 144, 960)
        game_world.add_object(self.player, game_world.ACTORS)

    def tearDown(self):
        game_world.clear()

    def press(self, key):
        self.player.handle_event(SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=key))

    def test_pickup_is_non_solid_collects_once_and_cannot_be_collected_dead(self):
        for kind in ('shield', 'rapid', 'bomb'):
            item = ItemPickup(120, 144, kind, self.player)
            game_world.add_object(item, game_world.PICKUPS)
            game_world.update(.01)
            item.update(.01)
            self.assertEqual(self.player.inventory[kind], 1)
            self.assertNotIn(item, game_world.objects(game_world.PICKUPS))
        self.assertFalse(game_world.objects(game_world.TERRAIN))
        self.player.hp = 0
        item = ItemPickup(120, 144, 'bomb', self.player)
        item.update(.1)
        self.assertTrue(item.active)

    def test_empty_inventory_and_keyboard_repeat_do_not_consume(self):
        for key in (pico2d.SDLK_1, pico2d.SDLK_2, pico2d.SDLK_3):
            self.press(key)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
        self.player.clear_input()
        self.player.inventory['bomb'] = 2
        self.press(pico2d.SDLK_3)
        self.press(pico2d.SDLK_3)
        self.assertEqual(self.player.inventory['bomb'], 1)
        self.assertEqual(len(game_world.objects(game_world.PROJECTILES)), 1)

    def test_shield_blocks_one_attack_then_expires_with_contact_grace(self):
        self.player.inventory['shield'] = 2
        self.press(pico2d.SDLK_1)
        self.player.clear_input()
        self.press(pico2d.SDLK_1)
        self.assertEqual(self.player.inventory['shield'], 1)
        shot = Bullet(200, self.player.y, -1, 'enemy', 960)
        shot.update(.5)
        self.assertFalse(shot.active)
        self.assertEqual(self.player.hp, 5)
        self.assertFalse(self.player.shield_active)
        self.player.take_damage(1)
        self.assertEqual(self.player.hp, 5)
        self.player.update(1.01)
        self.player.take_damage(1)
        self.assertEqual(self.player.hp, 4)

    def test_rapid_consumes_exactly_thirty_actual_shots_and_restores_interval(self):
        self.player.inventory['rapid'] = 2
        self.press(pico2d.SDLK_2)
        self.player.clear_input()
        self.press(pico2d.SDLK_2)
        self.assertEqual(self.player.inventory['rapid'], 1)
        self.player.update(5)
        self.assertEqual(self.player.rapid_ammo, RAPID_SHOTS)
        self.press(pico2d.SDLK_a)
        for index in range(RAPID_SHOTS):
            self.player.update(self.player.fire_timer + .001)
            self.assertEqual(self.player.rapid_ammo, RAPID_SHOTS - index - 1)
            self.assertAlmostEqual(self.player.fire_timer,
                                   RAPID_INTERVAL if index < RAPID_SHOTS - 1 else self.player.FIRE_INTERVAL)
        self.assertEqual(len(game_world.objects(game_world.PROJECTILES)), RAPID_SHOTS)
        self.player.update(self.player.FIRE_INTERVAL + .001)
        self.assertEqual(self.player.rapid_ammo, 0)
        self.assertEqual(len(game_world.objects(game_world.PROJECTILES)), RAPID_SHOTS + 1)

    def test_bomb_has_direction_and_single_target_damage_without_bypassing_protection(self):
        boss = Boss1(960, 540, 144, shuffle_patterns=False)
        game_world.add_object(boss, game_world.ACTORS)
        self.player.inventory['bomb'] = 1
        self.press(pico2d.SDLK_3)
        bomb, = game_world.objects(game_world.PROJECTILES)
        self.assertIsInstance(bomb, PlayerBomb)
        bomb.update(2)
        self.assertEqual(boss.hp, 20)
        bomb.update(2)
        self.assertEqual(boss.hp, 20)
        self.player.facing = -1
        bomb = PlayerBomb(self.player)
        self.assertLess(bomb.velocity_x, 0)
        bomb.update(3)
        self.assertFalse(bomb.active)

    def test_inventory_state_is_copied_and_legacy_state_still_loads(self):
        self.player.inventory['bomb'] = 3
        self.player.shield_active, self.player.rapid_ammo = True, 17
        state = self.player.export_state()
        other = Player(120, 144, 960)
        other.restore_state(state)
        other.inventory['bomb'] -= 1
        self.assertEqual(state['inventory']['bomb'], 3)
        self.assertEqual((other.shield_active, other.rapid_ammo), (True, 17))
        other.restore_state({'hp': 2, 'doodle_count': 4, 'eraser_count': 6})
        self.assertEqual(other.inventory, {'shield': 0, 'rapid': 0, 'bomb': 0})
        self.assertFalse(other.shield_active)

    def test_pickups_bomb_shield_and_hud_render(self):
        self.player.shield_active = True
        self.player.x += .25
        with patch('pico2d.draw_rectangle'), patch('pico2d.draw_line'), patch('pico2d.draw_circle') as circle, patch.object(self.player.sprite, 'draw'):
            for kind in ('shield', 'rapid', 'bomb'):
                ItemPickup(120, 144, kind, self.player).draw()
            PlayerBomb(self.player).draw()
            self.player.draw()
            self.assertTrue(all(isinstance(value, int) for value in circle.call_args.args[:3]))
            draw_inventory(self.player, Mock())

    def test_bomb_respects_doodle_and_offscreen_boss_protection(self):
        from items.doodle import Doodle
        from actors.boss2 import Boss2
        doodle = Doodle(300, self.player.y)
        game_world.add_object(doodle, game_world.TERRAIN)
        bomb = PlayerBomb(self.player)
        bomb.update(.5)
        self.assertFalse(bomb.active)
        self.assertEqual(doodle.hp, 10)
        game_world.clear()
        boss = Boss2(self.player)
        boss.enabled = True
        game_world.add_object(boss, game_world.ACTORS)
        bomb = PlayerBomb(self.player)
        bomb.y = boss.y
        bomb.update(2)
        self.assertEqual(boss.hp, boss.MAX_HP)

    def test_dash_does_not_spend_rapid_ammo(self):
        self.player.rapid_ammo = 30
        self.press(pico2d.SDLK_a)
        self.press(pico2d.SDLK_LSHIFT)
        self.player.update(self.player.DASH_DURATION)
        self.assertEqual(self.player.rapid_ammo, 30)
        self.assertFalse(game_world.objects(game_world.PROJECTILES))


class PowerupModeTests(unittest.TestCase):
    def tearDown(self):
        for mode in (scroll_mode, play_mode, round2_scroll_mode, round2_boss_mode, round3_boss_mode):
            mode.exit()
        game_framework.next_mode = None
        game_framework.next_arguments = {}

    def test_pickup_layout_restart_and_both_scroll_modes_allow_number_keys(self):
        for mode in (scroll_mode, round2_scroll_mode):
            mode.enter()
            self.assertEqual(len(game_world.objects(game_world.PICKUPS)), 6)
            pickup = game_world.objects(game_world.PICKUPS)[0]
            mode.player.x = pickup.x
            mode.update(.01)
            self.assertEqual(mode.player.inventory['shield'], 1)
            mode.handle_events([SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_1)])
            self.assertTrue(mode.player.shield_active)
            mode.enter()
            self.assertFalse(mode.player.shield_active)
            self.assertEqual(len(game_world.objects(game_world.PICKUPS)), 6)
            mode.exit()

    def test_full_connected_path_preserves_inventory_and_active_effects(self):
        scroll_mode.enter()
        player = scroll_mode.player
        player.inventory['bomb'] = 3
        player.shield_active, player.rapid_ammo = True, 17
        for obj in game_world.objects(game_world.ACTORS):
            if obj is not player:
                game_world.remove_object(obj)
        player.x = scroll_mode.WORLD_WIDTH - player.WIDTH / 2
        scroll_mode.update(.01)
        state = game_framework.next_arguments['player_state']
        play_mode.enter(state)
        play_mode.enemy.take_damage(30)
        play_mode.update(1)
        state = game_framework.next_arguments['player_state']
        round2_scroll_mode.enter(state)
        round2_scroll_mode.player.x = 1902
        round2_scroll_mode.update(.01)
        state = game_framework.next_arguments['player_state']
        round2_boss_mode.enter(state)
        player = round2_boss_mode.player
        self.assertEqual((player.inventory['bomb'], player.shield_active, player.rapid_ammo), (3, True, 17))

    def test_intro_phase_change_and_death_ignore_item_keys(self):
        for mode in (round2_boss_mode, round3_boss_mode):
            mode.enter()
            mode.player.inventory['bomb'] = 2
            if mode is round3_boss_mode:
                mode.enemy.take_damage(100)
            event = SimpleNamespace(type=pico2d.SDL_KEYDOWN, key=pico2d.SDLK_3)
            mode.handle_events([event])
            self.assertEqual(mode.player.inventory['bomb'], 2)
        round3_boss_mode.enter()
        round3_boss_mode.player.hp = 0
        round3_boss_mode.player.inventory['bomb'] = 2
        round3_boss_mode.handle_events([event])
        self.assertFalse(game_world.objects(game_world.PROJECTILES))
