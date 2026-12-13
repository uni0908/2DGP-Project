import unittest
from unittest.mock import Mock, patch

from core import audio, game_world
from actors.player import Player


class AudioTests(unittest.TestCase):
    def tearDown(self):
        audio.shutdown()
        game_world.clear()

    def test_load_once_and_reuse_for_repeated_playback(self):
        sounds = [Mock() for _ in audio.VOLUMES]
        with patch('core.audio.pico2d.load_wav', side_effect=sounds) as loader:
            audio.initialize()
            audio.play('shoot')
            audio.play('shoot')
            self.assertEqual(loader.call_count, 4)
            self.assertEqual(sounds[0].play.call_count, 2)
            sounds[0].set_volume.assert_called_once_with(audio.VOLUMES['shoot'])
        audio.shutdown()
        audio.play('shoot')
        self.assertEqual(sounds[0].play.call_count, 2)

    def test_invincibility_and_shield_do_not_play_hurt(self):
        player = Player(200, 144, 3600)
        with patch('core.audio.play') as play:
            player.take_damage(1)
            player.take_damage(1)
            player.invincibility_timer = 0
            player.shield_active = True
            player.take_damage(1)
            play.assert_called_once_with('hurt')
