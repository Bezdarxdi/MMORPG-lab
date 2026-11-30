import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, auto


class EventType(Enum):
    CREATED = auto()
    DAMAGED = auto()
    DESTROYED = auto()


@dataclass(frozen=True)
class UnitEvent:
    """Событие юнита: тип, сам юнит, величина урона, время."""
    type: EventType
    unit: object
    damage: int = 0
    timestamp: float = field(default_factory=time.time)


class IObserver(ABC):
    @abstractmethod
    def on_unit_event(self, event):
        ...


class IObservable(ABC):
    @abstractmethod
    def subscribe(self, observer):
        ...

    @abstractmethod
    def unsubscribe(self, observer):
        ...

    @abstractmethod
    def notify(self, event):
        ...


class Observable(IObservable):
    """Готовая реализация списка подписчиков (юнит наследуется от неё)."""

    def __init__(self):
        self._observers = []

    @property
    def observers_count(self):
        return len(self._observers)

    def subscribe(self, observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event):
        # Обходим копию: подписчик может отписаться прямо во время уведомления.
        for observer in list(self._observers):
            observer.on_unit_event(event)
