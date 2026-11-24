"""세로 카메라·등반 확인용 임시 고정 발판. 낙서와 달리 파괴되지 않는다."""

import pico2d
from core import game_world


class Platform:
    HEIGHT = 16

    def __init__(self, x, top, width=180):
        self.x, self.top, self.width = x, top, width

    def get_bb(self):
        return (self.x - self.width / 2, self.top - self.HEIGHT,
                self.x + self.width / 2, self.top)

    def update(self, dt):
        pass

    def draw(self):
        bounds = game_world.screen_bb(self.get_bb())
        pico2d.draw_rectangle(*bounds, 220, 218, 203, filled=True)
        pico2d.draw_rectangle(*bounds, 100, 95, 85)
