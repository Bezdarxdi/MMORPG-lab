from ..game_mediator import GameMediator, TERRAIN_KINDS
from ..factories import get_factory, UNIT_KINDS
from ..unit import Unit
from ..neutral_objects import NeutralObject, Chest, Trap, Altar, EnergySource
from ..building import Building, BUILDING_COSTS
from ..base import UPGRADES
from .game_memento import GameMemento, TERRAIN_NAMES
from .save_data import (
    UnitData, BuildingData, BaseData, MapData, NeutralObjectData, GameProgressData,
)
from .errors import SaveFileError

_KIND_BY_TYPE = {get_factory(kind).unit_type_of(kind): kind for kind in UNIT_KINDS}
_OBJECT_TYPES = {"Chest": Chest, "Trap": Trap, "Altar": Altar, "EnergySource": EnergySource}


class GameEngine:
    def __init__(self, mediator):
        self._mediator = mediator

    @property
    def mediator(self):
        return self._mediator


    def create_memento(self):
        mediator = self._mediator
        field = mediator.field
        base = mediator.base
        units = tuple(self._unit_data(unit, mediator.is_own(unit)) for unit in field)
        objects = tuple(
            NeutralObjectData(id=obj.id, type=obj.name, x=x, y=y, is_used=obj.is_consumed,
                              charges=obj.charges, params=tuple(sorted(obj.save_params().items())))
            for x, y, obj in field.iter_neutral_objects()
        )
        terrain = tuple(
            tuple(TERRAIN_NAMES.index(field.get_terrain(x, y).name) for x in range(field.width))
            for y in range(field.height)
        )
        buildings = tuple(
            BuildingData(id=b.id, type=b.kind, x=b.x, y=b.y, level=1, build_progress=100,
                         reserve=base.reserve_of(b.id))
            for b in base.buildings
        )
        base_data = BaseData(
            x=base.x, y=base.y, health=base.health.value, max_health=base.health.max_value,
            defense_level=base.defense_level, max_units=base.max_units,
            current_units=base.unit_count, gold=base.resources, buildings=buildings,
            destroyed_history=tuple(tuple(item) for item in base.destroyed_history),
        )
        progress = GameProgressData(
            turn_number=mediator.turn, researched=tuple(base.researched),
            current_research="none", research_progress=100,
            production_queue=(), active_missions=(),
            next_unit_id=Unit.next_id(), next_object_id=NeutralObject.next_id(),
            next_building_id=Building.next_id(),
        )
        return GameMemento(
            units_data=units, base_data=base_data,
            map_data=MapData(field.width, field.height, field.max_units, terrain),
            neutral_objects_data=objects, game_progress_data=progress,
        )

    @staticmethod
    def _unit_data(unit, own):
        return UnitData(
            id=unit.id, type=_KIND_BY_TYPE[unit.unit_type()],
            owner="player" if own else "enemy", x=unit.x, y=unit.y,
            health=unit.health.value, max_health=unit.health.max_value,
            armor=unit.armor.value, attack=unit.attack.value,
            attack_range=unit.attack_range, speed=unit.speed,
            buffs=tuple(unit.buff_list), current_order="idle",
            action_points=unit.speed, state="buffed" if unit.buff_list else "active",
        )


    def restore(self, memento):
        counters = (Unit.next_id(), NeutralObject.next_id(), Building.next_id())
        try:
            new_mediator = self._build(memento)
        except (ValueError, OverflowError, IndexError, KeyError) as error:
            Unit.set_next_id(counters[0])
            NeutralObject.set_next_id(counters[1])
            Building.set_next_id(counters[2])
            raise SaveFileError(f"сохранение не подходит к игре: {error}") from None
        progress = memento.game_progress_data
        Unit.set_next_id(progress.next_unit_id)
        NeutralObject.set_next_id(progress.next_object_id)
        Building.set_next_id(progress.next_building_id)
        self._mediator = new_mediator

    def _build(self, memento):
        map_data = memento.map_data
        base_data = memento.base_data
        progress = memento.game_progress_data
        mediator = GameMediator(map_data.width, map_data.height, map_data.max_units,
                                logger=self._mediator.logger)
        for y, row in enumerate(map_data.terrain_types):
            for x, code in enumerate(row):
                mediator.field.set_terrain(x, y, TERRAIN_KINDS[TERRAIN_NAMES[code]]())

        base = mediator.create_base(base_data.x, base_data.y, health=base_data.max_health,
                                    max_units=base_data.max_units,
                                    defense_level=base_data.defense_level,
                                    resources=base_data.gold)
        buildings, reserves = [], {}
        for data in base_data.buildings:
            if data.type not in BUILDING_COSTS:
                raise ValueError(f"неизвестное здание: {data.type}")
            mediator.field.get_terrain(data.x, data.y)
            building = Building(data.type, data.x, data.y)
            building.restore_id(data.id)
            buildings.append(building)
            reserves[data.id] = data.reserve
        for name in progress.researched:
            if name not in UPGRADES:
                raise ValueError(f"неизвестное исследование: {name}")
        base.restore_state(base_data.health, buildings, reserves, progress.researched,
                           base_data.destroyed_history)

        ids = set()
        for data in memento.units_data:
            if data.id in ids:
                raise ValueError(f"два юнита с id {data.id}")
            ids.add(data.id)
            if (data.x, data.y) == (base.x, base.y) or base.building_at(data.x, data.y):
                raise ValueError(f"юнит {data.id} стоит на базе или здании")
            unit = get_factory(data.type).create_unit(data.type, data.x, data.y)
            unit.restore_state(data.id, data.health, data.max_health, data.armor, data.attack,
                               data.attack_range, data.speed, data.buffs)
            mediator.field.add_unit(unit, data.x, data.y)
            if data.owner == "player":
                base.adopt_unit(unit)
        if base.unit_count > base.max_units:
            raise ValueError("юнитов базы больше лимита")

        for data in memento.neutral_objects_data:
            obj = self._make_object(data, base)
            obj.restore_state(data.id, data.is_used)
            mediator.place_neutral_object(obj, data.x, data.y)
        mediator.turn = progress.turn_number
        return mediator

    @staticmethod
    def _make_object(data, base):
        params = dict(data.params)
        if data.type == "Chest":
            return Chest(base, params["gold"])
        if data.type == "Trap":
            return Trap(params["damage"])
        if data.type == "Altar":
            return Altar(params["turns"])
        if data.type == "EnergySource":
            return EnergySource()
        raise ValueError(f"неизвестный нейтральный объект: {data.type}")
