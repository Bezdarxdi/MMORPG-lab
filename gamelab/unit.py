import copy
from abc import ABC, abstractmethod
from .observer import Observable, UnitEvent, EventType
from .unit_type_info import UnitTypeInfo
from .attributes import Health, Armor, Attack
from .neutral_objects import Chest, Trap, Altar, EnergySource
from .game_logging import NULL_LOGGER


class Unit(Observable, ABC):
    _next_id = 1

    def __init__(self, health, armor, attack, x = 0, y = 0, attack_range = 1, speed = 1):
        super().__init__()
        self._id = Unit._new_id()
        self._health = health
        self._armor = armor
        self._attack = attack 
        self._x = x
        self._y = y
        self._attack_range = attack_range
        self._speed = speed
        self._buffs = {}
        self._logger = NULL_LOGGER

    def __deepcopy__(self, memo):
        new_unit = self.__class__.__new__(self.__class__)
        memo[id(self)] = new_unit
        for name, value in self.__dict__.items():
            if name == "_observers":
                new_unit._observers = []
            elif name == "_logger":
                new_unit._logger = value
            else:
                setattr(new_unit, name, copy.deepcopy(value, memo))
        new_unit._id = Unit._new_id()
        return new_unit

    @staticmethod
    def _new_id():
        new_id = Unit._next_id
        Unit._next_id += 1
        return new_id

    @staticmethod
    def reset_ids():
        Unit._next_id = 1

    @staticmethod
    def next_id():
        return Unit._next_id

    @staticmethod
    def set_next_id(value):
        Unit._next_id = value

    def restore_state(self, unit_id, health, max_health, armor, attack,
                      attack_range, speed, buffs):
        self._id = unit_id
        self._health = Health(health, max_health)
        self._armor = Armor(armor)
        self._attack = Attack(attack)
        self._attack_range = attack_range
        self._speed = speed
        self._buffs = {stat: [amount, turns] for stat, amount, turns in buffs}

    @property
    def buff_list(self):
        return [(stat, amount, turns) for stat, (amount, turns) in self._buffs.items()]

    @property
    def id(self):
        return self._id

    def __str__(self):
        return f"{self.get_type()} (ID={self._id})"

    def __repr__(self):
        return (f"<{self} at ({self._x},{self._y}) hp {self._health.value}/"
                f"{self._health.max_value}>")

    @property
    def log_source(self):
        return f"UNIT:{self.get_type()}"

    @property
    def logger(self):
        return self._logger

    def attach_logger(self, logger):
        self._logger = logger if logger is not None else NULL_LOGGER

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

    def move(self, x, y):
        old_x, old_y = self._x, self._y
        self.move_to(x, y)
        self._logger.info(self.log_source, f"{self} moved from ({old_x},{old_y}) to ({x},{y})")

    @abstractmethod
    def clone(self):
        ...
    
    @abstractmethod
    def unit_type(self):
        ...

    @abstractmethod
    def get_type(self):
        ...
        
    def take_damage(self, amount):
        was_alive = self.is_alive()
        before = self._health.value
        self._health.decrease(amount)
        dealt = before - self._health.value
        self._logger.info(self.log_source,
                          f"{self} took {dealt} damage, health "
                          f"{self._health.value}/{self._health.max_value}")
        if was_alive and not self.is_alive():
            self._logger.warning(self.log_source, f"{self} died at ({self._x},{self._y})")
        if dealt > 0:
            self.notify(UnitEvent(EventType.DAMAGED, self, dealt))
        if was_alive and not self.is_alive():
            self.notify(UnitEvent(EventType.DESTROYED, self, dealt))

    def restore_health(self):
        self._health.restore()
        self._logger.info(self.log_source,
                          f"{self} healed, health {self._health.value}/{self._health.max_value}")
    
    def is_alive(self):
        return not self._health.is_zero()
    
    def distance_to(self, other):
       dx = abs(self._x - other.x)
       dy = abs(self._y - other.y)
       return max(dx,dy)
    
    def attack_unit(self, other, defense_bonus = 0):
        if self.distance_to(other) > self._attack_range:
            raise ValueError(f"Target is out of range: distance {self.distance_to(other)}, range {self._attack_range}")
        self._logger.info(self.log_source, f"{self} attacks {other}")
        damage = max(0, self._attack.calculate_damage(other.armor) - defense_bonus)
        other.take_damage(damage)
        return damage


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
        if turns <= 0:
            raise ValueError("Turns must be positive.")
        if stat in self._buffs:
            self._buffs[stat][1] = turns
            return
        self._change_stat(stat, amount)
        self._buffs[stat] = [amount, turns]
        self._logger.info(self.log_source, f"{self} status: {stat} {amount:+d} for {turns} turns")

    def upgrade(self, stat, amount):
        if stat == "attack":
            self._attack.increase(amount)
        elif stat == "armor":
            self._armor.increase(amount)
        else:
            raise ValueError(f"Unknown stat: {stat}")

    @property
    def buffs(self):
        return {stat: turns for stat, (amount, turns) in self._buffs.items()}

    def tick(self):
        for stat in list(self._buffs):
            self._buffs[stat][1] -= 1
            if self._buffs[stat][1] <= 0:
                self._change_stat(stat, -self._buffs[stat][0])
                del self._buffs[stat]
                self._logger.info(self.log_source, f"{self} status: {stat} buff expired")


    def __add__(self, other):
        if not isinstance(other, Chest):
            return NotImplemented
        self._logger.info(self.log_source, f"{self} gathers resources from {other}")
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
