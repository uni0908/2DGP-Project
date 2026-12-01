"""보스2의 자유 세로 전장·등장 카메라·전투 진행."""

from pathlib import Path

import pico2d
from core import game_world, game_framework
from core.camera import VerticalCamera, BossRevealCamera
from actors.player import Player
from actors.boss2 import Boss2
from actors import player_actions
from graphics.arena_background import FlatArenaBackground
from graphics.player_hud import PlayerHealthBar
from modes import round3_scroll_mode


WINDOW_WIDTH, WINDOW_HEIGHT = 960, 540
WORLD_WIDTH, WORLD_HEIGHT = 960, 1080
GROUND_Y = 144
background = FlatArenaBackground()
health_bar = PlayerHealthBar()
player = camera = font = None
enemy = reveal = None
game_over = False
ROUND_CLEAR_DELAY = .8
clear_timer = 0.0
transition_requested = False


def enter(player_state=None):
    global player, camera, enemy, reveal, game_over, clear_timer, transition_requested
    game_world.clear()
    player = Player(120, GROUND_Y, WORLD_WIDTH, world_height=WORLD_HEIGHT)
    if player_state is not None:
        player.restore_state(player_state)
    camera = VerticalCamera(WINDOW_HEIGHT, WORLD_HEIGHT)
    game_world.add_object(player, game_world.ACTORS)
    enemy = Boss2(player, WORLD_WIDTH, WORLD_HEIGHT)
    game_world.add_object(enemy, game_world.ACTORS)
    reveal = BossRevealCamera(0, WORLD_HEIGHT - WINDOW_HEIGHT)
    game_over = False
    clear_timer = 0.0
    transition_requested = False


def exit():
    global player, camera, font, enemy, reveal, clear_timer, transition_requested
    game_world.clear()
    player = camera = font = None
    enemy = reveal = None
    background.clear()
    health_bar.image = None
    clear_timer = 0.0
    transition_requested = False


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
        if game_over or enemy.hp <= 0 or not reveal.finished:
            continue
        if (event.type == pico2d.SDL_WINDOWEVENT
                and event.event == pico2d.SDL_WINDOWEVENT_FOCUS_LOST):
            player.clear_input()
        if event.type == pico2d.SDL_KEYDOWN and event.key not in player.pressed_keys:
            if event.key == pico2d.SDLK_s:
                player_actions.spawn_doodle(player, WORLD_WIDTH, WORLD_HEIGHT, GROUND_Y)
            elif event.key == pico2d.SDLK_d:
                player_actions.throw_eraser(player, WORLD_WIDTH, GROUND_Y)
        player.handle_event(event)
    return True


def update(dt):
    global game_over, clear_timer, transition_requested
    if transition_requested:
        return
    if not reveal.finished:
        dt = reveal.update(dt)
        camera.y = game_world.camera_y = reveal.y
        if not reveal.finished:
            return
        player.clear_input()
        enemy.enabled = True
    if player.hp <= 0:
        game_over = True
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
        clear_timer += max(0, dt)
        if clear_timer >= ROUND_CLEAR_DELAY:
            transition_requested = True
            game_framework.change_mode(round3_scroll_mode, player_state=player.export_state())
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
        if enemy.hp <= 0:
            player.clear_input()
            break
    camera.follow(player.y)
    game_world.camera_y = camera.y


def draw():
    global font
    if font is None:
        font = pico2d.load_font(str(Path(pico2d.__file__).parent / 'data/ConsolaMalgun.ttf'), 18)
    pico2d.clear_canvas()
    background.draw(rows=2)
    game_world.draw()
    health_bar.draw(player.hp)
    health_bar.draw_resources(player)
    if enemy.is_visible:
        pico2d.draw_rectangle(680, 505, 680 + 240 * enemy.hp / enemy.MAX_HP, 515,
                              160, 65, 95, filled=True)
    elif enemy.hp > 0 and reveal.finished and enemy.state not in ('charge', 'rush', 'vanish'):
        above = enemy.y > game_world.camera_y + WINDOW_HEIGHT
        edge_y, sign = (460, 1) if above else (80, -1)
        marker_x = max(40, min(WINDOW_WIDTH - 40, game_world.screen_x(enemy.x)))
        color = (205, 105, 35) if enemy.shot_warning else (115, 55, 100)
        pico2d.draw_line(marker_x - 9, edge_y - 9 * sign, marker_x, edge_y, *color)
        pico2d.draw_line(marker_x + 9, edge_y - 9 * sign, marker_x, edge_y, *color)
    if game_over:
        font.draw(350, 270, 'GAME OVER', (145, 65, 90))
    game_framework.present_frame()
