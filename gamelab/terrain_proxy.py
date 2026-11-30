import logging
from .terrain import Terrain

log = logging.getLogger("game.proxy")


class TerrainProxy(Terrain):
    def __init__(self, real_terrain):
        self._real = real_terrain
        self._cache = {}

    @property
    def real(self):
        return self._real

    def _cached(self, method, unit_type):
        key = (method, unit_type)
        name = type(self._real).__name__
        if key in self._cache:
            log.info("[Proxy] cache: %s.%s(%s) -> %s", name, method, unit_type.name, self._cache[key])
            return self._cache[key]
        result = getattr(self._real, method)(unit_type)
        self._cache[key] = result
        log.info("[Proxy] %s.%s(%s) -> %s", name, method, unit_type.name, result)
        return result

    def is_passable(self, unit_type):
        return self._cached("is_passable", unit_type)

    def get_speed_modifier(self, unit_type):
        # Сначала проверка: если юнит не может войти, модификаторы не применяются.
        if not self.is_passable(unit_type):
            return 0
        return self._cached("get_speed_modifier", unit_type)

    def get_defense_bonus(self, unit_type):
        if not self.is_passable(unit_type):
            return 0
        return self._cached("get_defense_bonus", unit_type)

    def symbol(self):
        return self._real.symbol()

    def color(self):
        return self._real.color()
