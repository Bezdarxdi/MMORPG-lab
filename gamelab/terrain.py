from abc import ABC, abstractmethod
from .unit_type import UnitType


class Terrain(ABC):
    @abstractmethod
    def is_passable(self, unit_type):
        ...

    @abstractmethod
    def get_speed_modifier(self, unit_type):
        ...

    @abstractmethod
    def get_defense_bonus(self, unit_type):
        ...

    @abstractmethod
    def symbol(self):
        ...

    @abstractmethod
    def color(self):
        ...

    def can_build(self):
        return False

    @property
    def name(self):
        return type(self).__name__.lower()

    def __str__(self):
        return self.name


class Forest(Terrain):
    _blocked = {UnitType.CATAPHRACT, UnitType.HORSE_ARCHER, UnitType.HEAVY_ARCHER}

    def is_passable(self, unit_type):
        return unit_type not in self._blocked

    def get_speed_modifier(self, unit_type):
        return 0.5

    def get_defense_bonus(self, unit_type):
        if unit_type in self._blocked:
            return 0
        return 3

    def symbol(self):
        return "*"

    def color(self):
        return 22


class Swamp(Terrain):
    _slowed = {UnitType.CATAPHRACT, UnitType.HEAVY_ARCHER}

    def is_passable(self, unit_type):
        return True

    def get_speed_modifier(self, unit_type):
        if unit_type in self._slowed:
            return 0.25
        else: 
            return 0.5

    def get_defense_bonus(self, unit_type):
        return 0

    def symbol(self):
        return "~"

    def color(self):
        return 58


class Mountains(Terrain):
    _blocked = {UnitType.CATAPHRACT, UnitType.HORSE_ARCHER, UnitType.HEAVY_ARCHER}

    def is_passable(self, unit_type):
        return unit_type not in self._blocked

    def get_speed_modifier(self, unit_type):
        return 0.5

    def get_defense_bonus(self, unit_type):
        if unit_type in self._blocked:
            return 0
        return 5

    def symbol(self):
        return "^"

    def color(self):
        return 244


class Plains(Terrain):
    def is_passable(self, unit_type):
        return True

    def can_build(self):
        return True

    def get_speed_modifier(self, unit_type):
        return 1

    def get_defense_bonus(self, unit_type):
        return 0

    def symbol(self):
        return "."

    def color(self):
        return 70
