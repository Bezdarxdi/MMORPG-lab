import copy
import dataclasses
import io
import json
import os
import tempfile
import unittest
import unittest.mock
from .game_facade import GameFacade, reset_ids
from .game_mediator import GameMediator
from .game_field import GameField
from .neutral_objects import Chest, Trap, Altar, EnergySource
from .terrain import Swamp
from .factories import InfantryFactory
from .game_logging import (
    LogEvent, TextFormatter, JsonFormatter, CsvFormatter, create_formatter,
    ConsoleLogger, FileLogger, NullLogger, LoggingProxy, ILogger, BaseLogger,
    LogConfigError, LogWriteError, parse_log_line, read_log_file,
)
from .object_ref import parse_ref


class ListLogger(BaseLogger):
    """Логгер для тестов: копит строки в списке."""
    kind = "list"

    def __init__(self, formatter=None):
        super().__init__(formatter)
        self.lines = []
        self.closed = False

    def write(self, line):
        self.lines.append(line)

    def close(self):
        self.closed = True


def make_event(message="move unit 1 to 5,5", source="USER", level="INFO"):
    return LogEvent("2025-05-08T14:23:01", level, source, message)


def new_game():
    reset_ids()
    sink = ListLogger()
    proxy = LoggingProxy(sink, TextFormatter())
    mediator = GameMediator(width=12, height=8, max_units=20, seed=4, logger=proxy)
    mediator.create_base(1, 1)
    return GameFacade(mediator), proxy, sink


def sources(lines):
    return [parse_log_line(line, "text").source for line in lines]


