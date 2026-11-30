"""1라운드 보스전 평지 두 장을 이은 2라운드 횡스크롤 틀."""

from pathlib import Path

import pico2d
from core import game_framework, game_world
from core.camera import Camera
from actors.player import Player
from actors.parry_flyer import ParryFlyerSpawner
from graphics.arena_background import FlatArenaBackground
from graphics.player_hud import PlayerHealthBar
from modes import round2_boss_mode


WINDOW_WIDTH, WINDOW_HEIGHT = 960, 540
WORLD_WIDTH = 1920
GROUND_Y = 144
background = FlatArenaBackground()
health_bar = PlayerHealthBar()
player = camera = font = None
parry_spawner = None
game_over = transition_requested = False


def enter(player_state=None):
    global player, camera, game_over, transition_requested, parry_spawner
    game_world.clear()
    player = Player(120, GROUND_Y, WORLD_WIDTH)
    if player_state is not None:
        player.hp = player_state['hp']
        player.doodle_count = player_state['doodle_count']
        player.eraser_count = player_state['eraser_count']
    camera = Camera(WINDOW_WIDTH, WORLD_WIDTH)
    game_world.add_object(player, game_world.ACTORS)
    parry_spawner = ParryFlyerSpawner(player, camera, GROUND_Y)
    game_over = transition_requested = False


def exit():
    global player, camera, font, parry_spawner
    game_world.clear()
    player = camera = font = None
    parry_spawner = None
    background.clear()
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
        if game_over:
            continue
        if (event.type == pico2d.SDL_WINDOWEVENT
                and event.event == pico2d.SDL_WINDOWEVENT_FOCUS_LOST):
            player.clear_input()
        # 횡스크롤에서는 S/D로 아이템을 사용하지 않는다.
        player.handle_event(event)
    return True


def update(dt):
    global game_over, transition_requested
    if game_over:
        player.update(max(0, dt))
        return
    remaining = max(0, dt)
    while remaining > 0:
        step = min(remaining, 1 / 120)
        game_world.update(step)
        camera.follow(player.x)
        game_world.camera_x = camera.x
        parry_spawner.update(step)
        remaining -= step
        if player.hp <= 0:
            game_over = True
            player.clear_input()
            break
    camera.follow(player.x)
    game_world.camera_x = camera.x
    if not game_over and not transition_requested and player.x >= WORLD_WIDTH - player.WIDTH / 2 - .001:
        transition_requested = True
        state = {'hp': player.hp, 'doodle_count': player.doodle_count, 'eraser_count': player.eraser_count}
        game_framework.change_mode(round2_boss_mode, player_state=state)


def draw():
    global font
    if font is None:
        font = pico2d.load_font(str(Path(pico2d.__file__).parent / 'data/ConsolaMalgun.ttf'), 18)
    pico2d.clear_canvas()
    background.draw(columns=2)
    game_world.draw()
    health_bar.draw(player.hp)
    font.draw(260, 510, '2라운드 횡스크롤 · 1920px', (40, 50, 65))
    font.draw(260, 482, f'낙서 {player.doodle_count} / 지우개 {player.eraser_count} · 보스전에서 사용', (40, 50, 65))
    font.draw(20, 45, '방향키 이동 / Space 점프 / Shift 대시 / A 사격', (40, 50, 65))
    font.draw(20, 72, '공중 Space 재입력: 분홍탄은 낙서 / 하늘탄은 지우개 획득', (70, 60, 100))
    font.draw(20, 20, '오른쪽 끝: 2라운드 보스전 / R 재시작 / Esc 종료', (40, 50, 65))
    if game_over:
        font.draw(300, 270, '게임 오버! R 재시작 / Esc 종료', (180, 30, 30))
    pico2d.update_canvas()
