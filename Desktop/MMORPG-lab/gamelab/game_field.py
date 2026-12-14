import copy
import random
from .game_field_iterator import GameFieldIterator
from .terrain import Plains, Forest, Mountains, Swamp
from .terrain_proxy import TerrainProxy
from .game_logging import NULL_LOGGER


class GameField:
    def __init__(self, width, height, max_units, logger=None):
        if (width <= 0) or (height <= 0):
            raise ValueError("Parameters of field must be positive.")
        if (max_units < 1) or (max_units > (width * height)):
            raise ValueError("There are no cells for this amount of units.")
        self._width = width
        self._height = height
        self._max_units = max_units
        self._cells = [[None] * width for _ in range(height)]
        self._count = 0
        self._logger = logger if logger is not None else NULL_LOGGER
        self._terrain = self._make_plains()
        self._objects = {}

    @property
    def logger(self):
        return self._logger

    def _make_plains(self):
        return [[TerrainProxy(Plains(), self._logger, (x, y)) for x in range(self._width)]
                for y in range(self._height)]

    def __iter__(self):
        return GameFieldIterator(self)

    def __deepcopy__(self, memo):
        # Логгер общий (ссылка), всё остальное - независимые копии.
        new_field = GameField(self._width, self._height, self._max_units, self._logger)
        memo[id(self)] = new_field
        for y in range(self._height):
            for x in range(self._width):
                new_field.set_terrain(x, y, self._terrain[y][x].real)
        for unit in self:
            new_field.add_unit(unit.clone(), unit.x, unit.y)
        for (x, y), obj in self._objects.items():
            new_field._objects[(x, y)] = copy.copy(obj)
        return new_field

    def transfer(self):
        new_field = GameField(self._width, self._height, self._max_units, self._logger)
        new_field._cells = self._cells
        new_field._count = self._count
        new_field._terrain = self._terrain
        new_field._objects = self._objects
        self.clear()
        self._terrain = self._make_plains()
        self._objects = {}
        return new_field

    def fill_with(self, factory, kind, count):
        if count < 0:
            raise ValueError("Count can't be negative.")
        if count > self._max_units - self._count:
            raise OverflowError("Not enough room for this amount of units.")

        free_cells = []
        for y in range(self._height):
            for x in range(self._width):
                if self._cells[y][x] is None:
                    free_cells.append((x, y))

        for x, y in random.sample(free_cells, count):
            self.add_unit(factory.create_unit(kind, x, y), x, y)
        

    @property
    def height(self):
        return self._height
    
    @property
    def width(self):
        return self._width

    @property
    def max_units(self):
        return self._max_units

    def _check_bounds(self, x, y):
        if not(0 <= x < self._width and 0 <= y < self._height):
            raise IndexError(f"({x}, {y}) are not in the field {self._width}x{self._height}.")

    def get_unit(self, x, y):
        self._check_bounds(x, y)
        return self._cells[y][x]

    def add_unit(self, unit, x, y):
        self._check_bounds(x, y)
        if self._count >= self._max_units:
            raise OverflowError("Amount of units on the field is overflowed.")
        if self._cells[y][x] is not None:
            raise ValueError(f"The cell ({x}, {y}) is taken already.")
        unit.move_to(x, y)
        unit.attach_logger(self._logger)
        self._cells[y][x] = unit
        self._count += 1

    def remove_unit(self, x, y):
        self._check_bounds(x, y)
        if self._cells[y][x] is None:
            raise ValueError(f"The cell ({x}, {y}) is empty already.")
        unit = self._cells[y][x]
        self._cells[y][x] = None
        self._count -= 1
        return unit

    def move_unit(self, x, y, new_x, new_y):
        self._check_bounds(x, y)
        self._check_bounds(new_x, new_y)
        if self._cells[y][x] is None:
            raise ValueError(f"The cell ({x}, {y}) is empty.")
        if self._cells[new_y][new_x] is not None:
            raise ValueError(f"The cell ({new_x},{new_y}) is taken already.")
        unit = self._cells[y][x]
        self._cells[y][x] = None
        self._cells[new_y][new_x] = unit
        unit.move(new_x, new_y)

    def clear(self):
        self._cells = [[None] * self._width for _ in range(self._height)]  
        self._count = 0 

    def __len__(self):
        return self._count

    def is_empty(self):
        return self._count == 0


    def get_terrain(self, x, y):
        self._check_bounds(x, y)
        return self._terrain[y][x]

    def set_terrain(self, x, y, terrain):
        """Начальная расстановка ландшафта (генерация карты), без записи в журнал."""
        self._check_bounds(x, y)
        self._terrain[y][x] = TerrainProxy(terrain, self._logger, (x, y))

    def change_terrain(self, x, y, terrain):
        """Смена ландшафта во время игры: через TerrainProxy.change_type, с записью ENV."""
        self._check_bounds(x, y)
        return self._terrain[y][x].change_type(terrain)


    def place_neutral_object(self, obj, x, y):
        self._check_bounds(x, y)
        if (x, y) in self._objects:
            raise ValueError(f"The cell ({x}, {y}) already has a neutral object.")
        obj.attach_logger(self._logger)
        self._objects[(x, y)] = obj

    def get_neutral_object_at(self, x, y):
        self._check_bounds(x, y)
        return self._objects.get((x, y))

    def remove_neutral_object(self, x, y):
        self._check_bounds(x, y)
        if (x, y) not in self._objects:
            raise ValueError(f"There is no neutral object at ({x}, {y}).")
        return self._objects.pop((x, y))

    def neutral_count(self):
        return len(self._objects)

    def iter_neutral_objects(self):
        for (x, y), obj in sorted(self._objects.items(), key=lambda item: (item[0][1], item[0][0])):
            yield x, y, obj
