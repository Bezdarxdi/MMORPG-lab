import json
import zlib
from dataclasses import dataclass
from .save_data import UnitData, BaseData, MapData, NeutralObjectData, GameProgressData

FORMAT_VERSION = 1
TERRAIN_NAMES = ("plains", "forest", "swamp", "mountains")


def body_checksum(body):
    return f"{zlib.crc32(body.encode('utf-8')) & 0xFFFFFFFF:08x}"


@dataclass(frozen=True)
class GameMemento:
    units_data: tuple
    base_data: BaseData
    map_data: MapData
    neutral_objects_data: tuple
    game_progress_data: GameProgressData
    version: int = FORMAT_VERSION

    def get_units_data(self):
        return self.units_data

    def get_base_data(self):
        return self.base_data

    def get_map_data(self):
        return self.map_data

    def get_neutral_objects_data(self):
        return self.neutral_objects_data

    def get_game_progress_data(self):
        return self.game_progress_data

    def to_dict(self):
        return {
            "version": self.version,
            "units": [unit.to_dict() for unit in self.units_data],
            "base": self.base_data.to_dict(),
            "map": self.map_data.to_dict(),
            "neutral_objects": [obj.to_dict() for obj in self.neutral_objects_data],
            "progress": self.game_progress_data.to_dict(),
        }

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, indent=2)

    @property
    def checksum(self):
        return body_checksum(self.to_json())

    @staticmethod
    def from_dict(data):
        if not isinstance(data, dict):
            raise ValueError("тело сохранения должно быть JSON-объектом")
        version = data.get("version")
        if version != FORMAT_VERSION:
            raise ValueError(f"версия данных {version}, поддерживается {FORMAT_VERSION}")
        for key in ("units", "base", "map", "neutral_objects", "progress"):
            if key not in data:
                raise ValueError(f"нет раздела '{key}'")
        if not isinstance(data["units"], list) or not isinstance(data["neutral_objects"], list):
            raise ValueError("разделы units и neutral_objects должны быть списками")
        return GameMemento(
            units_data=tuple(UnitData.from_dict(item) for item in data["units"]),
            base_data=BaseData.from_dict(data["base"]),
            map_data=MapData.from_dict(data["map"], len(TERRAIN_NAMES)),
            neutral_objects_data=tuple(NeutralObjectData.from_dict(item)
                                       for item in data["neutral_objects"]),
            game_progress_data=GameProgressData.from_dict(data["progress"]),
            version=version,
        )

    @staticmethod
    def from_json(text):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError(f"тело сохранения не JSON: {error.msg}") from error
        return GameMemento.from_dict(data)
