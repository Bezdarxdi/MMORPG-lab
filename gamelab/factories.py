from abc import ABC, abstractmethod
from .attributes import Health, Attack, Armor
from .infantry import Swordsman, Spearman
from .archers import LightArcher, HeavyArcher
from .cavalry import Cataphract, HorseArcher


class UnitFactory(ABC):
    @abstractmethod
    def create_unit(self, kind, x=0, y=0):
        ...


class InfantryFactory(UnitFactory):
    def create_unit(self, kind, x=0, y=0):
        if kind == "swordsman":
            return Swordsman(Health(100), Armor(10), Attack(18), x, y, speed = 2)
        if kind == "spearman":
            return Spearman(Health(90), Armor(8), Attack(20), x, y, speed = 3)
        else:
            raise ValueError(f"Unknown infantry unit: {kind}")


class ArcherFactory(UnitFactory):
    def create_unit(self, kind, x=0, y=0):
        if kind == "light":
            return LightArcher(Health(60), Armor(3), Attack(14), x, y, attack_range=2, speed = 2)
        if kind == "heavy":
            return HeavyArcher(Health(80), Armor(7), Attack(22), x, y, attack_range=2, speed = 1)
        else:
            raise ValueError(f"Unknown archer unit: {kind}")


class CavalryFactory(UnitFactory):
    def create_unit(self, kind, x=0, y=0):
        if kind == "cataphract":
            return Cataphract(Health(150), Armor(15), Attack(25), x, y, speed = 4)
        if kind == "horse_archer":
            return HorseArcher(Health(90), Armor(5), Attack(16), x, y, attack_range = 2, speed = 4)
        else:
            raise ValueError(f"Unknown cavalry unit: {kind}")