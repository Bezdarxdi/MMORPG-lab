import copy
from .unit import Unit
from .unit_type import UnitType


class Cavalry(Unit):
    pass


class Cataphract(Cavalry):
    def get_type(self):
        return "Cataphract"

    def clone(self):
        return copy.deepcopy(self)
    
    def unit_type(self):
        return UnitType.CATAPHRACT


class HorseArcher(Cavalry):
    def get_type(self):
        return "HorseArcher"

    def clone(self):
        return copy.deepcopy(self)

    def unit_type(self):
        return UnitType.HORSE_ARCHER
