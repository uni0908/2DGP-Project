"""Full-page notebook ending for the demonstration recording."""
from pathlib import Path
import pico2d
from core.paths import PROJECT_ROOT


class ClearScreen:
    def __init__(self):
        self.paper = self.title = self.subtitle = None

    def draw(self):
        if self.paper is None:
            self.paper = pico2d.load_image(str(PROJECT_ROOT / 'assets/images/forest-scroll/paper_background.png'))
            font_path = str(Path(pico2d.__file__).parent / 'data/ConsolaMalgun.ttf')
            self.title = pico2d.load_font(font_path, 72)
            self.subtitle = pico2d.load_font(font_path, 25)
        self.paper.clip_draw(0, 0, 960, 540, 480, 270, 960, 540)
        # A loose double pencil underline frames the centered ending text.
        for y in (219, 222):
            pico2d.draw_line(243, y, 717, y + 2, 85, 79, 76)
        self.title.draw(242, 300, 'GAME CLEAR!', (48, 44, 49))
        self.subtitle.draw(329, 163, '공책 속 평화를 되찾았다!', (80, 73, 78))
