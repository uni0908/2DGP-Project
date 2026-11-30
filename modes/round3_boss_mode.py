"""평지에서 자유 세로 전장으로 이어지는 UFO 보스전."""

from pathlib import Path
import pico2d
from core import game_world, game_framework
from core.camera import VerticalCamera
from actors.player import Player
from actors.boss3 import Boss3
from actors import player_actions
from graphics.arena_background import FlatArenaBackground
from graphics.player_hud import PlayerHealthBar
from items.powerups import draw_inventory

WINDOW_WIDTH, WINDOW_HEIGHT = 960, 540
GROUND_Y = 144
background = FlatArenaBackground()
health_bar = PlayerHealthBar()
player = enemy = camera = font = None
game_over = False


def enter(player_state=None):
    global player, enemy, camera, game_over
    game_world.clear()
    player = Player(120, GROUND_Y, 960, world_height=540)
    if player_state:
        player.restore_state(player_state)
    enemy = Boss3(player)
    camera = VerticalCamera(540, 1080)
    game_world.add_object(player, game_world.ACTORS)
    game_world.add_object(enemy, game_world.ACTORS)
    game_over = False


def exit():
    global player, enemy, camera, font
    game_world.clear()
    player = enemy = camera = font = None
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
        if game_over or enemy.hp <= 0 or enemy.change_time is not None:
            continue
        if event.type == pico2d.SDL_WINDOWEVENT and event.event == pico2d.SDL_WINDOWEVENT_FOCUS_LOST:
            player.clear_input()
        if event.type == pico2d.SDL_KEYDOWN and event.key not in player.pressed_keys:
            if event.key == pico2d.SDLK_s:
                player_actions.spawn_doodle(player, 960, player.world_height, GROUND_Y)
            elif event.key == pico2d.SDLK_d:
                player_actions.throw_eraser(player, 960, GROUND_Y)
        player.handle_event(event)
    return True


def update(dt):
    global game_over
    if game_over:
        player.update(max(0, dt))
        for effect in game_world.objects(game_world.EFFECTS):
            effect.update(max(0, dt))
        return
    if enemy.hp <= 0:
        player.clear_input()
        player.sprite.update(player, max(0, dt))
        for effect in game_world.objects(game_world.EFFECTS):
            effect.update(max(0, dt))
        return
    remaining = max(0, dt)
    while remaining > 0:
        step = min(remaining, 1 / 120)
        if enemy.change_time is not None:
            player.clear_input()
            enemy.update(step)
        else:
            game_world.update(step)
        remaining -= step
        if player.hp <= 0:
            game_over = True
        if game_over or enemy.hp <= 0:
            player.clear_input()
            break
    if enemy.change_time is not None:
        # 플레이어→상단 UFO→플레이어. 월드 이동과 카메라는 서로 독립한다.
        t = enemy.change_time / enemy.PHASE_CHANGE_TIME
        travel = 1 - abs(2 * t - 1)
        camera.y = 540 * travel * travel * (3 - 2 * travel)
    elif enemy.phase == 2:
        camera.follow(player.y)
    else:
        camera.y = 0
    game_world.camera_y = camera.y


def draw():
    global font
    if font is None:
        font = pico2d.load_font(str(Path(pico2d.__file__).parent / 'data/ConsolaMalgun.ttf'), 18)
    pico2d.clear_canvas()
    background.draw(rows=2 if enemy.phase == 2 or enemy.change_time is not None else 1)
    game_world.draw()
    health_bar.draw(player.hp)
    draw_inventory(player, font)
    font.draw(260, 510, f'UFO · {enemy.phase}페이즈 · HP {int(enemy.hp)}/{enemy.MAX_HP}', (40, 55, 80))
    font.draw(260, 482, f'낙서 {player.doodle_count} / 지우개 {player.eraser_count}', (40, 55, 80))
    font.draw(260, 454, enemy.attack_name, (70, 65, 125))
    font.draw(20, 45, 'Space 점프·패링 / Shift 대시 / A 사격 / S 낙서 / D 지우개', (40, 55, 80))
    if game_over:
        font.draw(260, 270, '게임 오버! R 재시작', (145, 65, 90))
    elif enemy.death_finished:
        font.draw(260, 270, '클리어! UFO 처치 / R 다시 도전', (60, 110, 80))
    game_framework.present_frame()
