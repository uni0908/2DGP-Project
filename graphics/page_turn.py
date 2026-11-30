"""기존 종이 질감으로 화면을 덮고 왼쪽으로 넘기는 전환."""

import math
import pico2d
from core.paths import PROJECT_ROOT


class PageTurn:
    DURATION = .8
    WIDTH, HEIGHT = 960, 540
    PAPER = PROJECT_ROOT / 'assets/images/forest-scroll/paper_background.png'

    def __init__(self):
        self.elapsed = 0.0
        self.switched = False
        self.image = None

    @property
    def finished(self):
        return self.elapsed >= self.DURATION - 1e-9

    def update(self, dt):
        self.elapsed = min(self.DURATION, self.elapsed + max(0, dt))
        if not self.switched and self.elapsed >= self.DURATION / 2 - 1e-9:
            self.switched = True
            return True
        return False

    def row_bounds(self, y):
        half = self.DURATION / 2
        closing = self.elapsed <= half
        t = min(1, max(0, self.elapsed / half if closing else (self.elapsed - half) / half))
        smooth = t * t * (3 - 2 * t)
        fold = (self.HEIGHT - y) * .18 * math.sin(math.pi * t)
        if closing:
            return min(self.WIDTH, max(0, self.WIDTH * (1 - smooth) + fold)), self.WIDTH
        return 0, min(self.WIDTH, max(0, self.WIDTH * (1 - smooth) - fold))

    def draw(self):
        if self.image is None:
            self.image = pico2d.load_image(str(self.PAPER))
        for y in range(0, self.HEIGHT, 6):
            left, right = map(round, self.row_bounds(y))
            width = right - left
            if width <= 0:
                continue
            closing = self.elapsed <= self.DURATION / 2
            source_x = 0 if closing else self.WIDTH - width
            self.image.clip_draw(source_x, y, width, 6, (left + right) / 2, y + 3, width, 6)
            # 넘어가는 모서리의 얇은 음영으로 접힌 종이 두께를 표현한다.
            edge = left if closing else right
            for offset in range(0, min(18, width), 3):
                shade = 150 + offset * 4
                x = edge + offset if closing else edge - offset - 3
                pico2d.draw_rectangle(x, y, x + 3, y + 6, shade, shade, shade - 8, filled=True)
