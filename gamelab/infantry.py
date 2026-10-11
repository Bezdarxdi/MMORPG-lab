import copy
from .unit import Unit

class Infantry(Unit):
    pass


class Swordsman(Infantry):
    def get_type(self):
        return "Swordsman"

    def clone(self):
        return copy.deepcopy(self)


class Spearman(Infantry):
    def get_type(self):
        return "Spearman"

    def clone(self):
        return copy.deepcopy(self)