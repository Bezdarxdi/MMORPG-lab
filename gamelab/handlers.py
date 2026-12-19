from abc import ABC, abstractmethod
from .errors import UnknownCommandError, CommandArgsError
from .commands import (
    CreateUnitCommand, MoveUnitCommand, AttackCommand, CollectResourceCommand,
    HealCommand, BuildBuildingCommand, ResearchCommand, DistributeResourcesCommand,
    ProduceUnitCommand, StatsCommand, MapCommand, EndTurnCommand, HelpCommand,
    SpawnEnemyCommand, SetLoggerCommand, SetFormatCommand, ChangeTerrainCommand,
    SaveCommand, LoadCommand,
)


def parse_int(text, usage):
    try:
        return int(text)
    except ValueError:
        raise CommandArgsError(f"'{text}' не число. Формат: {usage}")


def parse_coords(text, usage):
    parts = text.split(",")
    if len(parts) != 2:
        raise CommandArgsError(f"Координаты пишутся как x,y без пробелов. Формат: {usage}")
    return parse_int(parts[0], usage), parse_int(parts[1], usage)


class Handler(ABC):
    keyword = ""
    usage = ""

    def __init__(self, receiver):
        self._receiver = receiver
        self._next = None

    def set_next(self, handler):
        self._next = handler
        return handler

    def handle(self, line):
        words = line.lower().split()
        if words and words[0] == self.keyword:
            self._raw_words = line.split()
            return self.parse(words)
        if self._next is None:
            raise UnknownCommandError(f"Неизвестная команда '{line}'. Введите help.")
        return self._next.handle(line)

    def bad_args(self):
        return CommandArgsError(f"Неверные аргументы. Формат: {self.usage}")

    @abstractmethod
    def parse(self, words):
        ...


class CreateHandler(Handler):
    keyword = "create"
    usage = "create unit <тип> at <x>,<y>"

    def parse(self, words):
        if len(words) != 5 or words[1] != "unit" or words[3] != "at":
            raise self.bad_args()
        x, y = parse_coords(words[4], self.usage)
        return CreateUnitCommand(self._receiver, words[2], x, y)


class MoveHandler(Handler):
    keyword = "move"
    usage = "move unit <id> to <x>,<y>"

    def parse(self, words):
        if len(words) != 5 or words[1] != "unit" or words[3] != "to":
            raise self.bad_args()
        unit_id = parse_int(words[2], self.usage)
        x, y = parse_coords(words[4], self.usage)
        return MoveUnitCommand(self._receiver, unit_id, x, y)


class AttackHandler(Handler):
    keyword = "attack"
    usage = "attack unit <id> target <id>"

    def parse(self, words):
        if len(words) != 5 or words[1] != "unit" or words[3] != "target":
            raise self.bad_args()
        unit_id = parse_int(words[2], self.usage)
        target_id = parse_int(words[4], self.usage)
        return AttackCommand(self._receiver, unit_id, target_id)


class CollectHandler(Handler):
    keyword = "collect"
    usage = "collect unit <id> from <id сундука>"

    def parse(self, words):
        if len(words) != 5 or words[1] != "unit" or words[3] != "from":
            raise self.bad_args()
        unit_id = parse_int(words[2], self.usage)
        object_id = parse_int(words[4], self.usage)
        return CollectResourceCommand(self._receiver, unit_id, object_id)


class HealHandler(Handler):
    keyword = "heal"
    usage = "heal unit <id> from <id источника>"

    def parse(self, words):
        if len(words) != 5 or words[1] != "unit" or words[3] != "from":
            raise self.bad_args()
        unit_id = parse_int(words[2], self.usage)
        object_id = parse_int(words[4], self.usage)
        return HealCommand(self._receiver, unit_id, object_id)


class BuildHandler(Handler):
    keyword = "build"
    usage = "build <barracks|mine> at <x>,<y>"

    def parse(self, words):
        if len(words) != 4 or words[2] != "at":
            raise self.bad_args()
        x, y = parse_coords(words[3], self.usage)
        return BuildBuildingCommand(self._receiver, words[1], x, y)


class ResearchHandler(Handler):
    keyword = "research"
    usage = "research <attack_upgrade|armor_upgrade>"

    def parse(self, words):
        if len(words) != 2:
            raise self.bad_args()
        return ResearchCommand(self._receiver, words[1])


