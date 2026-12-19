from abc import ABC, abstractmethod
from .unit_type import UnitType
from .game_logging import NULL_LOGGER
from .strategies import (
    AttackBoostStrategy, RangeBoostStrategy, SpeedBoostStrategy,
    HealthRestoreStrategy, DamageStrategy, ResourceStrategy,
)

ENV = "ENV"


class NeutralObject(ABC):
    _single_use = False
    _next_id = 1

    def __init__(self, strategy=None):
        self._strategy = strategy
        self._consumed = False
        self._id = NeutralObject._next_id
        NeutralObject._next_id += 1
        self._logger = NULL_LOGGER

    def attach_logger(self, logger):
        self._logger = logger if logger is not None else NULL_LOGGER

    def __str__(self):
        return f"{self.name} (ID={self._id})"

    @staticmethod
    def reset_ids():
        NeutralObject._next_id = 1

    @staticmethod
    def next_id():
        return NeutralObject._next_id

    @staticmethod
    def set_next_id(value):
        NeutralObject._next_id = value

    def restore_state(self, object_id, consumed):
        self._id = object_id
        self._consumed = consumed

    @property
    def charges(self):
        if not self._single_use:
            return -1
        return 0 if self._consumed else 1

    def save_params(self):
        return {}

    @property
    def id(self):
        return self._id

    @property
    def name(self):
        return type(self).__name__

    @property
    def is_consumed(self):
        return self._consumed

    def _select_strategy(self, unit):
        return self._strategy

    def interact(self, unit):
        if self._consumed or not unit.is_alive():
            return False
        strategy = self._select_strategy(unit)
        if strategy is None:
            self._logger.info(ENV, f"{self} activated by {unit}: no effect")
            return False
        self._logger.info(ENV, f"{self} activated by {unit}: {strategy.describe()}")
        strategy.apply(unit)
        if self._single_use:
            self._consumed = True
        return True

    @abstractmethod
    def symbol(self):
        ...

    @abstractmethod
    def color(self):
        ...


class Chest(NeutralObject):
    _single_use = True

    def __init__(self, base, gold):
        super().__init__(ResourceStrategy(base, gold))
        self._gold = gold

    def save_params(self):
        return {"gold": self._gold}

    def symbol(self):
        return "$"

    def color(self):
        return 220


class Trap(NeutralObject):
    _single_use = True

    def __init__(self, damage):
        super().__init__(DamageStrategy(damage))
        self._damage = damage

    def save_params(self):
        return {"damage": self._damage}

    def symbol(self):
        return "!"

    def color(self):
        return 196


class Altar(NeutralObject):
    def __init__(self, turns=3):
        super().__init__()
        self._turns = turns
        attack = AttackBoostStrategy(6, turns)
        reach = RangeBoostStrategy(1, turns)
        speed = SpeedBoostStrategy(2, turns)
        self._strategies = {
            UnitType.SWORDSMAN: attack,
            UnitType.SPEARMAN: attack,
            UnitType.LIGHT_ARCHER: reach,
            UnitType.HEAVY_ARCHER: reach,
            UnitType.CATAPHRACT: speed,
            UnitType.HORSE_ARCHER: speed,
        }

    def _select_strategy(self, unit):
        return self._strategies.get(unit.unit_type())

    def save_params(self):
        return {"turns": self._turns}

    def symbol(self):
        return "&"

    def color(self):
        return 201


class EnergySource(NeutralObject):
    def __init__(self):
        super().__init__(HealthRestoreStrategy())

    def symbol(self):
        return "+"

    def color(self):
        return 51
