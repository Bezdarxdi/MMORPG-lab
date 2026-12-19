import dataclasses
import json
import os
import tempfile
import unittest
import unittest.mock
from .game_facade import GameFacade, reset_ids
from .game_mediator import GameMediator
from .neutral_objects import Chest, Trap, Altar, EnergySource
from .terrain import Forest, Swamp, Mountains
from .save_system import (
    GameMemento, GameSaver, GameLoader, FileValidator, SaveFileError, make_save_text,
)


def make_facade():
    reset_ids()
    mediator = GameMediator(width=12, height=8, max_units=20, seed=1)
    mediator.field.set_terrain(6, 1, Forest())
    mediator.field.set_terrain(7, 1, Swamp())
    mediator.field.set_terrain(8, 1, Mountains())
    mediator.create_base(0, 0, max_units=4, resources=1000)
    mediator.place_neutral_object(Chest(mediator.base, 40), 9, 6)
    mediator.place_neutral_object(Trap(15), 10, 6)
    mediator.place_neutral_object(Altar(4), 2, 6)
    mediator.place_neutral_object(EnergySource(), 3, 6)
    return GameFacade(mediator)


def prepare(facade):
    facade.process_input("create unit swordsman at 2,2")
    facade.process_input("build barracks at 4,4")
    facade.process_input("build mine at 5,4")
    facade.process_input("research attack_upgrade")
    facade.process_input("distribute 30 to 1")
    facade.mediator.spawn_enemy("light", 3, 2)
    unit = facade.mediator.find_unit(1)
    unit * facade.mediator.field.get_neutral_object_at(2, 6)
    unit.take_damage(20)
    facade.process_input("turn")


class SaveLoadTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "game.sav")
        self.f = make_facade()
        prepare(self.f)

    def tearDown(self):
        self.folder.cleanup()

    def snapshot_dict(self):
        return self.f.engine.create_memento().to_dict()

    def test_round_trip_all_categories(self):
        before = self.snapshot_dict()
        self.assertIn("Игра сохранена", self.f.process_input(f"save {self.path}"))
        self.f.process_input("move unit 1 to 3,3")
        self.f.process_input("create unit spearman at 6,6")
        self.f.mediator.field.change_terrain(6, 1, Mountains())
        self.assertNotEqual(self.snapshot_dict(), before)
        self.assertIn("загружена", self.f.process_input(f"load {self.path}"))
        self.assertEqual(self.snapshot_dict(), before)

    def test_units_base_map_objects_progress(self):
        self.f.process_input(f"save {self.path}")
        self.f.process_input(f"load {self.path}")
        m = self.f.mediator
        unit = m.find_unit(1)
        self.assertEqual((unit.x, unit.y, unit.health.value), (2, 2, 80))
        self.assertEqual(unit.attack.value, 18 + 3 + 6)
        self.assertEqual(unit.buffs, {"attack": 3})
        self.assertFalse(m.is_own(m.find_unit(2)))
        self.assertEqual(m.base.reserve_of(1), 30)
        self.assertEqual([b.kind for b in m.base.buildings], ["barracks", "mine"])
        self.assertEqual(m.base.researched, ("attack_upgrade",))
        self.assertEqual(m.field.get_terrain(7, 1).name, "swamp")
        self.assertEqual(m.field.get_neutral_object_at(10, 6).name, "Trap")
        self.assertEqual(m.turn, 1)

    def test_ids_continue_after_load(self):
        self.f.process_input(f"save {self.path}")
        self.f.process_input("create unit spearman at 6,6")
        self.f.process_input(f"load {self.path}")
        self.assertIn("id=3", self.f.process_input("create unit spearman at 6,6"))
        self.assertIn("id=3", self.f.process_input("build mine at 6,4"))

    def test_observer_restored_once(self):
        self.f.process_input(f"save {self.path}")
        self.f.process_input(f"load {self.path}")
        unit = self.f.mediator.find_unit(1)
        self.assertEqual(unit.observers_count, 1)
        self.assertEqual(self.f.mediator.base.unit_count, 1)
        unit.take_damage(1000)
        self.assertEqual(self.f.mediator.base.unit_count, 0)
        self.assertEqual(len(self.f.mediator.base.destroyed_history), 1)

    def test_logger_kept_after_load(self):
        logger = self.f.logger
        self.f.process_input(f"save {self.path}")
        self.f.process_input(f"load {self.path}")
        self.assertIs(self.f.mediator.logger, logger)
        self.assertIs(self.f.mediator.find_unit(1).logger, logger)

    def test_file_format(self):
        self.f.process_input(f"save {self.path}")
        with open(self.path, encoding="utf-8") as file:
            lines = file.read().split("\n", 3)
        self.assertEqual(lines[0], "GAME_SAVE_V1")
        self.assertEqual(lines[1], "VERSION 1")
        self.assertTrue(lines[2].startswith("CRC32 "))
        self.assertEqual(json.loads(lines[3])["version"], 1)
        self.assertTrue(FileValidator.validate(self.path))


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "game.sav")
        self.f = make_facade()
        prepare(self.f)
        self.f.process_input(f"save {self.path}")
        self.before = self.f.engine.create_memento().to_dict()
        self.f.process_input("move unit 1 to 3,3")
        self.changed = self.f.engine.create_memento().to_dict()

    def tearDown(self):
        self.folder.cleanup()

    def write(self, text):
        with open(self.path, "w", encoding="utf-8", newline="") as file:
            file.write(text)

    def read(self):
        with open(self.path, encoding="utf-8", newline="") as file:
            return file.read()

    def assert_rejected(self, words):
        result = self.f.process_input(f"load {self.path}")
        self.assertIn("Загрузка отменена", result)
        self.assertIn(words, result)
        self.assertEqual(self.f.engine.create_memento().to_dict(), self.changed)

    def test_corrupted_byte(self):
        self.write(self.read().replace('"gold"', '"Gold"', 1))
        self.assertFalse(FileValidator.validate(self.path))
        self.assert_rejected("контрольная сумма")

    def test_bad_signature(self):
        self.write("HELLO" + self.read()[len("GAME_SAVE_V1"):])
        self.assert_rejected("сигнатура")

    def test_bad_version(self):
        self.write(self.read().replace("VERSION 1", "VERSION 7", 1))
        self.assert_rejected("версия")

    def test_missing_file(self):
        os.remove(self.path)
        self.assert_rejected("не найден")

    def test_valid_crc_but_wrong_structure(self):
        body = json.loads(self.read().split("\n", 3)[3])
        del body["map"]
        self.write(make_save_text(json.dumps(body)))
        self.assert_rejected("map")

    def test_valid_crc_but_impossible_world(self):
        body = json.loads(self.read().split("\n", 3)[3])
        body["units"][1]["x"], body["units"][1]["y"] = 2, 2
        self.write(make_save_text(json.dumps(body)))
        self.assert_rejected("не подходит")
        self.assertIn("id=3", self.f.process_input("create unit light at 6,6"))

    def test_wrong_types(self):
        body = json.loads(self.read().split("\n", 3)[3])
        body["units"][0]["health"] = "много"
        self.write(make_save_text(json.dumps(body)))
        self.assert_rejected("health")


