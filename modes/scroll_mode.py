"""다섯 레이어의 숲을 가로로 스크롤하는 맵."""

from pathlib import Path

import pico2d
from core.paths import PROJECT_ROOT
from core import game_world, game_framework
from modes import play_mode
from core.camera import Camera
from actors.player import Player
from graphics.player_hud import PlayerHealthBar
from actors.scroll_enemy import OctopusSpawner
from actors.frog_enemy import FrogEnemy
from actors.cat_robot import CatRobot
from actors.parry_flyer import ParryFlyerSpawner

health_bar = PlayerHealthBar()

WINDOW_WIDTH, WINDOW_HEIGHT = 960, 540
WORLD_WIDTH = 3600
GROUND_Y = 144
PLAYER_START_X = WINDOW_WIDTH * 0.4
FROG_PATROLS = ((680, 960), (1580, 1860), (2600, 2880))
ROBOT_X = WORLD_WIDTH - 180
MAP_DIR = PROJECT_ROOT / 'assets' / 'images' / 'forest-scroll'
MAP_LAYERS = ('paper_background.png', 'background.png', 'midground.png',
              'foreground.png')
map_images = None
player = None
camera = None
font = None
transition_requested = False
spawner = None
parry_spawner = None
game_over = False


def enter():
    global player, camera, transition_requested, spawner, parry_spawner, game_over
    from core import audio
    audio.set_music('scroll')
    game_world.clear()
    player = Player(PLAYER_START_X, GROUND_Y, WORLD_WIDTH)
    camera = Camera(WINDOW_WIDTH, WORLD_WIDTH)
    game_world.add_object(player, game_world.ACTORS)
    for left, right in FROG_PATROLS:
        game_world.add_object(FrogEnemy(left, right, player, GROUND_Y), game_world.ACTORS)
    game_world.add_object(CatRobot(ROBOT_X, player, GROUND_Y, WINDOW_WIDTH), game_world.ACTORS)
    transition_requested = False
    spawner = OctopusSpawner(player, GROUND_Y, WINDOW_WIDTH, WINDOW_HEIGHT)
    parry_spawner = ParryFlyerSpawner(player, camera, GROUND_Y)
    game_over = False


def exit():
    global player, camera, font, map_images, spawner, parry_spawner
    game_world.clear()
    player = camera = font = None
    spawner = None
    parry_spawner = None
    map_images = None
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
        player.handle_event(event)
    return True


def robot_is_alive():
    return any(isinstance(obj, CatRobot) and obj.hp > 0
               for obj in game_world.objects(game_world.ACTORS))


def update(dt):
    global transition_requested, game_over
    if game_over:
        player.update(max(0, dt))
        for effect in game_world.objects(game_world.EFFECTS):
            effect.update(max(0, dt))
        return
    remaining = max(0, dt)
    while remaining > 0:
        step = min(remaining, 1 / 120)
        game_world.update(step)
        camera.follow(player.x)
        game_world.camera_x = camera.x
        spawner.update(step, camera.x)
        parry_spawner.update(step)
        remaining -= step
        if player.hp <= 0:
            game_over = True
            player.clear_input()
            break
    camera.follow(player.x)
    game_world.camera_x = camera.x
    if (not game_over and player.x >= WORLD_WIDTH - player.WIDTH / 2 - 0.001
            and not transition_requested and not robot_is_alive()):
        transition_requested = True
        state = player.export_state()
        game_framework.change_mode(play_mode, player_state=state)


def draw():
    global font, map_images
    if font is None:
        font = pico2d.load_font(str(Path(pico2d.__file__).parent / 'data' / 'ConsolaMalgun.ttf'), 18)
    pico2d.clear_canvas()
    pico2d.draw_rectangle(0, 0, WINDOW_WIDTH - 1, WINDOW_HEIGHT - 1,
                          247, 247, 239, filled=True)
    if map_images is None:
        map_images = tuple(pico2d.load_image(str(MAP_DIR / name)) for name in MAP_LAYERS)
    for image in map_images[:-1]:
        image.clip_draw(int(camera.x), 0, WINDOW_WIDTH, WINDOW_HEIGHT,
                        WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2)
    game_world.draw()
    map_images[-1].clip_draw(int(camera.x), 0, WINDOW_WIDTH, WINDOW_HEIGHT,
                             WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2)
    health_bar.draw(player.hp)
    health_bar.draw_resources(player)
    if game_over:
        font.draw(350, 270, 'GAME OVER', (145, 65, 90))
    game_framework.present_frame()
