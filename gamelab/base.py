import time
from .attributes import Health
from .observer import IObserver, EventType, UnitEvent
from .factories import get_factory
from .building import Building, BUILDING_COSTS, MINE_INCOME
from .unit_type_info import UnitTypeInfo

SOURCE = "BASE"

UPGRADES = {
    "attack_upgrade": ("attack", 3, 150),
    "armor_upgrade": ("armor", 2, 150),
}


class Base(IObserver):
    def __init__(self, field, x, y, health=500, max_units=10,
                 defense_level=2, resources=1000, logger=None):
        if health <= 0:
            raise ValueError("Base health must be positive.")
        if max_units < 1:
            raise ValueError("Base must allow at least one unit.")
        if defense_level < 0 or resources < 0:
            raise ValueError("Defense level and resources can't be negative.")
        field.get_terrain(x, y)
        self._field = field
        self._x = x
        self._y = y
        self._health = Health(health)
        self._max_units = max_units
        self._defense_level = defense_level
        self._resources = resources
        self._units = []
        self._destroyed_history = []
        self._buildings = []
        self._reserves = {}
        self._researched = []
        self._logger = logger if logger is not None else field.logger

    def __str__(self):
        return (f"Base at ({self._x},{self._y}) hp {self._health.value}/{self._health.max_value}, "
                f"units {len(self._units)}/{self._max_units}, gold {self._resources}")

    @property
    def logger(self):
        return self._logger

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

    @property
    def buildings(self):
        return tuple(self._buildings)

    @property
    def researched(self):
        return tuple(self._researched)

    def reserve_of(self, building_id):
        return self._reserves.get(building_id, 0)

    @property
    def total_resources(self):
        return self._resources + sum(self._reserves.values())

    def owns(self, unit):
        return unit in self._units

    @property
    def reserves(self):
        return dict(self._reserves)

    def adopt_unit(self, unit):
        if unit in self._units:
            return
        unit.subscribe(self)
        self._units.append(unit)

    def restore_state(self, health, buildings, reserves, researched, destroyed_history):
        self._health = Health(health, self._health.max_value)
        self._buildings = list(buildings)
        self._reserves = dict(reserves)
        self._researched = list(researched)
        self._destroyed_history = list(destroyed_history)


    def add_resources(self, amount):
        if amount < 0:
            raise ValueError("Amount can't be negative.")
        self._resources += amount
        self._logger.info(SOURCE, f"resources +{amount} -> {self._resources}")

    def spend_resources(self, amount):
        if amount < 0:
            raise ValueError("Amount can't be negative.")
        if amount > self._resources:
            raise ValueError(f"Not enough resources: need {amount}, have {self._resources}.")
        self._resources -= amount

    def distribute(self, building_id, amount):
        if amount <= 0:
            raise ValueError("Сумма должна быть больше нуля.")
        building = self.get_building(building_id)
        if amount > self._resources:
            raise ValueError(f"Не хватает ресурсов: нужно {amount}, есть {self._resources}.")
        self._resources -= amount
        self._reserves[building.id] += amount
        self._logger.info(SOURCE, f"{amount} gold reserved for {building}, free {self._resources}")


    def create_unit(self, kind, x, y):
        return self._create(kind, x, y, None)

    def produce_unit(self, kind, building_id, x, y):
        building = self.get_building(building_id)
        if building.kind != "barracks":
            raise ValueError("Юнитов производит только казарма (barracks).")
        return self._create(kind, x, y, building)

    def _create(self, kind, x, y, building):
        if self.is_destroyed:
            raise ValueError("The base is destroyed and can't create units.")
        if len(self._units) >= self._max_units:
            raise OverflowError("The base unit limit is reached.")
        factory = get_factory(kind)
        if (x, y) == (self._x, self._y):
            raise ValueError("This cell is occupied by the base.")
        if self.building_at(x, y) is not None:
            raise ValueError("Клетка занята зданием.")

        unit_type = factory.unit_type_of(kind)
        if not self._field.get_terrain(x, y).is_passable(unit_type):
            raise ValueError(f"{kind} не может стоять на этом ландшафте.")
        cost = UnitTypeInfo.get_info(unit_type).cost
        from_reserve = 0
        if building is not None:
            from_reserve = min(cost, self._reserves[building.id])
        from_free = cost - from_reserve
        if from_free > self._resources:
            raise ValueError(f"Not enough resources: need {cost}, have {self._resources + from_reserve}.")

        if self._field.get_unit(x, y) is not None:
            raise ValueError(f"Клетка ({x},{y}) занята юнитом.")

        unit = factory.create_unit(kind, x, y)
        self._field.add_unit(unit, x, y)
        self._resources -= from_free
        if building is not None:
            self._reserves[building.id] -= from_reserve
        for name in self._researched:
            stat, amount, _ = UPGRADES[name]
            unit.upgrade(stat, amount)
        unit.subscribe(self)
        self._units.append(unit)
        unit.notify(UnitEvent(EventType.CREATED, unit))
        return unit


    def get_building(self, building_id):
        for building in self._buildings:
            if building.id == building_id:
                return building
        raise ValueError(f"Здание с id {building_id} не найдено.")

    def building_at(self, x, y):
        for building in self._buildings:
            if (building.x, building.y) == (x, y):
                return building
        return None

    def add_building(self, kind, x, y):
        if kind not in BUILDING_COSTS:
            raise ValueError(f"Неизвестное здание: {kind}. Доступно: {', '.join(BUILDING_COSTS)}")
        if (x, y) == (self._x, self._y):
            raise ValueError("Клетка занята базой.")
        if self.building_at(x, y) is not None:
            raise ValueError("Клетка уже занята зданием.")
        cost = BUILDING_COSTS[kind]
        if cost > self._resources:
            raise ValueError(f"Не хватает ресурсов: нужно {cost}, есть {self._resources}.")
        building = Building(kind, x, y)
        self._resources -= cost
        self._buildings.append(building)
        self._reserves[building.id] = 0
        self._logger.info(SOURCE, f"{building} construction at ({x},{y}) completed, "
                                  f"cost {cost}, gold left {self._resources}")
        return building

    def collect_income(self):
        mines = sum(1 for b in self._buildings if b.kind == "mine")
        income = mines * MINE_INCOME
        if income > 0:
            self.add_resources(income)
        return income


    def research(self, name):
        if name not in UPGRADES:
            raise ValueError(f"Неизвестное исследование: {name}. Доступно: {', '.join(UPGRADES)}")
        if name in self._researched:
            raise ValueError(f"{name} уже исследовано.")
        stat, amount, cost = UPGRADES[name]
        if cost > self._resources:
            raise ValueError(f"Не хватает ресурсов: нужно {cost}, есть {self._resources}.")
        self._resources -= cost
        self._researched.append(name)
        for unit in self._units:
            unit.upgrade(stat, amount)
        self._logger.info(SOURCE, f"research '{name}' completed: {stat} +{amount} "
                                  f"for {len(self._units)} units")


    def take_damage(self, amount):
        if amount < 0:
            raise ValueError("Amount can't be negative.")
        effective = max(0, amount - self._defense_level)
        self._health.decrease(effective)
        self._logger.info(SOURCE, f"base takes {effective} damage (defense {self._defense_level}), "
                                  f"health {self._health.value}/{self._health.max_value}")
        if self.is_destroyed:
            self._logger.alert(SOURCE, f"base at ({self._x},{self._y}) destroyed!")
        return effective


    def on_unit_event(self, event):
        unit = event.unit
        stamp = time.strftime("%H:%M:%S", time.localtime(event.timestamp))
        if event.type == EventType.CREATED:
            self._logger.info(SOURCE, f"created unit {unit} at ({unit.x},{unit.y}), "
                                      f"units {len(self._units)}/{self._max_units}")
        elif event.type == EventType.DESTROYED:
            self._handle_destroyed(unit, stamp)

    def _handle_destroyed(self, unit, stamp):
        if unit in self._units:
            self._units.remove(unit)
        self._destroyed_history.append((unit.get_type(), unit.x, unit.y, stamp))
        unit.unsubscribe(self)
        if self._field.get_unit(unit.x, unit.y) is unit:
            self._field.remove_unit(unit.x, unit.y)
        self._logger.warning(SOURCE, f"lost unit {unit} at ({unit.x},{unit.y}), "
                                     f"units {len(self._units)}/{self._max_units}")
