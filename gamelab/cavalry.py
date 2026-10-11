import copy
from .unit import Unit


class Cavalry(Unit):
    pass


class Cataphract(Cavalry):
    def get_type(self):
        return "Cataphract"

    def clone(self):
        return copy.deepcopy(self)


class HorseArcher(Cavalry):
    def get_type(self):
        return "HorseArcher"

    def clone(self):
        return copy.deepcopy(self)