class MementoTests(unittest.TestCase):
    def setUp(self):
        self.f = make_facade()
        prepare(self.f)

    def test_memento_is_immutable_and_independent(self):
        memento = self.f.engine.create_memento()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            memento.units_data[0].health = 1
        self.f.mediator.find_unit(1).take_damage(50)
        self.assertEqual(memento.units_data[0].health, 80)

    def test_restore_twice_gives_independent_worlds(self):
        memento = self.f.engine.create_memento()
        self.f.engine.restore(memento)
        first = self.f.mediator
        self.f.engine.restore(memento)
        second = self.f.mediator
        self.assertIsNot(first, second)
        self.assertIsNot(first.find_unit(1), second.find_unit(1))
        first.find_unit(1).take_damage(30)
        self.assertEqual(second.find_unit(1).health.value, 80)

    def test_json_round_trip(self):
        memento = self.f.engine.create_memento()
        again = GameMemento.from_json(memento.to_json())
        self.assertEqual(again, memento)
        self.assertEqual(again.checksum, memento.checksum)

    def test_file_closed_on_write_error(self):
        folder = tempfile.TemporaryDirectory()
        path = os.path.join(folder.name, "x.sav")
        opened = []
        real_open = open

        def spy_open(*args, **kwargs):
            file = real_open(*args, **kwargs)
            opened.append(file)
            file.write = lambda text: (_ for _ in ()).throw(OSError(28, "No space left"))
            return file

        with unittest.mock.patch("builtins.open", spy_open):
            with self.assertRaises(SaveFileError):
                GameSaver().save(self.f.engine, path)
        self.assertTrue(all(file.closed for file in opened))
        self.assertFalse(os.path.exists(path))
        folder.cleanup()

    def test_save_load_commands_in_chain(self):
        self.assertIn("Формат: save", self.f.process_input("save"))
        self.assertIn("Формат: load", self.f.process_input("load a b"))
        self.assertIn("save <имя файла>", self.f.process_input("help"))


if __name__ == "__main__":
    unittest.main()
