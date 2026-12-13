"""pico2d 실행 시작점."""

import pico2d
from core import game_framework
from core import audio
from modes import play_mode
from modes import scroll_mode
from modes import round2_scroll_mode, round2_boss_mode
from modes import round3_boss_mode, round3_scroll_mode


def main():
    pico2d.open_canvas(scroll_mode.WINDOW_WIDTH, scroll_mode.WINDOW_HEIGHT)
    try:
        audio.initialize()
        game_framework.run(scroll_mode, {pico2d.SDLK_F1: scroll_mode,
                                         pico2d.SDLK_F2: play_mode,
                                         pico2d.SDLK_F3: round2_scroll_mode,
                                         pico2d.SDLK_F4: round2_boss_mode,
                                         pico2d.SDLK_F5: round3_boss_mode,
                                         pico2d.SDLK_F6: round3_scroll_mode})
    finally:
        audio.shutdown()
        pico2d.close_canvas()


if __name__ == '__main__':
    main()
