"""장면의 진입·입력·업데이트·그리기·종료와 전환을 관리한다."""

from time import perf_counter

import pico2d
from graphics.page_turn import PageTurn
from core import combat_feedback
from core import audio

current_mode = None
next_mode = None
next_arguments = {}
running = False
page_turn = None


def change_mode(mode, **enter_arguments):
    global next_mode, next_arguments
    if page_turn is None and mode is not current_mode:
        next_mode = mode
        next_arguments = enter_arguments


def quit():
    global running
    running = False


def apply_mode_change():
    global current_mode, next_mode, next_arguments
    if next_mode is None:
        return
    if current_mode is not None:
        current_mode.exit()
    current_mode, next_mode = next_mode, None
    arguments, next_arguments = next_arguments, {}
    current_mode.enter(**arguments)


def present_frame():
    """장면과 전환을 한 번에 표시해 중간 화면의 깜빡임을 피한다."""
    if page_turn is not None:
        page_turn.draw()
    pico2d.update_canvas()


def begin_page_turn():
    global page_turn
    audio.play('paper')
    page_turn = PageTurn()
    player = getattr(current_mode, 'player', None)
    if player is not None:
        player.clear_input()


def run(start_mode, shortcuts=None):
    global current_mode, next_mode, next_arguments, running, page_turn
    shortcuts = shortcuts or {}
    current_mode, next_mode, running = None, start_mode, True
    next_arguments = {}
    page_turn = None
    try:
        apply_mode_change()
        previous_time = perf_counter()
        while running:
            now = perf_counter()
            dt = min(now - previous_time, 0.05)
            simulation_dt = combat_feedback.advance(dt)
            previous_time = now
            events = []
            for event in pico2d.get_events():
                if event.type == pico2d.SDL_QUIT:
                    quit()
                elif (event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_ESCAPE
                      and page_turn is not None):
                    quit()
                elif page_turn is not None:
                    continue
                elif event.type == pico2d.SDL_KEYDOWN and event.key in shortcuts:
                    change_mode(shortcuts[event.key])
                else:
                    events.append(event)
            if not running:
                break
            if page_turn is None and next_mode is None and current_mode.handle_events(events) is False:
                quit()
            if not running:
                break
            if page_turn is None and next_mode is not None:
                begin_page_turn()
            if page_turn is not None:
                if page_turn.update(dt):
                    apply_mode_change()
                if page_turn.finished:
                    page_turn = None
            else:
                if simulation_dt > 0:
                    current_mode.update(simulation_dt)
                if next_mode is not None:
                    begin_page_turn()
            current_mode.draw()
            pico2d.delay(0.01)
    finally:
        if current_mode is not None:
            current_mode.exit()
        current_mode = next_mode = None
        next_arguments = {}
        running = False
        page_turn = None
