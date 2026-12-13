"""게임 시작 시 한 번 로딩하는 공통 효과음."""

import pico2d
from core.paths import PROJECT_ROOT

VOLUMES = {'shoot': 45, 'hurt': 80, 'parry': 85, 'explosion': 65}
_sounds = {}


def initialize():
    _sounds.clear()
    for name, volume in VOLUMES.items():
        sound = pico2d.load_wav(str(PROJECT_ROOT / 'assets' / 'sounds' / f'{name}.wav'))
        sound.set_volume(volume)
        _sounds[name] = sound


def play(name):
    sound = _sounds.get(name)
    if sound is not None:
        sound.play()


def shutdown():
    _sounds.clear()
