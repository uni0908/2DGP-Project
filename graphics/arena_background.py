"""기존 1라운드 보스전 레이어를 복제해서 임시 맵에 표시한다."""

import pico2d
from core import game_world
from core.paths import PROJECT_ROOT


class FlatArenaBackground:
    TILE_WIDTH, TILE_HEIGHT = 960, 540
    PATHS = (
        PROJECT_ROOT / 'assets/images/forest-scroll/paper_background.png',
        PROJECT_ROOT / 'assets/images/forest-scroll/background.png',
        PROJECT_ROOT / 'assets/images/boss-arena/terrain_flat_960x540.png',
    )

    def __init__(self):
        self.images = None

    def draw(self, columns=1, rows=1):
        if self.images is None:
            self.images = tuple(pico2d.load_image(str(path)) for path in self.PATHS)
        width, height = self.TILE_WIDTH, self.TILE_HEIGHT
        for row in range(rows):
            for col in range(columns):
                self.images[0].clip_draw(0, 0, width, height,
                    game_world.screen_x((col + .5) * width),
                    game_world.screen_y((row + .5) * height))
        # 산과 평지는 월드 맨 아래에만 두고 위쪽은 모눈 배경을 사용한다.
        for image in self.images[1:]:
            for col in range(columns):
                image.clip_draw(0, 0, width, height,
                    game_world.screen_x((col + .5) * width), game_world.screen_y(height / 2))

    def clear(self):
        self.images = None
