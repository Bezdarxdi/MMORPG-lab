from abc import ABC, abstractmethod


class Unit(ABC):
    def __init__(self, health, armor, attack, x = 0, y = 0, attack_range = 1, speed = 1):
        self._health = health
        self._armor = armor
        self._attack = attack 
        self._x = x
        self._y = y
        self._attack_range = attack_range
        self._speed = speed

    @property
    def speed(self):
        return self._speed

    @property
    def attack_range(self):
        return self._attack_range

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
    def unit_type(self):
        ...

    @abstractmethod
    def get_type(self):
        """Return name of unit's class."""
    
    def take_damage(self, amount):
        self._health.decrease(amount)
    
    def is_alive(self):
        return not self._health.is_zero()
    
    def distance_to(self, other):
       dx = abs(self._x - other.x)
       dy = abs(self._y - other.y)
       return max(dx,dy)
    
    def attack_unit(self, other):
        if self.distance_to(other) > self._attack_range:
            raise ValueError(f"Target is out of range: distance {self.distance_to(other)}, range{self._attack_range}")
        damage = self._attack.calculate_damage(other.armor)
        other.take_damage(damage)

