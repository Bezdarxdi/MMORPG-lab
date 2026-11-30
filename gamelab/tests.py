import copy
import unittest
from .game_controller import GameController
from .game_field import GameField
from .neutral_objects import Chest, Trap, Altar, EnergySource
from .observer import EventType
from .terrain import Plains, Forest, Swamp, Mountains
from .terrain_proxy import TerrainProxy
from .unit_type import UnitType
from .unit_type_info import UnitTypeInfo
from .factories import InfantryFactory, CavalryFactory


def make_controller():
    c = GameController(width=12, height=8, max_units=20, seed=1)
    c.create_base(0, 0, max_units=3, resources=1000)
    return c


class TerrainTests(unittest.TestCase):
    def test_mountains_block_heavy_units(self):
        mountains = TerrainProxy(Mountains())
        self.assertFalse(mountains.is_passable(UnitType.CATAPHRACT))
        self.assertFalse(mountains.is_passable(UnitType.HEAVY_ARCHER))
        self.assertTrue(mountains.is_passable(UnitType.SWORDSMAN))

    def test_forest_gives_defense(self):
        forest = TerrainProxy(Forest())
        self.assertEqual(forest.get_defense_bonus(UnitType.SWORDSMAN), 3)
        self.assertEqual(forest.get_defense_bonus(UnitType.CATAPHRACT), 0)

    def test_swamp_slows_everyone(self):
        swamp = TerrainProxy(Swamp())
        self.assertEqual(swamp.get_speed_modifier(UnitType.SWORDSMAN), 0.5)
        self.assertEqual(swamp.get_speed_modifier(UnitType.CATAPHRACT), 0.25)

    def test_proxy_caches_results(self):
        proxy = TerrainProxy(Forest())
        proxy.is_passable(UnitType.SPEARMAN)
        self.assertIn(("is_passable", UnitType.SPEARMAN), proxy._cache)

    def test_proxy_blocks_modifiers_for_blocked_unit(self):
        proxy = TerrainProxy(Mountains())
        self.assertEqual(proxy.get_speed_modifier(UnitType.CATAPHRACT), 0)

    def test_unit_type_info_is_immutable(self):
        info = UnitTypeInfo.get_info(UnitType.SWORDSMAN)
        self.assertEqual(info.max_health, 100)
        with self.assertRaises(Exception):
            info.max_health = 5


class BaseObserverTests(unittest.TestCase):
    def test_counter_and_limit(self):
        c = make_controller()
        units = [c.create_unit("swordsman", i + 1, 1) for i in range(3)]
        self.assertEqual(c.base.unit_count, 3)
        with self.assertRaises(OverflowError):
            c.create_unit("swordsman", 5, 5)
        units[0].take_damage(1000)
        self.assertEqual(c.base.unit_count, 2)
        self.assertIsNone(c.field.get_unit(1, 1))
        c.create_unit("swordsman", 5, 5)   # лимит освободился
        self.assertEqual(c.base.unit_count, 3)

    def test_base_receives_events(self):
        c = make_controller()
        events = []
        unit = c.create_unit("spearman", 3, 3)

        class Spy:
            def on_unit_event(self, event):
                events.append(event.type)

        unit.subscribe(Spy())
        unit.take_damage(10)
        unit.take_damage(1000)
        self.assertEqual(events, [EventType.DAMAGED, EventType.DAMAGED, EventType.DESTROYED])

    def test_no_double_destroyed(self):
        c = make_controller()
        unit = c.create_unit("spearman", 3, 3)
        unit.take_damage(1000)
        unit.take_damage(10)
        self.assertEqual(len(c.base.destroyed_history), 1)

    def test_clone_has_no_subscribers(self):
        c = make_controller()
        unit = c.create_unit("swordsman", 3, 3)
        clone = unit.clone()
        self.assertEqual(unit.observers_count, 1)
        self.assertEqual(clone.observers_count, 0)
        clone.take_damage(1000)
        self.assertEqual(c.base.unit_count, 1)

    def test_field_deepcopy_keeps_terrain_without_subscriptions(self):
        c = make_controller()
        c.field.set_terrain(4, 4, Forest())
        c.create_unit("swordsman", 3, 3)
        copied = copy.deepcopy(c.field)
        self.assertEqual(copied.get_terrain(4, 4).symbol(), "*")
        self.assertEqual(copied.get_unit(3, 3).observers_count, 0)

    def test_base_spends_resources_and_rejects_bad_terrain(self):
        c = make_controller()
        c.field.set_terrain(5, 5, Mountains())
        with self.assertRaises(ValueError):
            c.create_unit("cataphract", 5, 5)
        self.assertEqual(c.base.resources, 1000)
        c.create_unit("cataphract", 6, 5)
        self.assertEqual(c.base.resources, 1000 - 150)


