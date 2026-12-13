"""플레이 화면의 입력, 업데이트, 그리기."""

from pathlib import Path

import pico2d
from core.paths import PROJECT_ROOT
from core import game_world, game_framework
from actors.player import Player
from actors import player_actions
from actors.boss1 import Boss1
from graphics.player_hud import PlayerHealthBar
from modes import round2_scroll_mode

health_bar = PlayerHealthBar()

WINDOW_WIDTH = 960
WINDOW_HEIGHT = 540
GROUND_Y = 144
IMAGE_DIR = PROJECT_ROOT / 'assets' / 'images'
BACKGROUND_LAYERS = (
    IMAGE_DIR / 'forest-scroll' / 'paper_background.png',
    IMAGE_DIR / 'forest-scroll' / 'background.png',
    IMAGE_DIR / 'boss-arena' / 'terrain_flat_960x540.png',
)
background_images = None
LASER_TEST_MODE = False  # True로 바꾸면 레이저만 반복하는 테스트 모드다.
ROUND_CLEAR_DELAY = 0.8  # 현재 보스1 죽기 애니메이션 재생 시간.
player = None
font = None
enemy = None
game_over = False
clear_timer = 0.0
transition_requested = False


def enter(player_state=None):
    global player, enemy, game_over, clear_timer, transition_requested
    from core import audio
    audio.set_music('boss1')
    game_world.clear()
    player = Player(120, GROUND_Y, WINDOW_WIDTH)
    if player_state is not None:
        player.restore_state(player_state)
    game_world.add_object(player, game_world.ACTORS)
    enemy = Boss1(WINDOW_WIDTH, WINDOW_HEIGHT, GROUND_Y, laser_only=LASER_TEST_MODE)
    game_world.add_object(enemy, game_world.ACTORS)
    game_over = False
    clear_timer = 0.0
    transition_requested = False


def exit():
    global player, font, enemy, game_over, background_images, clear_timer, transition_requested
    game_world.clear()
    player = None
    font = None
    enemy = None
    game_over = False
    clear_timer = 0.0
    transition_requested = False
    background_images = None
    health_bar.image = None


def handle_events(events=None):
    for event in pico2d.get_events() if events is None else events:
        if event.type == pico2d.SDL_QUIT:
            return False
        if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_ESCAPE:
            return False
        if game_over or enemy.hp <= 0:
            if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_r:
                enter()
            continue
        if (event.type == pico2d.SDL_WINDOWEVENT
                and event.event == pico2d.SDL_WINDOWEVENT_FOCUS_LOST):
            player.clear_input()
        if (event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_s
                and event.key not in player.pressed_keys):
            spawn_doodle()
        if (event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_d
                and event.key not in player.pressed_keys):
            throw_eraser()
        player.handle_event(event)
    return True


def spawn_doodle():
    if game_over:
        return None
    return player_actions.spawn_doodle(player, WINDOW_WIDTH, WINDOW_HEIGHT, GROUND_Y)


def update(dt):
    global game_over, clear_timer, transition_requested
    if game_over:
        player.update(dt)
        for effect in game_world.objects(game_world.EFFECTS):
            effect.update(dt)
        return
    if transition_requested:
        return
    # 투사체가 움직이는 대상의 이전/현재 위치 사이를 건너뛰지 않게 분할한다.
    remaining = max(0, dt)
    while remaining > 0:
        step = min(remaining, 1 / 120)
        game_world.update(step)
        remaining -= step
        if player.hp <= 0:
            game_over = True
            player.clear_input()
            break
    if not game_over and enemy.hp <= 0:
        clear_timer += max(0, dt)
        if clear_timer >= ROUND_CLEAR_DELAY:
            transition_requested = True
            state = player.export_state()
            game_framework.change_mode(round2_scroll_mode, player_state=state)


def throw_eraser():
    if game_over:
        return None
    return player_actions.throw_eraser(player, WINDOW_WIDTH, GROUND_Y)


def draw():
    global font, background_images
    if font is None:
        font_path = Path(pico2d.__file__).parent / 'data' / 'ConsolaMalgun.ttf'
        font = pico2d.load_font(str(font_path), 20)
    pico2d.clear_canvas()
    if background_images is None:
        background_images = tuple(pico2d.load_image(str(path)) for path in BACKGROUND_LAYERS)
    for image in background_images:
        image.clip_draw(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT,
                        WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2)
    game_world.draw()
    health_bar.draw(player.hp)
    health_bar.draw_resources(player)
    if game_over:
        font.draw(350, 270, 'GAME OVER', (145, 65, 90))
    game_framework.present_frame()
