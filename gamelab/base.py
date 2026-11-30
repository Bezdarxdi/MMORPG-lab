import logging
import time
from .attributes import Health
from .observer import IObserver, EventType, UnitEvent
from .factories import InfantryFactory, ArcherFactory, CavalryFactory

log = logging.getLogger("game.base")


class Base(IObserver):
    """База: создаёт юнитов, ведёт их учёт и наблюдает за ними (Observer)."""

    def __init__(self, field, x, y, health=500, max_units=10,
                 defense_level=2, resources=1000):
        if health <= 0:
            raise ValueError("Base health must be positive.")
        if max_units < 1:
            raise ValueError("Base must allow at least one unit.")
        if defense_level < 0 or resources < 0:
            raise ValueError("Defense level and resources can't be negative.")
        field.get_terrain(x, y)   # проверка, что клетка есть на поле
        self._field = field
        self._x = x
        self._y = y
        self._health = Health(health)
        self._max_units = max_units
        self._defense_level = defense_level
        self._resources = resources
        self._units = []
        self._destroyed_history = []
        self._factories = {
            "swordsman": InfantryFactory(),
            "spearman": InfantryFactory(),
            "light": ArcherFactory(),
            "heavy": ArcherFactory(),
            "cataphract": CavalryFactory(),
            "horse_archer": CavalryFactory(),
        }

    @property
    def x(self):
        return self._x

    @property
    def y(self):
        return self._y

    @property
    def health(self):
        return self._health

    @property
    def max_units(self):
        return self._max_units

    @property
    def defense_level(self):
        return self._defense_level

    @property
    def resources(self):
        return self._resources

    @property
    def units(self):
        return tuple(self._units)

    @property
    def unit_count(self):
        return len(self._units)

    @property
    def destroyed_history(self):
        return tuple(self._destroyed_history)

    @property
    def is_destroyed(self):
        return self._health.is_zero()

    # ---- ресурсы ----

    def add_resources(self, amount):
        if amount < 0:
            raise ValueError("Amount can't be negative.")
        self._resources += amount
        log.info("[Base] resources +%d -> %d", amount, self._resources)

    def spend_resources(self, amount):
        if amount < 0:
            raise ValueError("Amount can't be negative.")
        if amount > self._resources:
            raise ValueError(f"Not enough resources: need {amount}, have {self._resources}.")
        self._resources -= amount

    # ---- создание юнитов ----

    def create_unit(self, kind, x, y):
        if self.is_destroyed:
            raise ValueError("The base is destroyed and can't create units.")
        if len(self._units) >= self._max_units:
            raise OverflowError("The base unit limit is reached.")
        if kind not in self._factories:
            raise ValueError(f"Unknown unit kind: {kind}")
        if (x, y) == (self._x, self._y):
            raise ValueError("This cell is occupied by the base.")

        unit = self._factories[kind].create_unit(kind, x, y)
        if not self._field.get_terrain(x, y).is_passable(unit.unit_type()):
            raise ValueError(f"{unit.get_type()} can't stand on this terrain.")
        cost = unit.info.cost
        if cost > self._resources:
            raise ValueError(f"Not enough resources: need {cost}, have {self._resources}.")

        self._field.add_unit(unit, x, y)   # может бросить ошибку, тогда ничего не изменилось
        self.spend_resources(cost)
        unit.subscribe(self)
        self._units.append(unit)
        unit.notify(UnitEvent(EventType.CREATED, unit))
        return unit

    # ---- здоровье базы ----

    def take_damage(self, amount):
        if amount < 0:
            raise ValueError("Amount can't be negative.")
        effective = max(0, amount - self._defense_level)
        self._health.decrease(effective)
        log.info("[Base] takes %d damage (defense %d), health %d",
                 effective, self._defense_level, self._health.value)
        if self.is_destroyed:
            log.info("[Base] DESTROYED")
        return effective

    # ---- Observer ----

    def on_unit_event(self, event):
        unit = event.unit
        stamp = time.strftime("%H:%M:%S", time.localtime(event.timestamp))
        if event.type == EventType.CREATED:
            log.info("[Base] %s: %s created at (%d,%d). Units: %d/%d",
                     stamp, unit.get_type(), unit.x, unit.y,
                     len(self._units), self._max_units)
        elif event.type == EventType.DAMAGED:
            log.info("[Base] %s: %s took %d damage, health %d",
                     stamp, unit.get_type(), event.damage, unit.health.value)
        elif event.type == EventType.DESTROYED:
            self._handle_destroyed(unit, stamp)

    def _handle_destroyed(self, unit, stamp):
        if unit in self._units:
            self._units.remove(unit)
        self._destroyed_history.append((unit.get_type(), unit.x, unit.y, stamp))
        unit.unsubscribe(self)
        if self._field.get_unit(unit.x, unit.y) is unit:
            self._field.remove_unit(unit.x, unit.y)
        log.info("[Base] %s: %s destroyed at (%d,%d). Units: %d/%d",
                 stamp, unit.get_type(), unit.x, unit.y,
                 len(self._units), self._max_units)
