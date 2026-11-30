import copy
from abc import ABC, abstractmethod
from .observer import Observable, UnitEvent, EventType
from .unit_type_info import UnitTypeInfo
from .neutral_objects import Chest, Trap, Altar, EnergySource


class Unit(Observable, ABC):
    def __init__(self, health, armor, attack, x = 0, y = 0, attack_range = 1, speed = 1):
        super().__init__()
        self._health = health
        self._armor = armor
        self._attack = attack 
        self._x = x
        self._y = y
        self._attack_range = attack_range
        self._speed = speed
        self._buffs = {}   # характеристика -> [прибавка, осталось ходов]

    def __deepcopy__(self, memo):
        # Копия получает все данные юнита, но НЕ получает подписчиков.
        new_unit = self.__class__.__new__(self.__class__)
        memo[id(self)] = new_unit
        for name, value in self.__dict__.items():
            if name == "_observers":
                new_unit._observers = []
            else:
                setattr(new_unit, name, copy.deepcopy(value, memo))
        return new_unit

    @property
    def info(self):
        return UnitTypeInfo.get_info(self.unit_type())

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
        was_alive = self.is_alive()
        before = self._health.value
        self._health.decrease(amount)
        dealt = before - self._health.value
        if dealt > 0:
            self.notify(UnitEvent(EventType.DAMAGED, self, dealt))
        if was_alive and not self.is_alive():
            self.notify(UnitEvent(EventType.DESTROYED, self, dealt))

    def restore_health(self):
        self._health.restore()
    
    def is_alive(self):
        return not self._health.is_zero()
    
    def distance_to(self, other):
       dx = abs(self._x - other.x)
       dy = abs(self._y - other.y)
       return max(dx,dy)
    
    def attack_unit(self, other, defense_bonus = 0):
        if self.distance_to(other) > self._attack_range:
            raise ValueError(f"Target is out of range: distance {self.distance_to(other)}, range {self._attack_range}")
        damage = max(0, self._attack.calculate_damage(other.armor) - defense_bonus)
        other.take_damage(damage)
        return damage

    # ---- временные баффы ----

    def _change_stat(self, stat, amount):
        if stat == "attack":
            if amount >= 0:
                self._attack.increase(amount)
            else:
                self._attack.decrease(-amount)
        elif stat == "attack_range":
            self._attack_range += amount
        elif stat == "speed":
            self._speed += amount
        else:
            raise ValueError(f"Unknown stat: {stat}")

    def apply_buff(self, stat, amount, turns):
        """Временная прибавка. Повторный бафф той же характеристики
        не складывается, а только обновляет таймер."""
        if turns <= 0:
            raise ValueError("Turns must be positive.")
        if stat in self._buffs:
            self._buffs[stat][1] = turns
            return
        self._change_stat(stat, amount)
        self._buffs[stat] = [amount, turns]

    def tick(self):
        """Конец хода: уменьшаем таймеры и откатываем истёкшие баффы."""
        for stat in list(self._buffs):
            self._buffs[stat][1] -= 1
            if self._buffs[stat][1] <= 0:
                self._change_stat(stat, -self._buffs[stat][0])
                del self._buffs[stat]

    # ---- перегрузка операторов (взаимодействие с нейтральными объектами) ----

    def __add__(self, other):
        if not isinstance(other, Chest):
            return NotImplemented
        other.interact(self)
        return self

    def __sub__(self, other):
        if not isinstance(other, Trap):
            return NotImplemented
        other.interact(self)
        return self

    def __mul__(self, other):
        if not isinstance(other, Altar):
            return NotImplemented
        other.interact(self)
        return self

    def __truediv__(self, other):
        if not isinstance(other, EnergySource):
            return NotImplemented
        other.interact(self)
        return self
