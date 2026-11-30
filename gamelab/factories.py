from abc import ABC, abstractmethod
from .attributes import Health, Attack, Armor
from .infantry import Swordsman, Spearman
from .archers import LightArcher, HeavyArcher
from .cavalry import Cataphract, HorseArcher
from .unit_type import UnitType
from .unit_type_info import UnitTypeInfo


def _build_unit(unit_class, unit_type, x, y):
    """Собирает юнит из карточки UnitTypeInfo."""
    info = UnitTypeInfo.get_info(unit_type)
    return unit_class(
        Health(info.max_health),
        Armor(info.armor),
        Attack(info.base_attack),
        x, y,
        attack_range=info.attack_range,
        speed=info.base_speed,
    )


class UnitFactory(ABC):
    @abstractmethod
    def create_unit(self, kind, x=0, y=0):
        ...


class InfantryFactory(UnitFactory):
    _units = {
        "swordsman": (Swordsman, UnitType.SWORDSMAN),
        "spearman": (Spearman, UnitType.SPEARMAN),
    }

    def create_unit(self, kind, x=0, y=0):
        if kind not in self._units:
            raise ValueError(f"Unknown infantry unit: {kind}")
        unit_class, unit_type = self._units[kind]
        return _build_unit(unit_class, unit_type, x, y)


class ArcherFactory(UnitFactory):
    _units = {
        "light": (LightArcher, UnitType.LIGHT_ARCHER),
        "heavy": (HeavyArcher, UnitType.HEAVY_ARCHER),
    }

    def create_unit(self, kind, x=0, y=0):
        if kind not in self._units:
            raise ValueError(f"Unknown archer unit: {kind}")
        unit_class, unit_type = self._units[kind]
        return _build_unit(unit_class, unit_type, x, y)


class CavalryFactory(UnitFactory):
    _units = {
        "cataphract": (Cataphract, UnitType.CATAPHRACT),
        "horse_archer": (HorseArcher, UnitType.HORSE_ARCHER),
    }

    def create_unit(self, kind, x=0, y=0):
        if kind not in self._units:
            raise ValueError(f"Unknown cavalry unit: {kind}")
        unit_class, unit_type = self._units[kind]
        return _build_unit(unit_class, unit_type, x, y)
