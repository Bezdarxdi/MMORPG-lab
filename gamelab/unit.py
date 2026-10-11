from abc import ABC, abstractmethod


class Unit(ABC):
    def __init__(self, health, armor, attack, x=0, y=0):
        self._health = health
        self._armor = armor
        self._attack = attack 
        self._x = x
        self._y = y

    @property
    def health(self):
        return self._health

    @property
    def armor(self):
        return self._armor

    @property
    def attack(self):
        return self._attack

    @property
    def x(self):
        return self._x

    @property
    def y(self):
        return self._y

    def move_to(self, x, y):
        self._x = x
        self._y = y

    @abstractmethod
    def clone(self):
        ...

    @abstractmethod
    def get_type(self):
        """Return name of unit's class."""