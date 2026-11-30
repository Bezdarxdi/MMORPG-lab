import copy
from .game_controller import GameController
from .factories import InfantryFactory, CavalryFactory
from .neutral_objects import Chest, Trap, Altar, EnergySource
from .terrain import Forest, Swamp, Mountains


def _title(text):
    print()
    print("=" * 60)
    print(text)
    print("=" * 60)


def scenario_1_setup():
    """Создание базы, юнитов через фабрику и расстановка на карте."""
    _title("Сценарий 1: база, юниты, карта")
    c = GameController(width=20, height=10, max_units=30, seed=7)
    c.generate_terrain()
    c.create_base(1, 1)
    for kind, x, y in [("swordsman", 3, 2), ("spearman", 3, 3), ("light", 4, 2),
                       ("heavy", 5, 3), ("cataphract", 4, 4), ("horse_archer", 6, 2)]:
        try:
            c.create_unit(kind, x, y)
        except ValueError as error:
            print(f"  не удалось создать {kind}: {error}")
    c.scatter_neutral_objects()
    c.print_map()
    print(f"Юнитов у базы: {c.base.unit_count}/{c.base.max_units}, "
          f"ресурсы: {c.base.resources}")


def scenario_2_terrain():
    """Движение по ландшафту и проверка прокси (проходимость, скорость, защита)."""
    _title("Сценарий 2: ландшафт и прокси")
    c = GameController(width=20, height=10, seed=1)
    c.create_base(1, 1)
    c.field.set_terrain(6, 4, Mountains())
    c.field.set_terrain(6, 5, Forest())
    c.field.set_terrain(6, 8, Swamp())

    sword = c.create_unit("swordsman", 5, 5)
    cata = c.create_unit("cataphract", 5, 6)
    spear = c.create_unit("spearman", 3, 8)

    print("Катафракт в горы (6,4):", c.move_unit(cata, 6, 4), "(должно быть False)")
    print("Катафракт в лес (6,5): ", c.move_unit(cata, 6, 5), "(должно быть False)")
    print("Мечник в лес (6,5):    ", c.move_unit(sword, 6, 5), "(должно быть True)")
    print("Копейщик в болото (6,8) за 3 клетки:", c.move_unit(spear, 6, 8),
          "(замедление, False)")
    print("Копейщик по равнине (6,9) за 3 клетки:", c.move_unit(spear, 6, 9),
          "(True)")

    enemy = InfantryFactory().create_unit("spearman")
    c.field.add_unit(enemy, 7, 5)
    in_forest = c.attack(enemy, sword)
    c.move_unit(sword, 5, 5)
    c.field.move_unit(7, 5, 6, 5)   # вражеский копейщик подходит вплотную
    on_plains = c.attack(enemy, sword)
    print(f"Урон по мечнику в лесу: {in_forest}, на равнине: {on_plains}")
    c.print_map()


def scenario_3_neutral():
    """Операторы + - * / и стратегии нейтральных объектов."""
    _title("Сценарий 3: нейтральные объекты и операторы")
    c = GameController(width=20, height=10, seed=1)
    c.create_base(1, 1)
    sword = c.create_unit("swordsman", 5, 5)
    archer = c.create_unit("light", 6, 5)
    horse = c.create_unit("horse_archer", 7, 5)
    base = c.base

    print(f"Ресурсы базы: {base.resources}")
    sword + Chest(base, 80)
    print(f"unit + chest   -> ресурсы базы: {base.resources}")

    hp = sword.health.value
    sword - Trap(25)
    print(f"unit - trap    -> здоровье {hp} -> {sword.health.value}")

    altar = Altar(turns=3)
    print(f"Атака мечника {sword.attack.value}, дальность лучника {archer.attack_range}, "
          f"скорость всадника {horse.speed}")
    sword * altar
    archer * altar
    horse * altar
    print(f"unit * altar   -> атака {sword.attack.value}, дальность {archer.attack_range}, "
          f"скорость {horse.speed}  (разные юниты получают разный бонус)")
    sword * altar
    print(f"повторно       -> атака {sword.attack.value} (не складывается)")

    sword / EnergySource()
    print(f"unit / source  -> здоровье {sword.health.value}/{sword.health.max_value}")

    try:
        sword + Trap(10)
    except TypeError as error:
        print(f"unit + trap    -> TypeError, как и должно быть: {error}")

    for _ in range(3):
        c.next_turn()
    print(f"После 3 ходов: атака {sword.attack.value}, дальность {archer.attack_range}, "
          f"скорость {horse.speed}  (баффы сняты)")

    c.place_neutral_object(Chest(base, 50), 5, 6)
    c.place_neutral_object(Trap(20), 5, 7)
    print(f"Ресурсы до шага на сундук: {base.resources}")
    c.move_unit(sword, 5, 6)
    print(f"После шага на сундук: {base.resources}, "
          f"объектов на карте: {c.field.neutral_count()}")
    c.move_unit(sword, 5, 7)
    print(f"После шага на ловушку здоровье: {sword.health.value}, "
          f"объектов на карте: {c.field.neutral_count()}")


def scenario_4_observer():
    """Гибель юнита и уведомление базы через Observer."""
    _title("Сценарий 4: уничтожение юнита и Observer")
    c = GameController(width=20, height=10, seed=1)
    c.create_base(1, 1)
    sword = c.create_unit("swordsman", 5, 5)
    c.create_unit("light", 7, 7)
    print(f"Юнитов у базы: {c.base.unit_count}")

    enemy = CavalryFactory().create_unit("cataphract")
    c.field.add_unit(enemy, 6, 5)
    while sword.is_alive():
        c.attack(enemy, sword)

    print(f"Юнитов у базы после гибели: {c.base.unit_count}")
    print(f"История уничтоженных: {c.base.destroyed_history}")
    print(f"Клетка (5,5) пуста: {c.field.get_unit(5, 5) is None}")
    c.create_unit("spearman", 5, 5)
    print(f"Лимит освободился, новый юнит создан. Юнитов: {c.base.unit_count}")
    c.base.take_damage(30)
    print(f"Здоровье базы: {c.base.health.value} (защита базы режет урон)")


def scenario_5_copy():
    """Присваивание и копирование."""
    _title("Сценарий 5: присваивание и clone()")
    c = GameController(width=20, height=10, seed=1)
    c.create_base(1, 1)
    a = c.create_unit("swordsman", 5, 5)

    b = a
    print(f"b = a        -> b is a: {b is a}")
    a.take_damage(10)
    print(f"a.take_damage(10) -> здоровье b тоже {b.health.value} (один объект)")

    copy_unit = a.clone()
    print(f"clone()      -> copy is a: {copy_unit is a}, "
          f"общее здоровье: {copy_unit.health is a.health}")
    print(f"Подписчиков у оригинала: {a.observers_count}, у копии: {copy_unit.observers_count}")
    copy_unit.take_damage(1000)
    print(f"Копию убили, а у базы по-прежнему {c.base.unit_count} юнит(а), "
          f"здоровье оригинала {a.health.value}")

    field_copy = copy.deepcopy(c.field)
    cell_unit = field_copy.get_unit(5, 5)
    print(f"deepcopy поля -> юнитов {len(field_copy)}, подписчиков у юнита "
          f"{cell_unit.observers_count}, юнит не тот же объект: {cell_unit is not a}")


ALL_SCENARIOS = [
    scenario_1_setup,
    scenario_2_terrain,
    scenario_3_neutral,
    scenario_4_observer,
    scenario_5_copy,
]


def run_all():
    for scenario in ALL_SCENARIOS:
        scenario()
