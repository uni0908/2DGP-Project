"""배경·지형·적 배치 전 진행 연결만 제공하는 3라운드 횡스크롤."""

from pathlib import Path
import pico2d
from core import game_world, game_framework
from core.camera import Camera
from actors.player import Player
from graphics.player_hud import PlayerHealthBar
from modes import round3_boss_mode

WINDOW_WIDTH, WINDOW_HEIGHT = 960, 540
WORLD_WIDTH = 1920
GROUND_Y = 144
health_bar = PlayerHealthBar()
player = camera = font = None
game_over = transition_requested = False


def enter(player_state=None):
    global player, camera, game_over, transition_requested
    from core import audio
    audio.set_music('scroll')
    game_world.clear()
    player = Player(120, GROUND_Y, WORLD_WIDTH)
    if player_state is not None:
        player.restore_state(player_state)
    camera = Camera(WINDOW_WIDTH, WORLD_WIDTH)
    game_world.add_object(player, game_world.ACTORS)
    game_over = transition_requested = False


def exit():
    global player, camera, font
    game_world.clear()
    player = camera = font = None
    health_bar.image = None


def handle_events(events=None):
    for event in pico2d.get_events() if events is None else events:
        if event.type == pico2d.SDL_QUIT:
            return False
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE:
                return False
            if event.key == pico2d.SDLK_r:
                enter()
                continue
        if game_over or transition_requested:
            continue
        if event.type == pico2d.SDL_WINDOWEVENT and event.event == pico2d.SDL_WINDOWEVENT_FOCUS_LOST:
            player.clear_input()
        # 낙서·지우개는 횡스크롤에서 사용하지 않고 숫자키 일반 아이템만 허용한다.
        player.handle_event(event)
    return True


def update(dt):
    global game_over, transition_requested
    if transition_requested:
        return
    if game_over:
        player.update(max(0, dt))
        return
    remaining = max(0, dt)
    while remaining > 0:
        step = min(remaining, 1 / 120)
        game_world.update(step)
        remaining -= step
        if player.hp <= 0:
            game_over = True
            player.clear_input()
            break
    camera.follow(player.x)
    game_world.camera_x = camera.x
    if not game_over and player.hp > 0 and player.x >= WORLD_WIDTH - player.WIDTH / 2 - .001:
        transition_requested = True
        player.clear_input()
        game_framework.change_mode(round3_boss_mode, player_state=player.export_state())


def draw():
    global font
    if font is None:
        font = pico2d.load_font(str(Path(pico2d.__file__).parent / 'data/ConsolaMalgun.ttf'), 18)
    pico2d.clear_canvas()
    pico2d.draw_rectangle(0, 0, WINDOW_WIDTH - 1, WINDOW_HEIGHT - 1, 247, 247, 239, filled=True)
    pico2d.draw_line(0, GROUND_Y, WINDOW_WIDTH, GROUND_Y, 130, 140, 140)
    game_world.draw()
    health_bar.draw(player.hp)
    health_bar.draw_resources(player)
    if game_over:
        font.draw(350, 270, 'GAME OVER', (145, 65, 90))
    game_framework.present_frame()
