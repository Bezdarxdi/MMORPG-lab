import random
import sys
from .base import Base
from .game_field import GameField
from .neutral_objects import Chest, Trap, Altar, EnergySource
from .terrain import Plains, Forest, Swamp, Mountains
from .unit_type import UnitType
from .factories import get_factory
from .errors import GameError
from .combat_system import CombatSystem
from .object_ref import parse_ref
from .game_logging import LoggingProxy

TERRAIN_KINDS = {
    "plains": Plains,
    "forest": Forest,
    "swamp": Swamp,
    "mountains": Mountains,
}

UNIT_SYMBOLS = {
    UnitType.SWORDSMAN: "s",
    UnitType.SPEARMAN: "p",
    UnitType.LIGHT_ARCHER: "a",
    UnitType.HEAVY_ARCHER: "h",
    UnitType.CATAPHRACT: "c",
    UnitType.HORSE_ARCHER: "r",
}

NEIGHBOURS = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]


class GameMediator:
    def __init__(self, width=20, height=10, max_units=30, seed=None, logger=None):
        self._rng = random.Random(seed)
        # Один LoggingProxy на всю игру: его получают поле (юниты, объекты,
        # ландшафт), база и боевая система.
        self._logger = logger if logger is not None else LoggingProxy()
        self.field = GameField(width, height, max_units, self._logger)
        self.combat = CombatSystem(self._logger)
        self.base = None
        self.turn = 0

    @property
    def logger(self):
        return self._logger


    def generate_terrain(self):
        classes = [Plains, Forest, Swamp, Mountains]
        weights = [70, 18, 7, 5]
        for y in range(self.field.height):
            for x in range(self.field.width):
                terrain_class = self._rng.choices(classes, weights)[0]
                self.field.set_terrain(x, y, terrain_class())

    def create_base(self, x, y, **kwargs):
        self.field.set_terrain(x, y, Plains())
        kwargs.setdefault("logger", self._logger)
        self.base = Base(self.field, x, y, **kwargs)
        return self.base

    def create_unit(self, kind, x, y):
        self._check_inside(x, y)
        if (x, y) == (self.base.x, self.base.y):
            raise GameError(f"Клетка ({x},{y}) занята базой.")
        if self.field.get_unit(x, y) is not None:
            raise GameError(f"Клетка ({x},{y}) занята юнитом.")
        return self.base.create_unit(kind, x, y)

    def spawn_enemy(self, kind, x, y):
        factory = get_factory(kind)
        problem = self._cell_problem(factory.unit_type_of(kind), x, y)
        if problem:
            raise GameError(problem)
        unit = factory.create_unit(kind, x, y)
        self.field.add_unit(unit, x, y)
        return unit

    def place_neutral_object(self, obj, x, y):
        if self.base is not None and (x, y) == (self.base.x, self.base.y):
            raise ValueError("This cell is occupied by the base.")
        if self.base is not None and self.base.building_at(x, y) is not None:
            raise ValueError("This cell is occupied by a building.")
        self.field.place_neutral_object(obj, x, y)

    def scatter_neutral_objects(self, chests=3, traps=3, altars=2, sources=2):
        if self.base is None:
            raise ValueError("Create the base first (chests need it).")
        free = [(x, y)
                for y in range(self.field.height)
                for x in range(self.field.width)
                if (x, y) != (self.base.x, self.base.y)
                and self.base.building_at(x, y) is None
                and self.field.get_neutral_object_at(x, y) is None]
        total = chests + traps + altars + sources
        if total > len(free):
            raise OverflowError("Not enough free cells for neutral objects.")
        cells = self._rng.sample(free, total)
        objects = (
            [Chest(self.base, self._rng.randint(30, 100)) for _ in range(chests)]
            + [Trap(self._rng.randint(10, 30)) for _ in range(traps)]
            + [Altar() for _ in range(altars)]
            + [EnergySource() for _ in range(sources)]
        )
        for obj, (x, y) in zip(objects, cells):
            self.field.place_neutral_object(obj, x, y)


    def find_unit(self, unit_id):
        for unit in self.field:
            if unit.id == unit_id:
                return unit
        raise GameError(f"Юнит с id {unit_id} не найден.")

    def find_object(self, object_id):
        for x, y, obj in self.field.iter_neutral_objects():
            if obj.id == object_id:
                return x, y, obj
        raise GameError(f"Объект с id {object_id} не найден.")

    def find_by_ref(self, text):
        """Найти базу, юнита или нейтральный объект по строке вида str(obj)."""
        ref = parse_ref(text)
        if ref.kind == "Base":
            if self.base is None or (self.base.x, self.base.y) != ref.position:
                raise GameError(f"Базы в {ref.position} нет.")
            return self.base
        for unit in self.field:
            if unit.id == ref.id and unit.get_type() == ref.kind:
                return unit
        for _, _, obj in self.field.iter_neutral_objects():
            if obj.id == ref.id and obj.name == ref.kind:
                return obj
        raise GameError(f"Объект {text} не найден.")

    def is_own(self, unit):
        return self.base is not None and self.base.owns(unit)

    def _own_unit(self, unit_id):
        unit = self.find_unit(unit_id)
        if not self.is_own(unit):
            raise GameError(f"Юнит {unit_id} не ваш, им нельзя управлять.")
        return unit


    def _check_inside(self, x, y):
        if not (0 <= x < self.field.width and 0 <= y < self.field.height):
            raise GameError(f"Координаты ({x},{y}) вне поля "
                            f"{self.field.width}x{self.field.height}.")

    def _cell_problem(self, unit_type, x, y):
        if not (0 <= x < self.field.width and 0 <= y < self.field.height):
            return f"Координаты ({x},{y}) вне поля {self.field.width}x{self.field.height}."
        if self.base is not None and (x, y) == (self.base.x, self.base.y):
            return f"Клетка ({x},{y}) занята базой."
        if self.base is not None and self.base.building_at(x, y) is not None:
            return f"Клетка ({x},{y}) занята зданием."
        if self.field.get_unit(x, y) is not None:
            return f"Клетка ({x},{y}) занята юнитом."
        if not self.field.get_terrain(x, y).is_passable(unit_type):
            return f"Ландшафт в ({x},{y}) непроходим для {unit_type.name}."
        return None

    def _move_problem(self, unit, new_x, new_y):
        if not unit.is_alive():
            return "Мёртвый юнит не может ходить."
        problem = self._cell_problem(unit.unit_type(), new_x, new_y)
        if problem:
            return problem
        terrain = self.field.get_terrain(new_x, new_y)
        modifier = terrain.get_speed_modifier(unit.unit_type())
        max_steps = max(1, int(unit.speed * modifier))
        distance = max(abs(new_x - unit.x), abs(new_y - unit.y))
        if distance > max_steps:
            return f"Слишком далеко: {distance} клеток, а можно {max_steps} на этом ландшафте."
        return None


    def move(self, unit, new_x, new_y):
        problem = self._move_problem(unit, new_x, new_y)
        if problem:
            raise GameError(problem)
        self.field.move_unit(unit.x, unit.y, new_x, new_y)
        self.use_object(unit)

    def move_unit(self, unit, new_x, new_y):
        try:
            self.move(unit, new_x, new_y)
            return True
        except GameError:
            return False

    def attack(self, attacker, target):
        if not attacker.is_alive():
            raise ValueError("A dead unit can't attack.")
        terrain = self.field.get_terrain(target.x, target.y)
        bonus = terrain.get_defense_bonus(target.unit_type())
        damage = self.combat.calculate_damage(attacker, target, bonus)
        if not target.is_alive() and self.field.get_unit(target.x, target.y) is target:
            self.field.remove_unit(target.x, target.y)
        return damage

    def player_move(self, unit_id, x, y):
        unit = self._own_unit(unit_id)
        self.move(unit, x, y)
        return unit

    def player_attack(self, unit_id, target_id):
        attacker = self._own_unit(unit_id)
        target = self.find_unit(target_id)
        if target is attacker:
            raise GameError("Юнит не может атаковать сам себя.")
        if self.is_own(target):
            raise GameError("Нельзя атаковать своего юнита.")
        distance = attacker.distance_to(target)
        if distance > attacker.attack_range:
            raise GameError(f"Цель далеко: расстояние {distance}, дальность {attacker.attack_range}.")
        damage = self.attack(attacker, target)
        return damage, target

    def _object_near(self, unit, object_id, object_class, what):
        x, y, obj = self.find_object(object_id)
        if not isinstance(obj, object_class):
            raise GameError(f"Объект {object_id} - это {obj.name}, а нужен {what}.")
        if max(abs(unit.x - x), abs(unit.y - y)) > 1:
            raise GameError(f"Объект {object_id} далеко: нужно стоять на нём или рядом.")
        return x, y, obj

    def collect(self, unit_id, object_id):
        unit = self._own_unit(unit_id)
        x, y, chest = self._object_near(unit, object_id, Chest, "сундук")
        before = self.base.resources
        unit + chest
        if chest.is_consumed:
            self.field.remove_neutral_object(x, y)
        return self.base.resources - before

    def heal(self, unit_id, object_id):
        unit = self._own_unit(unit_id)
        if unit.health.value == unit.health.max_value:
            raise GameError(f"У юнита {unit_id} уже полное здоровье.")
        _, _, source = self._object_near(unit, object_id, EnergySource, "источник энергии")
        unit / source
        return unit

    def use_object(self, unit):
        obj = self.field.get_neutral_object_at(unit.x, unit.y)
        if obj is None:
            return False
        used = obj.interact(unit)
        if obj.is_consumed:
            self.field.remove_neutral_object(unit.x, unit.y)
        return used

    def collect_consumed(self):
        removed = 0
        for x, y, obj in list(self.field.iter_neutral_objects()):
            if obj.is_consumed:
                self.field.remove_neutral_object(x, y)
                removed += 1
        return removed


    def build(self, kind, x, y):
        self._check_inside(x, y)
        if not self.field.get_terrain(x, y).can_build():
            raise GameError(f"В ({x},{y}) строить нельзя: здания ставятся только на равнину.")
        if self.field.get_unit(x, y) is not None:
            raise GameError(f"Клетка ({x},{y}) занята юнитом.")
        if self.field.get_neutral_object_at(x, y) is not None:
            raise GameError(f"На клетке ({x},{y}) лежит объект.")
        return self.base.add_building(kind, x, y)

    def produce(self, kind, building_id):
        building = self.base.get_building(building_id)
        if building.kind != "barracks":
            raise GameError("Юнитов производит только казарма (barracks).")
        unit_type = get_factory(kind).unit_type_of(kind)
        for dx, dy in NEIGHBOURS:
            x, y = building.x + dx, building.y + dy
            if self._cell_problem(unit_type, x, y) is None:
                return self.base.produce_unit(kind, building_id, x, y)
        raise GameError(f"Рядом с казармой {building_id} нет свободной клетки.")

    def research(self, name):
        self.base.research(name)

    def distribute(self, building_id, amount):
        self.base.distribute(building_id, amount)

    def next_turn(self):
        self.turn += 1
        for unit in list(self.field):
            unit.tick()
        income = self.base.collect_income() if self.base is not None else 0
        self._logger.info("GAME", f"turn {self.turn} finished, mines income {income}")
        return income

    def change_terrain(self, kind, x, y):
        if kind not in TERRAIN_KINDS:
            raise GameError(f"Неизвестный ландшафт: {kind}. Доступно: {', '.join(TERRAIN_KINDS)}")
        self._check_inside(x, y)
        terrain = TERRAIN_KINDS[kind]()
        if self.base is not None and (x, y) == (self.base.x, self.base.y) and not terrain.can_build():
            raise GameError("Под базой может быть только равнина.")
        if self.base is not None and self.base.building_at(x, y) is not None and not terrain.can_build():
            raise GameError("Под зданием может быть только равнина.")
        unit = self.field.get_unit(x, y)
        if unit is not None and not terrain.is_passable(unit.unit_type()):
            raise GameError(f"{unit} не может стоять на ландшафте {kind}.")
        if self.field.get_terrain(x, y).name == kind:
            raise GameError(f"В ({x},{y}) уже {kind}.")
        self.field.change_terrain(x, y, terrain)
        return terrain


    def _cell(self, x, y):
        if self.base is not None and (x, y) == (self.base.x, self.base.y):
            return "B", 226
        if self.base is not None:
            building = self.base.building_at(x, y)
            if building is not None:
                return building.symbol(), 208
        unit = self.field.get_unit(x, y)
        if unit is not None:
            symbol = UNIT_SYMBOLS[unit.unit_type()]
            if self.is_own(unit):
                return symbol, 15
            return symbol.upper(), 196
        obj = self.field.get_neutral_object_at(x, y)
        if obj is not None:
            return obj.symbol(), obj.color()
        terrain = self.field.get_terrain(x, y)
        return terrain.symbol(), terrain.color()

    def render(self, use_color=None):
        if use_color is None:
            use_color = sys.stdout.isatty()

        def paint(symbol, color):
            return f"\033[38;5;{color}m{symbol}\033[0m" if use_color else symbol

        border = "X" * (self.field.width + 2)
        lines = [border]
        for y in range(self.field.height):
            row = "".join(paint(*self._cell(x, y)) for x in range(self.field.width))
            lines.append("X" + row + "X")
        lines.append(border)
        return "\n".join(lines)

    def legend(self):
        return ("B база | K казарма M шахта | "
                "юниты: s мечник p копейщик a лёгкий лучник h тяжёлый лучник "
                "c катафракт r конный лучник (строчные - ваши, ЗАГЛАВНЫЕ - враги) | "
                "$ сундук ! ловушка & алтарь + источник | "
                ". равнина * лес ~ болото ^ горы")

    def print_map(self):
        print(self.render())
        print(self.legend())
