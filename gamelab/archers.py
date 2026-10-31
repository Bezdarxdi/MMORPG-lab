import copy
from .unit import Unit
from .unit_type import UnitType


class Archer(Unit):
    pass


class LightArcher(Archer):
    def get_type(self):
        return "LightArcher"

    def clone(self):
        return copy.deepcopy(self)
    
    def unit_type(self):
        return UnitType.LIGHT_ARCHER


class HeavyArcher(Archer):
    def get_type(self):
        return "HeavyArcher"

    def clone(self):
        return copy.deepcopy(self)
    
    def unit_type(self):
        return UnitType.HEAVY_ARCHER

