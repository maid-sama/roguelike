import tcod
import random

# Параметры окна
SCREEN_WIDTH = 80
SCREEN_HEIGHT = 50
TILE_SIZE = 16          # размер тайла в пикселях (влияет на размер окна)
MAP_WIDTH = 40
MAP_HEIGHT = 30

# Цвета (R, G, B)
COLORS = {
    'wall': (100, 100, 100),
    'floor': (50, 50, 50),
    'player': (255, 255, 0),
    'enemy': (255, 0, 0),
    'item': (0, 255, 255),
}

class Tile:
    """Класс для клетки карты."""
    def __init__(self, blocked, block_sight=None):
        self.blocked = blocked
        self.block_sight = block_sight or blocked

class Rect:
    """Прямоугольник для генерации комнат."""
    def __init__(self, x, y, w, h):
        self.x1 = x
        self.y1 = y
        self.x2 = x + w
        self.y2 = y + h

    def center(self):
        return (self.x1 + (self.x2 - self.x1) // 2,
                self.y1 + (self.y2 - self.y1) // 2)

    def intersect(self, other):
        return (self.x1 <= other.x2 and self.x2 >= other.x1 and
                self.y1 <= other.y2 and self.y2 >= other.y1)

def create_room(room, map_data):
    """Делает все клетки внутри комнаты проходимыми."""
    for y in range(room.y1, room.y2):
        for x in range(room.x1, room.x2):
            map_data[y][x].blocked = False
            map_data[y][x].block_sight = False

def create_h_tunnel(x1, x2, y, map_data):
    """Горизонтальный коридор."""
    for x in range(min(x1, x2), max(x1, x2) + 1):
        map_data[y][x].blocked = False
        map_data[y][x].block_sight = False

def create_v_tunnel(y1, y2, x, map_data):
    """Вертикальный коридор."""
    for y in range(min(y1, y2), max(y1, y2) + 1):
        map_data[y][x].blocked = False
        map_data[y][x].block_sight = False

def generate_map():
    """Генерирует карту с комнатами и коридорами."""
    map_data = [[Tile(True) for _ in range(MAP_WIDTH)] for _ in range(MAP_HEIGHT)]
    rooms = []
    num_rooms = 8
    room_min_size = 6
    room_max_size = 10

    for _ in range(num_rooms):
        w = random.randint(room_min_size, room_max_size)
        h = random.randint(room_min_size, room_max_size)
        x = random.randint(1, MAP_WIDTH - w - 1)
        y = random.randint(1, MAP_HEIGHT - h - 1)
        new_room = Rect(x, y, w, h)
        failed = False
        for other in rooms:
            if new_room.intersect(other):
                failed = True
                break
        if not failed:
            create_room(new_room, map_data)
            if rooms:
                (prev_x, prev_y) = rooms[-1].center()
                (new_x, new_y) = new_room.center()
                if random.random() < 0.5:
                    create_h_tunnel(prev_x, new_x, prev_y, map_data)
                    create_v_tunnel(prev_y, new_y, new_x, map_data)
                else:
                    create_v_tunnel(prev_y, new_y, prev_x, map_data)
                    create_h_tunnel(prev_x, new_x, new_y, map_data)
            rooms.append(new_room)
    return map_data, rooms

class Entity:
    """Сущность: игрок, враг, предмет."""
    def __init__(self, x, y, char, color, name, block=False):
        self.x = x
        self.y = y
        self.char = char
        self.color = color
        self.name = name
        self.block = block

    def move(self, dx, dy, map_data, entities):
        """Пытается переместить сущность на dx, dy."""
        new_x = self.x + dx
        new_y = self.y + dy
        # Проверяем, не выходит ли за границы карты
        if new_x < 0 or new_x >= MAP_WIDTH or new_y < 0 or new_y >= MAP_HEIGHT:
            return False
        if map_data[new_y][new_x].blocked:
            return False
        # Проверяем, не стоит ли на пути другая блокирующая сущность
        for entity in entities:
            if entity is not self and entity.block and entity.x == new_x and entity.y == new_y:
                return False
        self.x = new_x
        self.y = new_y
        return True

def main():
    # Генерируем карту и комнаты
    map_data, rooms = generate_map()

    # Создаём игрока в центре первой комнаты
    start_x, start_y = rooms[0].center()
    player = Entity(start_x, start_y, '@', COLORS['player'], 'Игрок', block=True)

    # Список всех сущностей (игрок + враги + предметы)
    entities = [player]

    # Размещаем врагов и предметы в остальных комнатах
    for room in rooms[1:]:
        if random.random() < 0.6:
            x, y = room.center()
            x += random.randint(-2, 2)
            y += random.randint(-2, 2)
            if 0 <= x < MAP_WIDTH and 0 <= y < MAP_HEIGHT and not map_data[y][x].blocked:
                enemy = Entity(x, y, 'e', COLORS['enemy'], 'Гоблин', block=True)
                entities.append(enemy)
        if random.random() < 0.3:
            x, y = room.center()
            x += random.randint(-1, 1)
            y += random.randint(-1, 1)
            if 0 <= x < MAP_WIDTH and 0 <= y < MAP_HEIGHT and not map_data[y][x].blocked:
                item = Entity(x, y, 'i', COLORS['item'], 'Зелье', block=False)
                entities.append(item)

    # Создаём консоль и окно (без явного tileset – используется системный шрифт)
    console = tcod.Console(SCREEN_WIDTH, SCREEN_HEIGHT, order='F')
    with tcod.context.new(
        width=SCREEN_WIDTH * TILE_SIZE,
        height=SCREEN_HEIGHT * TILE_SIZE,
        title="Рогалик (стрелки – ход, ESC – выход)",
        vsync=True,
    ) as context:

        while True:
            console.clear()

            # Отрисовка карты
            for y in range(MAP_HEIGHT):
                for x in range(MAP_WIDTH):
                    tile = map_data[y][x]
                    if tile.blocked:
                        console.print(x, y, '#', fg=COLORS['wall'])
                    else:
                        console.print(x, y, '.', fg=COLORS['floor'])

            # Отрисовка сущностей (порядок не важен, но игрока можно поверх)
            for entity in entities:
                console.print(entity.x, entity.y, entity.char, fg=entity.color)

            # Обновляем заголовок с количеством врагов
            enemy_count = sum(1 for e in entities if e is not player and e.block)
            context.title = f"Рогалик | Врагов: {enemy_count} | ESC – выход"

            # Отправляем консоль в окно
            context.present(console)

            # Обработка событий
            for event in tcod.event.get():
                if event.type == 'QUIT':
                    return
                if event.type == 'KEYDOWN':
                    dx = dy = 0
                    if event.sym == tcod.event.K_UP:
                        dy = -1
                    elif event.sym == tcod.event.K_DOWN:
                        dy = 1
                    elif event.sym == tcod.event.K_LEFT:
                        dx = -1
                    elif event.sym == tcod.event.K_RIGHT:
                        dx = 1
                    elif event.sym == tcod.event.K_ESCAPE:
                        return

                    if dx != 0 or dy != 0:
                        # Ход игрока
                        moved = player.move(dx, dy, map_data, entities)
                        if moved:
                            # Проверяем, не стоит ли враг на позиции игрока (врезались)
                            for entity in entities[:]:  # копия списка для удаления
                                if entity is not player and entity.block and entity.x == player.x and entity.y == player.y:
                                    # Атакуем врага
                                    print(f"Вы убили {entity.name}!")
                                    entities.remove(entity)
                                    break

                            # Ход врагов (тупой ИИ)
                            for entity in entities:
                                if entity is not player and entity.block:
                                    # С вероятностью 40% двигаются случайно, иначе преследуют игрока
                                    if random.random() < 0.4:
                                        dirs = [(0,1), (0,-1), (1,0), (-1,0)]
                                        dx_e, dy_e = random.choice(dirs)
                                        entity.move(dx_e, dy_e, map_data, entities)
                                    else:
                                        # Упрощённое преследование (по одной оси)
                                        if entity.x < player.x:
                                            entity.move(1, 0, map_data, entities)
                                        elif entity.x > player.x:
                                            entity.move(-1, 0, map_data, entities)
                                        elif entity.y < player.y:
                                            entity.move(0, 1, map_data, entities)
                                        elif entity.y > player.y:
                                            entity.move(0, -1, map_data, entities)
                                    # Если враг наступил на игрока – конец игры
                                    if entity.x == player.x and entity.y == player.y:
                                        print("Вас убили! Игра окончена.")
                                        return

if __name__ == '__main__':
    main()