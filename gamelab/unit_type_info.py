from dataclasses import dataclass
from .unit_type import UnitType


@dataclass(frozen=True)
class UnitTypeInfo:
    type: UnitType
    max_health: int
    armor: int
    base_attack: int
    attack_range: int
    base_speed: int
    cost: int

    @staticmethod
    def get_info(unit_type):
        if unit_type not in _POOL:
            raise ValueError(f"Unknown unit type: {unit_type}")
        return _POOL[unit_type]


_POOL = {
    UnitType.SWORDSMAN : UnitTypeInfo(
        UnitType.SWORDSMAN, max_health = 100, armor = 10, base_attack = 18,
        attack_range = 1, base_speed = 2, cost = 50),
    UnitType.SPEARMAN : UnitTypeInfo(
        UnitType.SPEARMAN, max_health = 90, armor = 8, base_attack = 20,
        attack_range = 1, base_speed = 3, cost = 60),
    UnitType.LIGHT_ARCHER : UnitTypeInfo(
        UnitType.LIGHT_ARCHER, max_health = 60, armor = 3, base_attack = 14,
        attack_range = 2, base_speed = 2, cost = 70),
    UnitType.HEAVY_ARCHER : UnitTypeInfo(
        UnitType.HEAVY_ARCHER, max_health = 80, armor = 7, base_attack = 22,
        attack_range = 2, base_speed = 1, cost = 90),
    UnitType.CATAPHRACT : UnitTypeInfo(
        UnitType.CATAPHRACT, max_health = 150, armor = 15, base_attack = 25,
        attack_range = 1, base_speed = 4, cost = 150),
    UnitType.HORSE_ARCHER : UnitTypeInfo(
        UnitType.HORSE_ARCHER, max_health = 90, armor = 5, base_attack = 16,
        attack_range = 2, base_speed = 4, cost = 120),
}
