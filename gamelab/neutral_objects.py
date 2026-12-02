import logging
from abc import ABC, abstractmethod
from .unit_type import UnitType
from .strategies import (
    AttackBoostStrategy, RangeBoostStrategy, SpeedBoostStrategy,
    HealthRestoreStrategy, DamageStrategy, ResourceStrategy,
)

log = logging.getLogger("game.neutral")


class NeutralObject(ABC):
    _single_use = False

    def __init__(self, strategy=None):
        self._strategy = strategy
        self._consumed = False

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
            log.info("[%s] no effect on %s", type(self).__name__, unit.get_type())
            return False
        strategy.apply(unit)
        log.info("[%s] %s used it (%s)", type(self).__name__, unit.get_type(),
                 type(strategy).__name__)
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

    def symbol(self):
        return "$"

    def color(self):
        return 220


class Trap(NeutralObject):
    _single_use = True

    def __init__(self, damage):
        super().__init__(DamageStrategy(damage))

    def symbol(self):
        return "!"

    def color(self):
        return 196


class Altar(NeutralObject):

    def __init__(self, turns=3):
        super().__init__()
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

    def symbol(self):
        return "A"

    def color(self):
        return 201


class EnergySource(NeutralObject):

    def __init__(self):
        super().__init__(HealthRestoreStrategy())

    def symbol(self):
        return "+"

    def color(self):
        return 51
