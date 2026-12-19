import copy
from .unit import Unit
from .unit_type import UnitType


class Infantry(Unit):
    pass


class Swordsman(Infantry):
    def get_type(self):
        return "Swordsman"

    def clone(self):
        return copy.deepcopy(self)

    def unit_type(self):
        return UnitType.SWORDSMAN


class Spearman(Infantry):
    def get_type(self):
        return "Spearman"

    def clone(self):
        return copy.deepcopy(self)
    
    def unit_type(self):
        return UnitType.SPEARMAN
