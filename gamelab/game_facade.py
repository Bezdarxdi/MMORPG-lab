from .errors import GameError
from .handlers import build_chain, HANDLER_CLASSES
from .game_mediator import GameMediator
from .terrain import Plains
from .unit import Unit
from .neutral_objects import NeutralObject
from .building import Building, BUILDING_COSTS, MINE_INCOME
from .base import UPGRADES
from .factories import UNIT_KINDS
from .game_logging import LoggingProxy, FileLogger, TextFormatter
from .save_system import GameEngine, GameSaver, GameLoader, SaveFileError

USER = "USER"
SAVE = "SAVE"
LOAD = "LOAD"
GAME_ERRORS = (GameError, ValueError, OverflowError, IndexError)


class GameFacade:
    def __init__(self, mediator, show_map_after=False, logger=None):
        self._engine = GameEngine(mediator)
        self._chain = build_chain(self)
        self._show_map_after = show_map_after
        self._logger = logger if logger is not None else mediator.logger

    @property
    def _mediator(self):
        return self._engine.mediator

    @property
    def mediator(self):
        return self._engine.mediator

    @property
    def engine(self):
        return self._engine

    @property
    def logger(self):
        return self._logger


    def process_input(self, line):
        line = line.strip()
        if not line:
            return ""
        try:
            command = self._chain.handle(line)
        except GAME_ERRORS as error:
            self._logger.info(USER, line)
            self._logger.warning(USER, f"command rejected: {error}")
            return f"Ошибка: {error}"
        if command.logged:
            self._logger.info(USER, line)
        try:
            result = command.execute()
        except GAME_ERRORS as error:
            if command.logged:
                self._logger.warning(USER, f"command failed: {error}")
            return f"Ошибка: {error}"
        if self._show_map_after and command.changes_map:
            result = self.show_map() + "\n" + result
        return result


    def _proxy(self):
        if not isinstance(self._logger, LoggingProxy):
            raise GameError("Журнал этой игры нельзя переключать: нет LoggingProxy.")
        return self._logger

    def set_logger(self, kind, path=None):
        proxy = self._proxy()
        proxy.set_logger_from_string(kind, path)
        return f"Журнал: {proxy.current_logger}, формат {proxy.formatter}."

    def set_format(self, kind):
        proxy = self._proxy()
        proxy.set_formatter_from_string(kind)
        return f"Журнал: {proxy.current_logger}, формат {proxy.formatter}."

    def save_game(self, filename):
        try:
            memento = GameSaver().save(self._engine, filename)
        except SaveFileError as error:
            self._logger.error(SAVE, f"save to {filename} failed: {error}")
            raise
        self._logger.info(SAVE, f"game saved to {filename}: {len(memento.units_data)} units, "
                                f"turn {memento.game_progress_data.turn_number}, "
                                f"crc32 {memento.checksum}")
        return f"Игра сохранена в {filename}."

    def load_game(self, filename):
        try:
            memento = GameLoader().load(filename)
            self._engine.restore(memento)
        except SaveFileError as error:
            self._logger.error(LOAD, f"load from {filename} cancelled: {error}")
            raise SaveFileError(f"Загрузка отменена: {error}") from None
        self._logger.info(LOAD, f"game loaded from {filename}: {len(memento.units_data)} units, "
                                f"turn {memento.game_progress_data.turn_number}")
        return f"Игра загружена из {filename}, ход {self._mediator.turn}."

    def change_terrain(self, kind, x, y):
        self._mediator.change_terrain(kind, x, y)
        return f"Ландшафт в ({x},{y}) теперь {kind}."


    def create_unit(self, kind, x, y):
        unit = self._mediator.create_unit(kind, x, y)
        return f"Создан {unit.get_type()} id={unit.id} в ({unit.x},{unit.y})."

    def move_unit(self, unit_id, x, y):
        unit = self._mediator.player_move(unit_id, x, y)
        return f"Юнит {unit_id} теперь в ({unit.x},{unit.y})."

    def attack(self, unit_id, target_id):
        damage, target = self._mediator.player_attack(unit_id, target_id)
        text = f"Юнит {unit_id} нанёс {damage} урона юниту {target_id}."
        if target.is_alive():
            text += f" У цели осталось {target.health.value} здоровья."
        else:
            text += " Цель уничтожена."
        return text

    def collect_resource(self, unit_id, object_id):
        gold = self._mediator.collect(unit_id, object_id)
        return f"Юнит {unit_id} собрал {gold} золота. У базы {self._mediator.base.resources}."

    def heal(self, unit_id, object_id):
        unit = self._mediator.heal(unit_id, object_id)
        return f"Юнит {unit_id} вылечен: {unit.health.value}/{unit.health.max_value}."


    def build_building(self, kind, x, y):
        building = self._mediator.build(kind, x, y)
        return f"Построено {building.kind} id={building.id} в ({x},{y})."

    def research(self, name):
        self._mediator.research(name)
        return f"Исследовано {name}."

    def distribute_resources(self, amount, building_id):
        self._mediator.distribute(building_id, amount)
        base = self._mediator.base
        return (f"Зданию {building_id} выделено {amount}. "
                f"Запас здания {base.reserve_of(building_id)}, свободно {base.resources}.")

    def produce_unit(self, kind, building_id):
        unit = self._mediator.produce(kind, building_id)
        return f"Казарма {building_id} произвела {unit.get_type()} id={unit.id} в ({unit.x},{unit.y})."

    def spawn_enemy(self, kind, x, y):
        unit = self._mediator.spawn_enemy(kind, x, y)
        return f"Появился враг {unit.get_type()} id={unit.id} в ({unit.x},{unit.y})."

    def end_turn(self):
        income = self._mediator.next_turn()
        return f"Ход {self._mediator.turn} завершён. Доход от шахт: {income}."


    def get_stats(self, section="all"):
        parts = {
            "units": self._units_text,
            "buildings": self._buildings_text,
            "resources": self._resources_text,
            "research": self._research_text,
            "objects": self._objects_text,
            "log": self._log_text,
        }
        if section == "all":
            return "\n".join(make() for make in parts.values())
        return parts[section]()

    def show_map(self):
        field = self._mediator.field
        size = (f"Поле {field.width}x{field.height} "
                f"(x от 0 до {field.width - 1}, y от 0 до {field.height - 1})")
        return size + "\n" + self._mediator.render() + "\n" + self._mediator.legend()

    def help_text(self):
        lines = ["Команды:"]
        for handler_class in HANDLER_CLASSES:
            lines.append("  " + handler_class.usage)
        lines.append("  exit")
        lines.append(f"Типы юнитов: {', '.join(UNIT_KINDS)}")
        lines.append(f"Здания: barracks ({BUILDING_COSTS['barracks']}) производит юнитов, "
                     f"mine ({BUILDING_COSTS['mine']}) даёт {MINE_INCOME} золота за ход")
        lines.append("Исследования: " + ", ".join(
            f"{name} (+{amount} {stat}, цена {cost})" for name, (stat, amount, cost) in UPGRADES.items()))
        lines.append("id юнитов, зданий и объектов смотрите в stats. Координаты: x,y без пробелов.")
        return "\n".join(lines)

    def _units_text(self):
        lines = ["Юниты:"]
        for unit in self._mediator.field:
            owner = "ваш" if self._mediator.is_own(unit) else "враг"
            buffs = ", ".join(f"{s}:{t}х" for s, t in unit.buffs.items()) or "-"
            lines.append(f"  id={unit.id} {unit.get_type()} ({owner}) в ({unit.x},{unit.y}) "
                         f"hp {unit.health.value}/{unit.health.max_value} "
                         f"броня {unit.armor.value} атака {unit.attack.value} "
                         f"дальность {unit.attack_range} скорость {unit.speed} баффы {buffs}")
        if len(lines) == 1:
            lines.append("  нет")
        return "\n".join(lines)

    def _buildings_text(self):
        base = self._mediator.base
        lines = [f"Здания (база в ({base.x},{base.y}), hp {base.health.value}):"]
        for building in base.buildings:
            lines.append(f"  id={building.id} {building.kind} в ({building.x},{building.y}) "
                         f"запас {base.reserve_of(building.id)}")
        if len(lines) == 1:
            lines.append("  нет")
        return "\n".join(lines)

    def _resources_text(self):
        base = self._mediator.base
        return (f"Ресурсы: свободно {base.resources}, всего с запасами зданий "
                f"{base.total_resources}. Юнитов {base.unit_count}/{base.max_units}. "
                f"Ход {self._mediator.turn}.")

    def _research_text(self):
        done = self._mediator.base.researched
        return "Исследования: " + (", ".join(done) if done else "нет")

    def _log_text(self):
        return f"Журнал: {self._logger}"

    def _objects_text(self):
        lines = ["Объекты:"]
        for x, y, obj in self._mediator.field.iter_neutral_objects():
            lines.append(f"  id={obj.id} {obj} в ({x},{y})")
        if len(lines) == 1:
            lines.append("  нет")
        return "\n".join(lines)


def reset_ids():
    Unit.reset_ids()
    NeutralObject.reset_ids()
    Building.reset_ids()


def create_game(seed=None, logger=None):
    reset_ids()
    mediator = GameMediator(width=20, height=10, max_units=30, seed=seed, logger=logger)
    mediator.generate_terrain()
    mediator.create_base(1, 1)
    for kind, x, y in [("spearman", 12, 4), ("swordsman", 15, 7)]:
        mediator.field.set_terrain(x, y, Plains())
        mediator.spawn_enemy(kind, x, y)
    mediator.scatter_neutral_objects()
    return GameFacade(mediator, show_map_after=True)


def default_game_logger(path="game.log"):
    return LoggingProxy(FileLogger(path, mode="w"), TextFormatter())
