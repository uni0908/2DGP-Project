"""게임 시작 시 한 번 로딩하는 공통 효과음."""

import pico2d
from time import monotonic
from core.paths import PROJECT_ROOT

VOLUMES = {'shoot': 45, 'hurt': 80, 'parry': 85, 'explosion': 65}
ENEMY_SOUNDS = {
    'enemy_shot': ('freesound_gamestudio-button-394464.mp3', 45),
    'tongue': ('creatorshome-pop-cartoon-328167.mp3', 50),
    'missile': ('juniorsoundays-ui-sound-14-527823.mp3', 50),
    'laser': ('juniorsoundays-ui-sound-24-527861.mp3', 50),
    'charge': ('juniorsoundays-ui-sound-70-527837.mp3', 50),
    'bubble': ('2boss_bubble.mp3', 45),
    'paper': ('paper.mp3', 40),
}
MUSIC_FILES = {
    'scroll': 'scroll.mp3', 'boss1': '1boss.mp3', 'boss2': '2boss.mp3',
    'ufo1': '1phase.mp3', 'ufo2': '2phase.mp3',
}
MUSIC_VOLUME = 35
SOUND_DIR = PROJECT_ROOT / 'assets' / 'sounds'
_sounds = {}
_last_played = {}
_music = None
_music_name = None


def initialize():
    shutdown()
    for name, volume in VOLUMES.items():
        sound = pico2d.load_wav(str(PROJECT_ROOT / 'assets' / 'sounds' / f'{name}.wav'))
        sound.set_volume(volume)
        _sounds[name] = sound
    for name, (filename, volume) in ENEMY_SOUNDS.items():
        sound = pico2d.load_wav(str(SOUND_DIR / filename))
        sound.set_volume(volume)
        _sounds[name] = sound


def play(name):
    sound = _sounds.get(name)
    if sound is not None:
        now = monotonic()
        gap = .2 if name == 'bubble' else .06
        if now - _last_played.get(name, float('-inf')) < gap:
            return
        _last_played[name] = now
        sound.play()


def set_music(name):
    global _music, _music_name
    if not _sounds or name == _music_name:
        return
    stop_music()
    _music = pico2d.load_music(str(SOUND_DIR / MUSIC_FILES[name]))
    _music.set_volume(MUSIC_VOLUME)
    _music.repeat_play()
    _music_name = name


def stop_music():
    global _music, _music_name
    if _music is not None:
        _music.stop()
    _music = None
    _music_name = None


def shutdown():
    stop_music()
    _sounds.clear()
    _last_played.clear()
