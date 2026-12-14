from abc import ABC, abstractmethod


class InteractionStrategy(ABC):
    @abstractmethod
    def apply(self, unit):
        ...

    @abstractmethod
    def describe(self):
        """Короткое описание эффекта для журнала."""


class AttackBoostStrategy(InteractionStrategy):
    def __init__(self, amount, turns):
        self._amount = amount
        self._turns = turns

    def apply(self, unit):
        unit.apply_buff("attack", self._amount, self._turns)

    def describe(self):
        return f"attack +{self._amount} for {self._turns} turns"


class RangeBoostStrategy(InteractionStrategy):
    def __init__(self, amount, turns):
        self._amount = amount
        self._turns = turns

    def apply(self, unit):
        unit.apply_buff("attack_range", self._amount, self._turns)

    def describe(self):
        return f"attack range +{self._amount} for {self._turns} turns"


class SpeedBoostStrategy(InteractionStrategy):
    def __init__(self, amount, turns):
        self._amount = amount
        self._turns = turns

    def apply(self, unit):
        unit.apply_buff("speed", self._amount, self._turns)

    def describe(self):
        return f"speed +{self._amount} for {self._turns} turns"


class HealthRestoreStrategy(InteractionStrategy):
    def apply(self, unit):
        unit.restore_health()

    def describe(self):
        return "health restored"


class DamageStrategy(InteractionStrategy):
    def __init__(self, damage):
        self._damage = damage

    def apply(self, unit):
        unit.take_damage(self._damage)

    def describe(self):
        return f"trap deals {self._damage} damage"


class ResourceStrategy(InteractionStrategy):
    def __init__(self, base, amount):
        self._base = base
        self._amount = amount

    def apply(self, unit):
        self._base.add_resources(self._amount)

    def describe(self):
        return f"+{self._amount} gold"