class TestLogEvent(unittest.TestCase):
    def test_fields_and_iso_timestamp(self):
        event = LogEvent.now("INFO", "USER", "stats")
        self.assertRegex(event.timestamp, r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$")
        self.assertRegex(LogEvent.get_current_timestamp(), r"T")
        self.assertEqual((event.level, event.source, event.message), ("INFO", "USER", "stats"))

    def test_bad_level_rejected(self):
        with self.assertRaises(ValueError):
            LogEvent("2025-05-08T14:23:01", "DEBUG", "USER", "x")

    def test_event_is_immutable(self):
        event = make_event()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            event.message = "changed"


class TestFormatters(unittest.TestCase):
    def test_text(self):
        self.assertEqual(TextFormatter().format(make_event()),
                         "[2025-05-08 14:23:01] [INFO] [USER] move unit 1 to 5,5")

    def test_json(self):
        line = JsonFormatter().format(make_event())
        self.assertEqual(json.loads(line), {"timestamp": "2025-05-08T14:23:01", "level": "INFO",
                                            "source": "USER", "message": "move unit 1 to 5,5"})

    def test_json_escapes_special_chars(self):
        event = make_event('say "hi"\\ \nnext', source='UNIT:"x"')
        line = JsonFormatter().format(event)
        self.assertNotIn("\n", line)
        self.assertEqual(json.loads(line)["message"], 'say "hi"\\ \nnext')
        self.assertEqual(parse_log_line(line, "json"), event)

    def test_csv(self):
        self.assertEqual(CsvFormatter().format(make_event()),
                         "2025-05-08 14:23:01;INFO;USER;move unit 1 to 5,5")

    def test_csv_replaces_separator_and_newlines(self):
        line = CsvFormatter().format(make_event("a;b\nc", source="UNIT;X"))
        self.assertEqual(line, "2025-05-08 14:23:01;INFO;UNIT X;a b c")
        self.assertEqual(line.count(";"), 3)

    def test_round_trip_all_formats(self):
        event = make_event('Swordsman (ID=2) said "ok"', source="UNIT:Swordsman")
        for kind in ("text", "json", "csv"):
            line = create_formatter(kind).format(event)
            self.assertEqual(parse_log_line(line, kind), event, kind)

    def test_factory(self):
        self.assertIsInstance(create_formatter("JSON"), JsonFormatter)
        with self.assertRaises(LogConfigError):
            create_formatter("xml")


class TestLoggers(unittest.TestCase):
    def test_null_logger_does_nothing(self):
        logger = NullLogger()
        logger.log(make_event())
        self.assertFalse(logger.is_enabled)

    def test_console_logger(self):
        stream = io.StringIO()
        ConsoleLogger(TextFormatter(), stream).log(make_event())
        self.assertEqual(stream.getvalue(), "[2025-05-08 14:23:01] [INFO] [USER] move unit 1 to 5,5\n")

    def test_file_logger_closes_on_success(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "log.json")
            with FileLogger(path, JsonFormatter()) as logger:
                logger.log(make_event())
            self.assertTrue(logger.closed)
            self.assertEqual(read_log_file(path, "json"), [make_event()])

    def test_file_logger_closes_on_exception(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "log.txt")
            with self.assertRaises(RuntimeError):
                with FileLogger(path) as logger:
                    logger.log(make_event())
                    raise RuntimeError("boom")
            self.assertTrue(logger.closed)
            self.assertEqual(len(read_log_file(path, "text")), 1)

    def test_file_logger_bad_path(self):
        with self.assertRaises(LogConfigError):
            FileLogger(os.path.join("no_such_dir_xyz", "a", "log.txt"))

    def test_write_after_close_raises(self):
        with tempfile.TemporaryDirectory() as folder:
            logger = FileLogger(os.path.join(folder, "log.txt"))
            logger.close()
            logger.close()  # повторное закрытие безопасно
            with self.assertRaises(LogWriteError):
                logger.log(make_event())


class TestLoggingProxy(unittest.TestCase):
    def test_same_interface(self):
        self.assertIsInstance(LoggingProxy(), ILogger)

    def test_delegates_one_record(self):
        sink = ListLogger()
        proxy = LoggingProxy(sink, CsvFormatter())
        proxy.log(make_event())
        self.assertEqual(sink.lines, ["2025-05-08 14:23:01;INFO;USER;move unit 1 to 5,5"])

    def test_nested_proxies_do_not_duplicate(self):
        sink = ListLogger()
        inner = LoggingProxy(sink, JsonFormatter())
        outer = LoggingProxy(inner, TextFormatter())
        outer.log(make_event())
        self.assertEqual(len(sink.lines), 1)
        self.assertTrue(sink.lines[0].startswith("[2025-05-08 14:23:01]"))

    def test_switch_logger_closes_old(self):
        first, second = ListLogger(), ListLogger()
        proxy = LoggingProxy(first)
        proxy.log(make_event("one"))
        proxy.set_logger(second)
        proxy.log(make_event("two"))
        self.assertTrue(first.closed)
        self.assertEqual(len(first.lines), 1)
        self.assertEqual(len(second.lines), 1)

    def test_switch_from_file_closes_file(self):
        with tempfile.TemporaryDirectory() as folder:
            proxy = LoggingProxy()
            proxy.set_logger_from_string("file", os.path.join(folder, "a.log"))
            file_logger = proxy.current_logger
            proxy.set_logger_from_string("console")
            self.assertTrue(file_logger.closed)

    def test_switch_format_on_the_fly(self):
        sink = ListLogger()
        proxy = LoggingProxy(sink)
        proxy.set_formatter_from_string("csv")
        proxy.log(make_event())
        proxy.set_formatter_from_string("text")
        proxy.log(make_event())
        self.assertEqual(sink.lines[0][:20], "2025-05-08 14:23:01;")
        self.assertEqual(sink.lines[1][:21], "[2025-05-08 14:23:01]")
        self.assertIsInstance(sink.formatter, TextFormatter)

    def test_null_mode_and_back(self):
        sink = ListLogger()
        proxy = LoggingProxy(sink)
        proxy.set_logger_from_string("null")
        proxy.log(make_event())
        self.assertFalse(proxy.is_enabled)
        proxy.set_logger(sink)
        proxy.log(make_event())
        self.assertEqual(len(sink.lines), 1)

    def test_bad_settings_keep_old_logger(self):
        sink = ListLogger()
        proxy = LoggingProxy(sink)
        with self.assertRaises(LogConfigError):
            proxy.set_logger_from_string("file", os.path.join("no_such_dir_xyz", "x.log"))
        with self.assertRaises(LogConfigError):
            proxy.set_logger_from_string("printer")
        with self.assertRaises(LogConfigError):
            proxy.set_logger(proxy)
        self.assertIs(proxy.current_logger, sink)
        self.assertFalse(sink.closed)

    def test_write_error_disables_logging_without_crash(self):
        with tempfile.TemporaryDirectory() as folder:
            proxy = LoggingProxy()
            proxy.set_logger_from_string("file", os.path.join(folder, "x.log"))
            proxy.current_logger.close()
            with unittest.mock.patch("sys.stderr", new_callable=io.StringIO):
                proxy.log(make_event())
            self.assertIsInstance(proxy.last_error, LogWriteError)
            self.assertIsInstance(proxy.current_logger, NullLogger)

    def test_assignment_is_a_reference(self):
        proxy = LoggingProxy(ListLogger())
        alias = proxy
        alias.set_formatter_from_string("json")
        self.assertIs(alias, proxy)
        self.assertIsInstance(proxy.formatter, JsonFormatter)


class TestGameIntegration(unittest.TestCase):
    def test_user_unit_combat_categories(self):
        facade, proxy, sink = new_game()
        facade.mediator.spawn_enemy("light", 7, 5)
        facade.process_input("create unit swordsman at 5,5")
        facade.process_input("move unit 2 to 6,5")
        facade.process_input("attack unit 2 target 1")
        got = sources(sink.lines)
        for source in ("USER", "BASE", "UNIT:Swordsman", "UNIT:LightArcher", "COMBAT"):
            self.assertIn(source, got)
        self.assertEqual(got.index("USER"), 0)

    def test_destroy_is_alert(self):
        facade, proxy, sink = new_game()
        facade.mediator.spawn_enemy("light", 6, 5)
        facade.process_input("create unit swordsman at 5,5")
        for _ in range(4):
            facade.process_input("attack unit 2 target 1")
        alerts = [line for line in sink.lines if "[ALERT] [COMBAT]" in line]
        self.assertEqual(len(alerts), 1)
        self.assertIn("LightArcher (ID=1) destroyed", alerts[0])

    def test_env_events(self):
        facade, proxy, sink = new_game()
        mediator = facade.mediator
        mediator.place_neutral_object(Trap(10), 6, 5)
        facade.process_input("create unit swordsman at 5,5")
        facade.process_input("move unit 1 to 6,5")
        facade.process_input("terrain swamp at 7,7")
        env = [line for line in sink.lines if "[ENV]" in line]
        self.assertEqual(len(env), 2)
        self.assertIn("Trap (ID=1) activated by Swordsman (ID=1)", env[0])
        self.assertIn("terrain changed at (7,7) from plains to swamp", env[1])
        self.assertIsInstance(mediator.field.get_terrain(7, 7).real, Swamp)

    def test_terrain_change_checks(self):
        facade, proxy, sink = new_game()
        facade.process_input("create unit cataphract at 5,5")
        self.assertIn("Ошибка", facade.process_input("terrain forest at 5,5"))
        self.assertIn("Ошибка", facade.process_input("terrain forest at 1,1"))
        self.assertIn("Ошибка", facade.process_input("terrain lava at 2,2"))

    def test_set_commands_not_logged_and_switch(self):
        facade, proxy, sink = new_game()
        facade.process_input("set_format csv")
        facade.process_input("stats")
        self.assertEqual(len(sink.lines), 1)
        self.assertTrue(sink.lines[0].endswith(";INFO;USER;stats"))
        facade.process_input("set_logger null")
        facade.process_input("create unit knight at 2,2")
        facade.process_input("create unit swordsman at 2,2")
        self.assertEqual(facade.mediator.base.unit_count, 1)
        self.assertTrue(sink.closed)

    def test_file_command_keeps_case_and_writes_json(self):
        facade, proxy, sink = new_game()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "Game_Log.json")
            with proxy:
                facade.process_input(f"set_logger file {path}")
                facade.process_input("set_format json")
                facade.process_input("build barracks at 3,3")
            events = read_log_file(path, "json")
        self.assertEqual([e.source for e in events], ["USER", "BASE"])
        self.assertEqual(events[0].message, "build barracks at 3,3")

    def test_bad_command_logged_as_warning(self):
        facade, proxy, sink = new_game()
        result = facade.process_input("move unit 99 to 2,2")
        self.assertTrue(result.startswith("Ошибка"))
        self.assertIn("[WARNING] [USER]", sink.lines[1])

    def test_one_logger_everywhere(self):
        facade, proxy, sink = new_game()
        mediator = facade.mediator
        self.assertIs(facade.logger, proxy)
        self.assertIs(mediator.field.logger, proxy)
        self.assertIs(mediator.base.logger, proxy)
        unit = mediator.create_unit("swordsman", 5, 5)
        self.assertIs(unit.logger, proxy)

    def test_old_scenarios_work_without_logger(self):
        reset_ids()
        mediator = GameMediator(width=10, height=6, seed=1)
        mediator.create_base(1, 1)
        unit = mediator.create_unit("swordsman", 3, 3)
        self.assertTrue(mediator.move_unit(unit, 4, 3))
        self.assertIsInstance(mediator.logger.current_logger, NullLogger)


