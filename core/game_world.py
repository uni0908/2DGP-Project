"""플레이 객체와 고정 지형을 레이어별로 관리한다."""

from core import combat_feedback

TERRAIN = 0
ACTORS = 1
PROJECTILES = 2
EFFECTS = 3
PICKUPS = 4
_layers = [[], [], [], [], []]
camera_x = 0.0
camera_y = 0.0


def screen_x(world_x):
    return world_x - camera_x + combat_feedback.offset()[0]


def screen_y(world_y):
    return world_y - camera_y + combat_feedback.offset()[1]


def screen_bb(bounds):
    left, bottom, right, top = bounds
    return (screen_x(left), screen_y(bottom), screen_x(right), screen_y(top))


def add_object(obj, layer):
    _layers[layer].append(obj)


def objects(layer):
    return tuple(_layers[layer])


def remove_object(obj):
    for layer in _layers:
        if obj in layer:
            layer.remove(obj)
            return


def clear():
    combat_feedback.reset()
    global camera_x, camera_y
    camera_x = 0.0
    camera_y = 0.0
    for layer in _layers:
        layer.clear()


def update(dt):
    for layer in _layers:
        for obj in tuple(layer):
            obj.update(dt)
    # 모든 적의 몸 접촉은 기존 플레이어 피격 무적 시간을 공유한다.
    from items.doodle import overlaps
    actors = objects(ACTORS)
    players = [obj for obj in actors if getattr(obj, 'team', None) == 'player'
               and getattr(obj, 'hp', 0) > 0]
    enemies = [obj for obj in actors if getattr(obj, 'team', None) == 'enemy'
               and getattr(obj, 'hp', 0) > 0 and getattr(obj, 'contact_damage_enabled', True)]
    for player in players:
        for enemy in enemies:
            if overlaps(player.get_bb(), enemy.get_bb()):
                player.take_damage(1)


def draw():
    for layer in _layers:
        for obj in layer:
            obj.draw()