class DistributeHandler(Handler):
    keyword = "distribute"
    usage = "distribute <сумма> to <id здания>"

    def parse(self, words):
        if len(words) != 4 or words[2] != "to":
            raise self.bad_args()
        amount = parse_int(words[1], self.usage)
        building_id = parse_int(words[3], self.usage)
        return DistributeResourcesCommand(self._receiver, amount, building_id)


class ProduceHandler(Handler):
    keyword = "produce"
    usage = "produce <тип> in <id казармы>"

    def parse(self, words):
        if len(words) != 4 or words[2] != "in":
            raise self.bad_args()
        building_id = parse_int(words[3], self.usage)
        return ProduceUnitCommand(self._receiver, words[1], building_id)


class StatsHandler(Handler):
    keyword = "stats"
    usage = "stats [units|buildings|resources|research|objects|log]"
    sections = ("units", "buildings", "resources", "research", "objects", "log")

    def parse(self, words):
        if len(words) == 1:
            return StatsCommand(self._receiver, "all")
        if len(words) == 2 and words[1] in self.sections:
            return StatsCommand(self._receiver, words[1])
        raise self.bad_args()


class MapHandler(Handler):
    keyword = "map"
    usage = "map"

    def parse(self, words):
        if len(words) != 1:
            raise self.bad_args()
        return MapCommand(self._receiver)


class TurnHandler(Handler):
    keyword = "turn"
    usage = "turn"

    def parse(self, words):
        if len(words) != 1:
            raise self.bad_args()
        return EndTurnCommand(self._receiver)


class SpawnHandler(Handler):
    keyword = "spawn"
    usage = "spawn enemy <тип> at <x>,<y>"

    def parse(self, words):
        if len(words) != 5 or words[1] != "enemy" or words[3] != "at":
            raise self.bad_args()
        x, y = parse_coords(words[4], self.usage)
        return SpawnEnemyCommand(self._receiver, words[2], x, y)


class SetLoggerHandler(Handler):
    keyword = "set_logger"
    usage = "set_logger <console|file <имя файла>|null>"

    def parse(self, words):
        if len(words) == 2 and words[1] in ("console", "null"):
            return SetLoggerCommand(self._receiver, words[1])
        if len(words) == 3 and words[1] == "file":
            return SetLoggerCommand(self._receiver, "file", self._raw_words[2])
        raise self.bad_args()


class SetFormatHandler(Handler):
    keyword = "set_format"
    usage = "set_format <text|json|csv>"

    def parse(self, words):
        if len(words) != 2:
            raise self.bad_args()
        return SetFormatCommand(self._receiver, words[1])


class TerrainHandler(Handler):
    keyword = "terrain"
    usage = "terrain <plains|forest|swamp|mountains> at <x>,<y>"

    def parse(self, words):
        if len(words) != 4 or words[2] != "at":
            raise self.bad_args()
        x, y = parse_coords(words[3], self.usage)
        return ChangeTerrainCommand(self._receiver, words[1], x, y)


class HelpHandler(Handler):
    keyword = "help"
    usage = "help"

    def parse(self, words):
        return HelpCommand(self._receiver)


class SaveHandler(Handler):
    keyword = "save"
    usage = "save <имя файла>"

    def parse(self, words):
        if len(words) != 2:
            raise self.bad_args()
        return SaveCommand(self._receiver, self._raw_words[1])


class LoadHandler(Handler):
    keyword = "load"
    usage = "load <имя файла>"

    def parse(self, words):
        if len(words) != 2:
            raise self.bad_args()
        return LoadCommand(self._receiver, self._raw_words[1])


HANDLER_CLASSES = [
    CreateHandler, MoveHandler, AttackHandler, CollectHandler, HealHandler,
    BuildHandler, ResearchHandler, DistributeHandler, ProduceHandler,
    StatsHandler, MapHandler, TurnHandler, SpawnHandler, TerrainHandler,
    SetLoggerHandler, SetFormatHandler, SaveHandler, LoadHandler, HelpHandler,
]


def build_chain(receiver):
    handlers = [cls(receiver) for cls in HANDLER_CLASSES]
    for current, following in zip(handlers, handlers[1:]):
        current.set_next(following)
    return handlers[0]