class NeutralObjectTests(unittest.TestCase):
    def setUp(self):
        self.c = make_controller()
        self.sword = self.c.create_unit("swordsman", 3, 3)

    def test_chest_add(self):
        before = self.c.base.resources
        chest = Chest(self.c.base, 40)
        result = self.sword + chest
        self.assertIs(result, self.sword)
        self.assertEqual(self.c.base.resources, before + 40)
        self.assertTrue(chest.is_consumed)

    def test_trap_sub(self):
        self.sword - Trap(30)
        self.assertEqual(self.sword.health.value, 70)

    def test_altar_mul_and_expiry(self):
        altar = Altar(turns=2)
        self.sword * altar
        self.assertEqual(self.sword.attack.value, 24)
        self.sword * altar   # не складывается
        self.assertEqual(self.sword.attack.value, 24)
        self.c.next_turn()
        self.assertEqual(self.sword.attack.value, 24)
        self.c.next_turn()
        self.assertEqual(self.sword.attack.value, 18)

    def test_altar_is_different_for_each_type(self):
        archer = self.c.create_unit("light", 4, 4)
        horse = self.c.create_unit("horse_archer", 5, 4)
        altar = Altar()
        archer * altar
        horse * altar
        self.assertEqual(archer.attack_range, 3)
        self.assertEqual(horse.speed, 6)

    def test_source_truediv(self):
        self.sword.take_damage(50)
        self.sword / EnergySource()
        self.assertEqual(self.sword.health.value, 100)

    def test_unsupported_operands(self):
        self.assertIs(self.sword.__add__(Trap(1)), NotImplemented)
        self.assertIs(self.sword.__sub__(Chest(self.c.base, 1)), NotImplemented)
        with self.assertRaises(TypeError):
            self.sword + Trap(1)
        with self.assertRaises(TypeError):
            self.sword * 5

    def test_consumed_object_removed_after_step(self):
        self.c.place_neutral_object(Chest(self.c.base, 10), 3, 4)
        self.c.move_unit(self.sword, 3, 4)
        self.assertEqual(self.c.field.neutral_count(), 0)

    def test_generator_over_objects(self):
        self.c.place_neutral_object(Trap(1), 7, 2)
        self.c.place_neutral_object(Altar(), 1, 2)
        coords = [(x, y) for x, y, _ in self.c.field.iter_neutral_objects()]
        self.assertEqual(coords, [(1, 2), (7, 2)])


class MovementTests(unittest.TestCase):
    def test_move_rules(self):
        c = make_controller()
        c.field.set_terrain(5, 4, Mountains())
        c.field.set_terrain(6, 4, Swamp())
        cata = c.create_unit("cataphract", 5, 5)
        spear = c.create_unit("spearman", 2, 4)
        self.assertFalse(c.move_unit(cata, 5, 4))     # горы
        self.assertFalse(c.move_unit(spear, 5, 4))    # далеко (3) для скорости 3? горы дают 0.5 -> 1
        self.assertFalse(c.move_unit(cata, 0, 0))     # клетка базы
        self.assertTrue(c.move_unit(cata, 5, 7))      # равнина, 2 клетки
        with self.assertRaises(IndexError):
            c.move_unit(cata, 50, 50)

    def test_attack_uses_terrain_defense(self):
        c = make_controller()
        c.field.set_terrain(3, 3, Forest())
        sword = c.create_unit("swordsman", 3, 3)
        enemy = InfantryFactory().create_unit("spearman")
        c.field.add_unit(enemy, 4, 3)
        self.assertEqual(c.attack(enemy, sword), 7)   # 20 - 10 - 3


if __name__ == "__main__":
    unittest.main()
