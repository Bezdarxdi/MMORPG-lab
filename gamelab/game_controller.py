import logging
import random
import sys
from .base import Base
from .game_field import GameField
from .neutral_objects import Chest, Trap, Altar, EnergySource
from .terrain import Plains, Forest, Swamp, Mountains
from .unit_type import UnitType

log = logging.getLogger("game.controller")

UNIT_SYMBOLS = {
    UnitType.SWORDSMAN: "s",
    UnitType.SPEARMAN: "p",
    UnitType.LIGHT_ARCHER: "a",
    UnitType.HEAVY_ARCHER: "h",
    UnitType.CATAPHRACT: "c",
    UnitType.HORSE_ARCHER: "r",
}


class GameController:
    """Связывает базу, карту, юнитов и нейтральные объекты."""

    def __init__(self, width=20, height=10, max_units=30, seed=None):
        self._rng = random.Random(seed)
        self.field = GameField(width, height, max_units)
        self.base = None
        self.turn = 0

    # ---- подготовка карты ----

    def generate_terrain(self):
        classes = [Plains, Forest, Swamp, Mountains]
        weights = [70, 18, 7, 5]
        for y in range(self.field.height):
            for x in range(self.field.width):
                terrain_class = self._rng.choices(classes, weights)[0]
                self.field.set_terrain(x, y, terrain_class())

    def create_base(self, x, y, **kwargs):
        self.field.set_terrain(x, y, Plains())
        self.base = Base(self.field, x, y, **kwargs)
        return self.base

    def create_unit(self, kind, x, y):
        return self.base.create_unit(kind, x, y)

    def place_neutral_object(self, obj, x, y):
        if self.base is not None and (x, y) == (self.base.x, self.base.y):
            raise ValueError("This cell is occupied by the base.")
        self.field.place_neutral_object(obj, x, y)

    def scatter_neutral_objects(self, chests=3, traps=3, altars=2, sources=2):
        if self.base is None:
            raise ValueError("Create the base first (chests need it).")
        free = [(x, y)
                for y in range(self.field.height)
                for x in range(self.field.width)
                if (x, y) != (self.base.x, self.base.y)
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

    # ---- действия юнитов ----

    def move_unit(self, unit, new_x, new_y):
        """Возвращает True, если юнит переместился. Нарушение правил даёт False."""
        if not unit.is_alive():
            return False
        terrain = self.field.get_terrain(new_x, new_y)   # заодно проверка границ
        name = unit.get_type()
        if self.base is not None and (new_x, new_y) == (self.base.x, self.base.y):
            log.info("[Move] %s: cell (%d,%d) is the base", name, new_x, new_y)
            return False
        if self.field.get_unit(new_x, new_y) is not None:
            log.info("[Move] %s: cell (%d,%d) is occupied", name, new_x, new_y)
            return False
        if not terrain.is_passable(unit.unit_type()):
            log.info("[Move] %s: (%d,%d) is impassable for this unit", name, new_x, new_y)
            return False
        modifier = terrain.get_speed_modifier(unit.unit_type())
        max_steps = max(1, int(unit.speed * modifier))
        distance = max(abs(new_x - unit.x), abs(new_y - unit.y))
        if distance > max_steps:
            log.info("[Move] %s: distance %d > allowed %d on this terrain",
                     name, distance, max_steps)
            return False
        old_x, old_y = unit.x, unit.y
        self.field.move_unit(old_x, old_y, new_x, new_y)
        log.info("[Move] %s (%d,%d) -> (%d,%d)", name, old_x, old_y, new_x, new_y)
        self.use_object(unit)
        return True

    def attack(self, attacker, target):
        if not attacker.is_alive():
            raise ValueError("A dead unit can't attack.")
        terrain = self.field.get_terrain(target.x, target.y)
        bonus = terrain.get_defense_bonus(target.unit_type())
        damage = attacker.attack_unit(target, bonus)
        log.info("[Attack] %s hits %s: damage %d (terrain defense %d)",
                 attacker.get_type(), target.get_type(), damage, bonus)
        if not target.is_alive() and self.field.get_unit(target.x, target.y) is target:
            # Юнит не принадлежал базе, поэтому убираем его с поля сами.
            self.field.remove_unit(target.x, target.y)
            log.info("[Attack] %s removed from the field", target.get_type())
        return damage

    def use_object(self, unit):
        obj = self.field.get_neutral_object_at(unit.x, unit.y)
        if obj is None:
            return False
        used = obj.interact(unit)
        if obj.is_consumed:
            self.field.remove_neutral_object(unit.x, unit.y)
        return used

    def collect_consumed(self):
        """Убирает с карты использованные объекты (после ручных операторов)."""
        removed = 0
        for x, y, obj in list(self.field.iter_neutral_objects()):
            if obj.is_consumed:
                self.field.remove_neutral_object(x, y)
                removed += 1
        return removed

    def next_turn(self):
        self.turn += 1
        for unit in list(self.field):
            unit.tick()
        log.info("[Turn] %d finished", self.turn)

    # ---- отрисовка ----

    def _cell(self, x, y):
        if self.base is not None and (x, y) == (self.base.x, self.base.y):
            return "B", 226
        unit = self.field.get_unit(x, y)
        if unit is not None:
            return UNIT_SYMBOLS[unit.unit_type()], 15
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

    def print_map(self):
        print(self.render())
        print("B base | s p a h c r units | $ chest ! trap A altar + source | "
              ". plains * forest ~ swamp ^ mountains")