class TestStringsAndCopies(unittest.TestCase):
    def test_str_of_key_classes(self):
        facade, proxy, sink = new_game()
        mediator = facade.mediator
        unit = mediator.create_unit("swordsman", 5, 5)
        chest = Chest(mediator.base, 10)
        self.assertEqual(str(unit), "Swordsman (ID=1)")
        self.assertEqual(str(chest), f"Chest (ID={chest.id})")
        self.assertTrue(str(mediator.base).startswith("Base at (1,1)"))
        self.assertIn(str(unit), sink.lines[-1])

    def test_parse_ref_reads_back_str(self):
        facade, proxy, sink = new_game()
        mediator = facade.mediator
        unit = mediator.create_unit("spearman", 5, 5)
        altar = Altar()
        mediator.place_neutral_object(altar, 6, 6)
        self.assertEqual(parse_ref(str(unit)), ("Spearman", unit.id, None))
        self.assertEqual(parse_ref(str(altar)), ("Altar", altar.id, None))
        self.assertEqual(parse_ref(str(mediator.base)), ("Base", None, (1, 1)))
        self.assertIs(mediator.find_by_ref(str(unit)), unit)
        self.assertIs(mediator.find_by_ref(str(altar)), altar)
        self.assertIs(mediator.find_by_ref(str(mediator.base)), mediator.base)
        with self.assertRaises(ValueError):
            parse_ref("dragon")

    def test_deep_copy_unit_independent_but_shares_logger(self):
        proxy = LoggingProxy(ListLogger())
        field = GameField(5, 5, 5, proxy)
        unit = InfantryFactory().create_unit("swordsman")
        field.add_unit(unit, 1, 1)
        clone = copy.deepcopy(unit)
        clone.take_damage(10)
        self.assertNotEqual(clone.health.value, unit.health.value)
        self.assertIsNot(clone.health, unit.health)
        self.assertIs(clone.logger, unit.logger)
        self.assertNotEqual(clone.id, unit.id)

    def test_deep_copy_field_independent(self):
        proxy = LoggingProxy(ListLogger())
        field = GameField(5, 5, 5, proxy)
        field.add_unit(InfantryFactory().create_unit("swordsman"), 1, 1)
        copy_field = copy.deepcopy(field)
        copy_field.get_unit(1, 1).take_damage(10)
        copy_field.change_terrain(2, 2, Swamp())
        self.assertEqual(field.get_unit(1, 1).health.value,
                         field.get_unit(1, 1).health.max_value)
        self.assertEqual(field.get_terrain(2, 2).name, "plains")
        self.assertIs(copy_field.logger, field.logger)


if __name__ == "__main__":
    unittest.main()
