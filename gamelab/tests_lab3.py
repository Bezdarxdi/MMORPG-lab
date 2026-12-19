import copy
import unittest
from .game_facade import GameFacade, reset_ids
from .game_mediator import GameMediator
from .neutral_objects import Chest, Trap, EnergySource
from .terrain import Mountains
from .handlers import build_chain


def make_facade(resources=1000):
    reset_ids()
    mediator = GameMediator(width=12, height=8, max_units=20, seed=1)
    mediator.create_base(0, 0, max_units=3, resources=resources)
    return GameFacade(mediator)


class ChainTests(unittest.TestCase):
    def setUp(self):
        self.f = make_facade()

    def test_unknown_command(self):
        self.assertIn("Неизвестная команда", self.f.process_input("fly away"))

    def test_known_command_with_bad_args_is_not_unknown(self):
        result = self.f.process_input("move unit abc to 1,1")
        self.assertIn("Формат: move unit", result)
        self.assertNotIn("Неизвестная", result)

    def test_bad_coords(self):
        result = self.f.process_input("create unit swordsman at 5 5")
        self.assertIn("Неверные аргументы", result)
        self.assertEqual(len(self.f.mediator.field), 0)

    def test_every_handler_is_in_chain(self):
        handler = build_chain(self.f)
        keywords = []
        while handler is not None:
            keywords.append(handler.keyword)
            handler = handler._next
        for word in ["create", "move", "attack", "collect", "heal", "build",
                     "research", "distribute", "produce", "stats", "help"]:
            self.assertIn(word, keywords)

    def test_help(self):
        self.assertIn("build <barracks|mine>", self.f.process_input("help"))


class UnitCommandTests(unittest.TestCase):
    def setUp(self):
        self.f = make_facade()
        self.m = self.f.mediator

    def test_create_and_ids_are_unique(self):
        self.f.process_input("create unit swordsman at 2,2")
        self.f.process_input("create unit light at 3,2")
        ids = [unit.id for unit in self.m.field]
        self.assertEqual(sorted(ids), [1, 2])

    def test_clone_gets_new_id(self):
        self.f.process_input("create unit swordsman at 2,2")
        unit = self.m.find_unit(1)
        self.assertNotEqual(unit.clone().id, unit.id)
        field_copy = copy.deepcopy(self.m.field)
        self.assertNotEqual(field_copy.get_unit(2, 2).id, unit.id)

    def test_failed_move_changes_nothing(self):
        self.m.field.set_terrain(3, 2, Mountains())
        self.f.process_input("create unit cataphract at 2,2")
        result = self.f.process_input("move unit 1 to 3,2")
        self.assertTrue(result.startswith("Ошибка"))
        unit = self.m.find_unit(1)
        self.assertEqual((unit.x, unit.y), (2, 2))
        self.assertIs(self.m.field.get_unit(2, 2), unit)
        self.assertIsNone(self.m.field.get_unit(3, 2))

    def test_attack_formula_and_death_frees_limit_once(self):
        self.f.process_input("create unit swordsman at 2,2")
        self.f.process_input("create unit swordsman at 3,2")
        enemy = self.m.spawn_enemy("light", 2, 3)
        self.f.process_input(f"attack unit 1 target {enemy.id}")
        self.assertEqual(enemy.health.value, 60 - (18 - 3))
        self.assertIn("своего", self.f.process_input("attack unit 1 target 2"))
        own = self.m.find_unit(2)
        own.take_damage(1000)
        own.take_damage(10)
        self.assertEqual(self.m.base.unit_count, 1)
        self.assertEqual(len(self.m.base.destroyed_history), 1)

    def test_collect_twice(self):
        self.m.place_neutral_object(Chest(self.m.base, 40), 3, 2)
        self.f.process_input("create unit swordsman at 2,2")
        before = self.m.base.resources
        self.f.process_input("collect unit 1 from 1")
        self.assertEqual(self.m.base.resources, before + 40)
        self.assertIn("не найден", self.f.process_input("collect unit 1 from 1"))
        self.assertEqual(self.m.base.resources, before + 40)

    def test_heal_not_above_max(self):
        self.m.place_neutral_object(EnergySource(), 3, 2)
        self.f.process_input("create unit swordsman at 2,2")
        unit = self.m.find_unit(1)
        self.assertIn("уже полное", self.f.process_input("heal unit 1 from 1"))
        unit.take_damage(40)
        self.f.process_input("heal unit 1 from 1")
        self.assertEqual(unit.health.value, unit.health.max_value)

    def test_spawn_enemy_command(self):
        result = self.f.process_input("spawn enemy light at 4,4")
        self.assertIn("Появился враг", result)
        enemy = self.m.field.get_unit(4, 4)
        self.assertFalse(self.m.is_own(enemy))
        self.assertEqual(self.m.base.unit_count, 0)
        self.assertIn("занята", self.f.process_input("spawn enemy light at 4,4"))
        self.assertIn("Формат: spawn", self.f.process_input("spawn light at 4,4"))
        self.f.process_input("create unit swordsman at 4,3")
        self.assertIn("нанёс", self.f.process_input(f"attack unit 2 target {enemy.id}"))

    def test_failed_create_does_not_waste_id(self):
        self.m.field.set_terrain(4, 4, Mountains())
        self.f.process_input("create unit cataphract at 4,4")
        self.f.process_input("create unit dragon at 2,2")
        self.f.process_input("create unit swordsman at 2,2")
        self.assertIsNotNone(self.m.field.get_unit(2, 2))
        self.assertEqual(self.m.field.get_unit(2, 2).id, 1)

    def test_enemy_cannot_be_controlled(self):
        enemy = self.m.spawn_enemy("light", 5, 5)
        self.assertIn("не ваш", self.f.process_input(f"move unit {enemy.id} to 5,6"))


