"""플레이어를 따라가되 맵 끝을 벗어나지 않는 가로 카메라."""


class Camera:
    def __init__(self, view_width, world_width):
        self.view_width = view_width
        self.world_width = world_width
        self.x = 0.0

    def follow(self, target_x):
        self.x = max(0.0, min(target_x - self.view_width * 0.4,
                              max(0.0, self.world_width - self.view_width)))


class VerticalCamera:
    """플레이어를 화면 아래 40% 부근에 두고 세로 월드 안에서 추적한다."""

    def __init__(self, view_height, world_height):
        self.view_height, self.world_height = view_height, world_height
        self.y = 0.0

    def follow(self, target_y):
        self.y = max(0.0, min(target_y - self.view_height * .4,
                              max(0.0, self.world_height - self.view_height)))
