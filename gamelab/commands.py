from abc import ABC, abstractmethod


class Command(ABC):
    changes_map = False
    logged = True

    def __init__(self, receiver):
        self._receiver = receiver

    @abstractmethod
    def execute(self):
        ...


class CreateUnitCommand(Command):
    changes_map = True

    def __init__(self, receiver, kind, x, y):
        super().__init__(receiver)
        self._kind = kind
        self._x = x
        self._y = y

    def execute(self):
        return self._receiver.create_unit(self._kind, self._x, self._y)


class MoveUnitCommand(Command):
    changes_map = True

    def __init__(self, receiver, unit_id, x, y):
        super().__init__(receiver)
        self._unit_id = unit_id
        self._x = x
        self._y = y

    def execute(self):
        return self._receiver.move_unit(self._unit_id, self._x, self._y)


class AttackCommand(Command):
    changes_map = True

    def __init__(self, receiver, unit_id, target_id):
        super().__init__(receiver)
        self._unit_id = unit_id
        self._target_id = target_id

    def execute(self):
        return self._receiver.attack(self._unit_id, self._target_id)


class CollectResourceCommand(Command):
    changes_map = True

    def __init__(self, receiver, unit_id, object_id):
        super().__init__(receiver)
        self._unit_id = unit_id
        self._object_id = object_id

    def execute(self):
        return self._receiver.collect_resource(self._unit_id, self._object_id)


class HealCommand(Command):
    changes_map = True

    def __init__(self, receiver, unit_id, object_id):
        super().__init__(receiver)
        self._unit_id = unit_id
        self._object_id = object_id

    def execute(self):
        return self._receiver.heal(self._unit_id, self._object_id)


class BuildBuildingCommand(Command):
    changes_map = True

    def __init__(self, receiver, kind, x, y):
        super().__init__(receiver)
        self._kind = kind
        self._x = x
        self._y = y

    def execute(self):
        return self._receiver.build_building(self._kind, self._x, self._y)


class ResearchCommand(Command):
    def __init__(self, receiver, name):
        super().__init__(receiver)
        self._name = name

    def execute(self):
        return self._receiver.research(self._name)


class DistributeResourcesCommand(Command):
    def __init__(self, receiver, amount, building_id):
        super().__init__(receiver)
        self._amount = amount
        self._building_id = building_id

    def execute(self):
        return self._receiver.distribute_resources(self._amount, self._building_id)


class ProduceUnitCommand(Command):
    changes_map = True

    def __init__(self, receiver, kind, building_id):
        super().__init__(receiver)
        self._kind = kind
        self._building_id = building_id

    def execute(self):
        return self._receiver.produce_unit(self._kind, self._building_id)


class StatsCommand(Command):
    def __init__(self, receiver, section="all"):
        super().__init__(receiver)
        self._section = section

    def execute(self):
        return self._receiver.get_stats(self._section)


class MapCommand(Command):
    def execute(self):
        return self._receiver.show_map()


class EndTurnCommand(Command):
    changes_map = True

    def execute(self):
        return self._receiver.end_turn()


class SpawnEnemyCommand(Command):
    changes_map = True

    def __init__(self, receiver, kind, x, y):
        super().__init__(receiver)
        self._kind = kind
        self._x = x
        self._y = y

    def execute(self):
        return self._receiver.spawn_enemy(self._kind, self._x, self._y)


class HelpCommand(Command):
    def execute(self):
        return self._receiver.help_text()


class SetLoggerCommand(Command):
    logged = False

    def __init__(self, receiver, kind, path=None):
        super().__init__(receiver)
        self._kind = kind
        self._path = path

    def execute(self):
        return self._receiver.set_logger(self._kind, self._path)


class SetFormatCommand(Command):
    logged = False

    def __init__(self, receiver, kind):
        super().__init__(receiver)
        self._kind = kind

    def execute(self):
        return self._receiver.set_format(self._kind)


class ChangeTerrainCommand(Command):
    changes_map = True

    def __init__(self, receiver, kind, x, y):
        super().__init__(receiver)
        self._kind = kind
        self._x = x
        self._y = y

    def execute(self):
        return self._receiver.change_terrain(self._kind, self._x, self._y)


class SaveCommand(Command):
    def __init__(self, receiver, filename):
        super().__init__(receiver)
        self._filename = filename

    def execute(self):
        return self._receiver.save_game(self._filename)


class LoadCommand(Command):
    changes_map = True

    def __init__(self, receiver, filename):
        super().__init__(receiver)
        self._filename = filename

    def execute(self):
        return self._receiver.load_game(self._filename)
