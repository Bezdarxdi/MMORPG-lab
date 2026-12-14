from .terrain import Terrain
from .game_logging import NULL_LOGGER


class TerrainProxy(Terrain):
    """Заместитель ландшафта клетки (ЛР2).

    Предметная роль прежняя: кэширует ответы реального ландшафта и проверяет
    условие «на непроходимой клетке бонуса защиты нет». В ЛР4 добавлена смена
    типа ландшафта (change_type) с записью в журнал. Журнал ведёт LoggingProxy:
    этот прокси только вызывает logger.info один раз на одно изменение.
    """

    def __init__(self, real_terrain, logger=None, position=None):
        if isinstance(real_terrain, TerrainProxy):
            real_terrain = real_terrain.real
        self._real = real_terrain
        self._cache = {}
        self._logger = logger if logger is not None else NULL_LOGGER
        self._position = position
        self.cache_hits = 0

    @property
    def real(self):
        return self._real

    @property
    def name(self):
        return self._real.name

    def _cached(self, method, unit_type):
        key = (method, unit_type)
        if key in self._cache:
            self.cache_hits += 1
            return self._cache[key]
        result = getattr(self._real, method)(unit_type)
        self._cache[key] = result
        return result

    def is_passable(self, unit_type):
        return self._cached("is_passable", unit_type)

    def get_speed_modifier(self, unit_type):
        return self._cached("get_speed_modifier", unit_type)

    def get_defense_bonus(self, unit_type):
        if not self.is_passable(unit_type):
            return 0
        return self._cached("get_defense_bonus", unit_type)

    def can_build(self):
        return self._real.can_build()

    def change_type(self, new_terrain):
        """Заменить реальный ландшафт клетки. Кэш сбрасывается."""
        if isinstance(new_terrain, TerrainProxy):
            new_terrain = new_terrain.real
        old = self._real
        self._real = new_terrain
        self._cache.clear()
        where = f" at ({self._position[0]},{self._position[1]})" if self._position else ""
        self._logger.info("ENV", f"terrain changed{where} from {old.name} to {new_terrain.name}")
        return old

    def symbol(self):
        return self._real.symbol()

    def color(self):
        return self._real.color()
