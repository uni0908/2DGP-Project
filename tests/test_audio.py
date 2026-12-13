import unittest
from unittest.mock import Mock, patch

from core import audio, game_world
from actors.player import Player


class AudioTests(unittest.TestCase):
    def tearDown(self):
        audio.shutdown()
        game_world.clear()

    def test_load_once_and_reuse_for_repeated_playback(self):
        sounds = [Mock() for _ in range(len(audio.VOLUMES) + len(audio.ENEMY_SOUNDS))]
        with patch('core.audio.pico2d.load_wav', side_effect=sounds) as loader, patch('core.audio.monotonic', side_effect=[0, .1]):
            audio.initialize()
            audio.play('shoot')
            audio.play('shoot')
            self.assertEqual(loader.call_count, len(sounds))
            self.assertEqual(sounds[0].play.call_count, 2)
            sounds[0].set_volume.assert_called_once_with(audio.VOLUMES['shoot'])
        audio.shutdown()
        audio.play('shoot')
        self.assertEqual(sounds[0].play.call_count, 2)

    def test_music_loops_and_switches_without_restarting_same_track(self):
        first, second = Mock(), Mock()
        with patch('core.audio.pico2d.load_wav', return_value=Mock()), patch(
                'core.audio.pico2d.load_music', side_effect=[first, second]) as loader:
            audio.initialize()
            audio.set_music('ufo1')
            audio.set_music('ufo1')
            self.assertEqual(loader.call_count, 1)
            first.repeat_play.assert_called_once_with()
            audio.set_music('ufo2')
            first.stop.assert_called_once_with()
            second.repeat_play.assert_called_once_with()
            audio.shutdown()
            second.stop.assert_called_once_with()

    def test_barrage_sound_duplicates_are_limited(self):
        sound = Mock()
        with patch('core.audio.pico2d.load_wav', return_value=sound), patch(
                'core.audio.monotonic', side_effect=[0, .01, .21]):
            audio.initialize()
            for _ in range(3):
                audio.play('bubble')
            self.assertEqual(sound.play.call_count, 2)

    def test_invincibility_and_shield_do_not_play_hurt(self):
        player = Player(200, 144, 3600)
        with patch('core.audio.play') as play:
            player.take_damage(1)
            player.take_damage(1)
            player.invincibility_timer = 0
            player.shield_active = True
            player.take_damage(1)
            play.assert_called_once_with('hurt')
