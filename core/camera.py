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


class BossRevealCamera:
    """플레이어→보스→플레이어 카메라 연출. 남은 갱신 시간을 반환한다."""

    PLAYER_HOLD, TRAVEL, BOSS_HOLD, END_HOLD = .45, .9, .6, .35
    DURATION = PLAYER_HOLD + 2 * TRAVEL + BOSS_HOLD + END_HOLD

    def __init__(self, player_y, boss_y):
        self.player_y, self.boss_y = player_y, boss_y
        self.elapsed, self.y = 0.0, player_y

    @property
    def finished(self):
        return self.elapsed >= self.DURATION - 1e-9

    def update(self, dt):
        dt = max(0, dt)
        used = min(dt, max(0, self.DURATION - self.elapsed))
        self.elapsed += used
        t = self.elapsed - self.PLAYER_HOLD
        if t <= 0:
            self.y = self.player_y
        elif t < self.TRAVEL:
            f = t / self.TRAVEL
            self.y = self.player_y + (self.boss_y - self.player_y) * f * f * (3 - 2 * f)
        elif t < self.TRAVEL + self.BOSS_HOLD:
            self.y = self.boss_y
        elif t < 2 * self.TRAVEL + self.BOSS_HOLD:
            f = (t - self.TRAVEL - self.BOSS_HOLD) / self.TRAVEL
            self.y = self.boss_y + (self.player_y - self.boss_y) * f * f * (3 - 2 * f)
        else:
            self.y = self.player_y
        return max(0, dt - used)
