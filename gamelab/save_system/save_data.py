from dataclasses import dataclass


def _get(data, key, kind):
    if not isinstance(data, dict):
        raise ValueError(f"ожидался объект, а не {type(data).__name__}")
    if key not in data:
        raise ValueError(f"нет поля '{key}'")
    value = data[key]
    if kind is int and isinstance(value, bool):
        raise ValueError(f"поле '{key}' должно быть числом")
    if not isinstance(value, kind):
        raise ValueError(f"поле '{key}' имеет неверный тип {type(value).__name__}")
    return value


def _non_negative(key, value):
    if value < 0:
        raise ValueError(f"поле '{key}' не может быть отрицательным")
    return value


@dataclass(frozen=True)
class UnitData:
    id: int
    type: str
    owner: str
    x: int
    y: int
    health: int
    max_health: int
    armor: int
    attack: int
    attack_range: int
    speed: int
    buffs: tuple
    current_order: str
    action_points: int
    state: str

    def to_dict(self):
        return {
            "id": self.id, "type": self.type, "owner": self.owner,
            "x": self.x, "y": self.y,
            "health": self.health, "max_health": self.max_health,
            "armor": self.armor, "attack": self.attack,
            "attack_range": self.attack_range, "speed": self.speed,
            "buffs": [list(buff) for buff in self.buffs],
            "current_order": self.current_order,
            "action_points": self.action_points, "state": self.state,
        }

    @staticmethod
    def from_dict(data):
        owner = _get(data, "owner", str)
        if owner not in ("player", "enemy"):
            raise ValueError(f"неизвестный владелец юнита: {owner}")
        health = _non_negative("health", _get(data, "health", int))
        max_health = _get(data, "max_health", int)
        if health == 0 or health > max_health:
            raise ValueError("здоровье юнита должно быть от 1 до max_health")
        buffs = []
        for buff in _get(data, "buffs", list):
            if (not isinstance(buff, list) or len(buff) != 3 or not isinstance(buff[0], str)
                    or not isinstance(buff[1], int) or not isinstance(buff[2], int)):
                raise ValueError("бафф должен быть [характеристика, прибавка, ходы]")
            buffs.append(tuple(buff))
        return UnitData(
            id=_get(data, "id", int), type=_get(data, "type", str), owner=owner,
            x=_get(data, "x", int), y=_get(data, "y", int),
            health=health, max_health=max_health,
            armor=_non_negative("armor", _get(data, "armor", int)),
            attack=_non_negative("attack", _get(data, "attack", int)),
            attack_range=_non_negative("attack_range", _get(data, "attack_range", int)),
            speed=_non_negative("speed", _get(data, "speed", int)),
            buffs=tuple(buffs),
            current_order=_get(data, "current_order", str),
            action_points=_get(data, "action_points", int),
            state=_get(data, "state", str),
        )


@dataclass(frozen=True)
class BuildingData:
    id: int
    type: str
    x: int
    y: int
    level: int
    build_progress: int
    reserve: int

    def to_dict(self):
        return {"id": self.id, "type": self.type, "x": self.x, "y": self.y,
                "level": self.level, "build_progress": self.build_progress,
                "reserve": self.reserve}

    @staticmethod
    def from_dict(data):
        return BuildingData(
            id=_get(data, "id", int), type=_get(data, "type", str),
            x=_get(data, "x", int), y=_get(data, "y", int),
            level=_get(data, "level", int), build_progress=_get(data, "build_progress", int),
            reserve=_non_negative("reserve", _get(data, "reserve", int)),
        )