class BaseCommandTests(unittest.TestCase):
    def test_no_resources_no_changes(self):
        f = make_facade(resources=100)
        result = f.process_input("build barracks at 3,3")
        self.assertIn("Не хватает", result)
        self.assertEqual(f.mediator.base.resources, 100)
        self.assertEqual(f.mediator.base.buildings, ())

    def test_build_on_bad_place(self):
        f = make_facade()
        f.mediator.field.set_terrain(4, 4, Mountains())
        self.assertIn("строить нельзя", f.process_input("build mine at 4,4"))
        self.assertIn("базой", f.process_input("build mine at 0,0"))
        f.process_input("build mine at 5,5")
        self.assertIn("зданием", f.process_input("build barracks at 5,5"))
        self.assertIn("зданием", f.process_input("create unit swordsman at 5,5"))
        self.assertEqual(f.mediator.base.resources, 1000 - 100)

    def test_research_once_and_stats_do_not_boost(self):
        f = make_facade()
        f.process_input("create unit swordsman at 2,2")
        f.process_input("research attack_upgrade")
        unit = f.mediator.find_unit(1)
        self.assertEqual(unit.attack.value, 21)
        f.process_input("stats")
        f.process_input("stats units")
        self.assertEqual(unit.attack.value, 21)
        self.assertIn("уже исследовано", f.process_input("research attack_upgrade"))
        self.assertEqual(unit.attack.value, 21)

    def test_produce_uses_reserve_then_free(self):
        f = make_facade()
        f.process_input("build barracks at 3,3")
        f.process_input("distribute 50 to 1")
        result = f.process_input("produce spearman in 1")
        self.assertIn("произвела", result)
        base = f.mediator.base
        self.assertEqual(base.reserve_of(1), 0)
        self.assertEqual(base.resources, 820)
        self.assertEqual(base.unit_count, 1)

    def test_produce_only_in_barracks_and_limit(self):
        f = make_facade()
        f.process_input("build mine at 3,3")
        self.assertIn("только казарма", f.process_input("produce swordsman in 1"))
        f.process_input("build barracks at 6,6")
        for _ in range(3):
            f.process_input("produce swordsman in 2")
        money = f.mediator.base.resources
        self.assertTrue(f.process_input("produce swordsman in 2").startswith("Ошибка"))
        self.assertEqual(f.mediator.base.resources, money)
        self.assertEqual(f.mediator.base.unit_count, 3)

    def test_distribute_errors(self):
        f = make_facade()
        self.assertIn("не найдено", f.process_input("distribute 10 to 7"))
        f.process_input("build barracks at 3,3")
        self.assertIn("Не хватает", f.process_input("distribute 5000 to 1"))
        self.assertIn("больше нуля", f.process_input("distribute 0 to 1"))

    def test_mine_income_on_turn(self):
        f = make_facade()
        f.process_input("build mine at 3,3")
        f.process_input("turn")
        self.assertEqual(f.mediator.base.resources, 1000 - 100 + 25)


if __name__ == "__main__":
    unittest.main()
