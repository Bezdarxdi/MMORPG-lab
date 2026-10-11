import copy
from .unit import Unit


class Archer(Unit):
    def __init__(self, health, armor, attack, x=0, y=0, attack_range=5):
        super().__init__(health, armor, attack, x, y)
        self._attack_range = attack_range

    @property
    def attack_range(self):
        return self._attack_range


class LightArcher(Archer):
    def get_type(self):
        return "LightArcher"

    def clone(self):
        return copy.deepcopy(self)


class HeavyArcher(Archer):
    def get_type(self):
        return "HeavyArcher"

    def clone(self):
        return copy.deepcopy(self)