@dataclass(frozen=True)
class BaseData:
    x: int
    y: int
    health: int
    max_health: int
    defense_level: int
    max_units: int
    current_units: int
    gold: int
    buildings: tuple
    destroyed_history: tuple

    def to_dict(self):
        return {
            "x": self.x, "y": self.y,
            "health": self.health, "max_health": self.max_health,
            "defense_level": self.defense_level,
            "max_units": self.max_units, "current_units": self.current_units,
            "resources": {"gold": self.gold},
            "buildings": [building.to_dict() for building in self.buildings],
            "destroyed_history": [list(item) for item in self.destroyed_history],
        }

    @staticmethod
    def from_dict(data):
        resources = _get(data, "resources", dict)
        health = _non_negative("health", _get(data, "health", int))
        max_health = _get(data, "max_health", int)
        if health > max_health or max_health <= 0:
            raise ValueError("здоровье базы больше максимума")
        history = []
        for item in _get(data, "destroyed_history", list):
            if not isinstance(item, list) or len(item) != 4:
                raise ValueError("запись истории должна быть [тип, x, y, время]")
            history.append(tuple(item))
        return BaseData(
            x=_get(data, "x", int), y=_get(data, "y", int),
            health=health, max_health=max_health,
            defense_level=_non_negative("defense_level", _get(data, "defense_level", int)),
            max_units=_get(data, "max_units", int),
            current_units=_non_negative("current_units", _get(data, "current_units", int)),
            gold=_non_negative("gold", _get(resources, "gold", int)),
            buildings=tuple(BuildingData.from_dict(item) for item in _get(data, "buildings", list)),
            destroyed_history=tuple(history),
        )


@dataclass(frozen=True)
class MapData:
    width: int
    height: int
    max_units: int
    terrain_types: tuple

    def to_dict(self):
        return {"width": self.width, "height": self.height, "max_units": self.max_units,
                "terrain_types": [list(row) for row in self.terrain_types]}

    @staticmethod
    def from_dict(data, terrain_count):
        width = _get(data, "width", int)
        height = _get(data, "height", int)
        if width <= 0 or height <= 0:
            raise ValueError("размер карты должен быть положительным")
        rows = _get(data, "terrain_types", list)
        if len(rows) != height or any(not isinstance(row, list) or len(row) != width for row in rows):
            raise ValueError("размер матрицы ландшафта не совпадает с размером карты")
        for row in rows:
            for code in row:
                if not isinstance(code, int) or isinstance(code, bool) or not 0 <= code < terrain_count:
                    raise ValueError(f"неизвестный код ландшафта: {code}")
        return MapData(width=width, height=height, max_units=_get(data, "max_units", int),
                       terrain_types=tuple(tuple(row) for row in rows))


@dataclass(frozen=True)
class NeutralObjectData:
    id: int
    type: str
    x: int
    y: int
    is_used: bool
    charges: int
    params: tuple

    def to_dict(self):
        return {"id": self.id, "type": self.type, "x": self.x, "y": self.y,
                "is_used": self.is_used, "charges": self.charges,
                "params": dict(self.params)}

    @staticmethod
    def from_dict(data):
        params = _get(data, "params", dict)
        for key, value in params.items():
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"параметр объекта '{key}' должен быть числом")
        return NeutralObjectData(
            id=_get(data, "id", int), type=_get(data, "type", str),
            x=_get(data, "x", int), y=_get(data, "y", int),
            is_used=_get(data, "is_used", bool), charges=_get(data, "charges", int),
            params=tuple(sorted(params.items())),
        )


@dataclass(frozen=True)
class GameProgressData:
    turn_number: int
    researched: tuple
    current_research: str
    research_progress: int
    production_queue: tuple
    active_missions: tuple
    next_unit_id: int
    next_object_id: int
    next_building_id: int

    def to_dict(self):
        return {
            "turn_number": self.turn_number,
            "researched": list(self.researched),
            "current_research": self.current_research,
            "research_progress": self.research_progress,
            "production_queue": list(self.production_queue),
            "active_missions": list(self.active_missions),
            "next_ids": {"unit": self.next_unit_id, "object": self.next_object_id,
                         "building": self.next_building_id},
        }

    @staticmethod
    def from_dict(data):
        next_ids = _get(data, "next_ids", dict)
        researched = _get(data, "researched", list)
        if not all(isinstance(name, str) for name in researched):
            raise ValueError("список исследований должен состоять из строк")
        return GameProgressData(
            turn_number=_non_negative("turn_number", _get(data, "turn_number", int)),
            researched=tuple(researched),
            current_research=_get(data, "current_research", str),
            research_progress=_get(data, "research_progress", int),
            production_queue=tuple(_get(data, "production_queue", list)),
            active_missions=tuple(_get(data, "active_missions", list)),
            next_unit_id=_get(next_ids, "unit", int),
            next_object_id=_get(next_ids, "object", int),
            next_building_id=_get(next_ids, "building", int),
        )
