"""Direction chevrons and pencil-like broken strokes for a locked rush path."""
import math
import pico2d
from core import game_world


def draw_rush_warning(start, end, direction, half_width):
    dx, dy = direction
    length = math.dist(start, end)
    if length <= 0:
        return

    def point(distance, offset=0):
        return (game_world.screen_x(start[0] + dx * distance - dy * offset),
                game_world.screen_y(start[1] + dy * distance + dx * offset))

    def stroke(a, b, color):
        # Short, slightly separated traces leave paper showing through the line.
        for offset, shade in ((-.65, color), (.65, tuple(min(255, c + 22) for c in color))):
            pico2d.draw_line(a[0] - dy * offset, a[1] + dx * offset,
                             b[0] - dy * offset, b[1] + dx * offset, *shade)

    for offset in (-half_width, half_width):
        for distance in range(0, math.ceil(length), 28):
            stroke(point(distance, offset), point(min(length, distance + 13), offset),
                   (205, 161, 112))
    for distance in range(0, math.ceil(length), 38):
        stroke(point(distance), point(min(length, distance + 23)), (205, 95, 35))
    # Repeated arrowheads remain readable when either endpoint is off-screen.
    for distance in range(55, math.ceil(length), 105):
        tip = point(distance)
        for side in (-1, 1):
            stroke(point(distance - 17, side * 11), tip, (195, 75, 30))
